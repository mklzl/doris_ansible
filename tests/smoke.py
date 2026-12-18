"""Exercise real Ansible tasks with a temporary package, loopback ports and fake SQL."""
import json
import platform
import tarfile
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PLAYBOOK = shutil.which("ansible-playbook") or Path(sys.executable).with_name("ansible-playbook")


def serve(flag, sock, done):
    """The fake start/stop scripts control a loopback listener through a file."""
    with sock:
        sock.settimeout(0.05)
        while not done.is_set():
            if not flag.exists():
                done.wait(0.05)
                continue
            sock.listen()
            try:
                conn, _ = sock.accept()
                conn.close()
            except TimeoutError:
                pass
            if not flag.exists():
                endpoint = sock.getsockname()
                sock.close()
                sock = socket.socket()
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(endpoint)
                sock.settimeout(0.05)
        sock.close()


def smoke(tmp, done):
    def run(name, *args, failure=None):
        result = subprocess.run(
            [PLAYBOOK, "-i", tmp / "hosts", ROOT / "core" / (name + ".yml"),
             "-e", json.dumps(config), *args], text=True, cwd=tmp,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300,
            env={**os.environ, "ANSIBLE_PIPELINING": "true", "ANSIBLE_LOCAL_TEMP": str(tmp / "local"),
                 "ANSIBLE_REMOTE_TEMP": str(tmp / "remote")},
        )
        if failure:
            assert result.returncode and failure in result.stdout, result.stdout
        else:
            assert result.returncode == 0, result.stdout
        print(name, failure or "ok", flush=True)
        return result.stdout

    (tmp / "hosts").write_text(f"""[cluster1.master]
node ansible_host=127.0.0.1
[cluster1.frontends:children]
cluster1.master
[cluster1.backends]
node
[cluster1.brokers]
node
[cluster1.doris_hosts]
node
[cluster1.scale_be]
node
[cluster1.scale_fe]
other ansible_host=127.0.0.2
[cluster1.scale_broker]
node
[all:vars]
ansible_connection=local
ansible_python_interpreter={sys.executable}
""")
    home = tmp / "old"
    log = tmp / "sql.log"
    config = dict(cluster="cluster1", doris_home=str(home), dest_filepath=str(tmp),
                  doris_filepath=str(tmp / "old.zip"), newdoris_home=str(tmp / "new"),
                  newdoris_destpath=str(tmp), newdoris_filepath=str(tmp / "new.zip"),
                  doris_mysql_client=str(tmp / "mysql"), doris_timeout=8, doris_health_retries=1)
    components = {"fe": "query_port", "be": "heartbeat_service_port", "broker": "broker_ipc_port"}
    for component, key in components.items():
        sock = socket.socket()
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", 0))
        config[key] = sock.getsockname()[1]
        threading.Thread(target=serve, args=(tmp / component, sock, done), daemon=True).start()
        source = tmp / f"{component}.conf"
        source.write_text("# keep\npriority_networks = old\npriority_networks=duplicate\n")
        config[component + "_conf_path"] = str(source)
    for version in ("old", "new"):
        with zipfile.ZipFile(tmp / f"{version}.zip", "w") as package:
            for component in components:
                directory = "apache_hdfs_broker" if component == "broker" else component
                prefix = f"{version}/{directory}"
                package.writestr(f"{prefix}/conf/{directory}.conf", "package default\n")
                package.writestr(f"{prefix}/lib/version", version)
                for op, cmd in (("start", "touch"), ("stop", "rm -f")):
                    package.writestr(f"{prefix}/bin/{op}_{component}.sh", f'{cmd} "{tmp}/{component}"\n')
    major = os.environ.get("DORIS_SMOKE_MAJOR")
    if major:
        assert major in ("2", "3", "4")
        arch = "arm64" if platform.machine() in ("arm64", "aarch64") else "x64-noavx2"
        java = tmp / "jdk/bin/java"
        java.parent.mkdir(parents=True)
        version = "1.8.0_392" if major == "2" else "17.0.10"
        java.write_text(f"""#!/bin/sh
echo 'openjdk version "{version}"' >&2
""")
        java.chmod(0o700)
        config.update(java_home=str(tmp / "jdk"), fe_conf_path="", be_conf_path="")
        for index, name in enumerate(("old", "new")):
            root = tmp / "source" / name
            with zipfile.ZipFile(tmp / f"{name}.zip") as z:
                z.extractall(root.parent)
            for directory, artifact in (("fe", "fe.jar"), ("be", "doris_be"), ("apache_hdfs_broker", "broker.jar")):
                (root / directory / "lib" / artifact).touch()
                (root / directory / "conf" / f"{directory}.conf").write_text(
                    "# keep\nJAVA_OPTS_FOR_JDK_17=-Xmx1g\npriority_networks = duplicate\n")
            archive = tmp / f"apache-doris-{major}.0.{index}-bin-{arch}.tar.gz"
            with tarfile.open(archive, "w:gz") as dist:
                dist.add(root, arcname="different-root" if index == 0 else ".")
            config["newdoris_filepath" if index else "doris_filepath"] = str(archive)

    mysql = tmp / "mysql"
    mysql.write_text(f"""#!/bin/sh
read sql
echo "$sql" >> "{log}"
case "$sql" in
'SHOW FRONTENDS;') printf 'Host\\tEditLogPort\\tAlive\\tIsMaster\\tRole\\n127.0.0.1\\t9010\\ttrue\\ttrue\\tFOLLOWER\\n127.0.0.2\\t9010\\ttrue\\ttrue\\tFOLLOWER\\n';;
'SHOW BACKENDS;')
    if test -f "{tmp}/missing"; then exit 0; fi
    alive=true
    if test -f "{tmp}/fail" && grep -q new "{home}/be/lib/version"; then alive=false; fi
    printf 'IP\\tHeartbeatPort\\tAlive\\n127.0.0.1\\t{config["heartbeat_service_port"]}\\t%s\\n' "$alive";;
'SHOW BROKER;') printf 'Name\\tHost\\tPort\\tAlive\\nbroker1\\t127.0.0.1\\t{config["broker_ipc_port"]}\\ttrue\\n';;
esac
""")
    mysql.chmod(0o700)
    run("scale_be", "-e", "action=bad", failure="Require an explicit direction")
    run("scale_fe", "-e", "action=in", failure="Refuse to drop a leader")
    run("setup")
    for component in ("fe", "be"):
        content = (home / component / "conf" / f"{component}.conf").read_text()
        assert content.count("priority_networks") == 1 and "# keep" in content, content
        assert str(config[components[component]]) in content, content
    if major:
        assert (home / "fe/doris-meta").is_dir()
        assert "JAVA_OPTS_FOR_JDK_17" in (home / "fe/conf/fe.conf").read_text()
    run("add_roles")
    assert "ALTER" not in log.read_text()
    (tmp / "missing").touch()
    run("scale_be", "-e", "action=out")
    assert 'ALTER SYSTEM ADD BACKEND "127.0.0.1:' in log.read_text()
    (tmp / "missing").unlink()
    run("scale_be", "-e", "action=in")
    assert 'ALTER SYSTEM DECOMMISSION BACKEND "127.0.0.1:' in log.read_text()
    assert (tmp / "be").exists()
    run("stop_all")
    assert not any((tmp / key).exists() for key in components)
    run("start_all")
    (tmp / "fail").touch()
    run("upgrade", failure="Wait for Doris to report")
    assert (home / "be/lib/version").read_text() == "new"
    assert (home / "fe/lib/version").read_text() == "old"
    (tmp / "fail").unlink()
    run("upgrade")
    for directory in ("fe", "be", "apache_hdfs_broker"):
        assert (home / directory / "lib/version").read_text() == "new"
        assert any(path.read_text() == "old" for path in (home / directory).glob("previous-*/lib/version"))
    assert "# keep" in (home / "fe/conf/fe.conf").read_text()


if __name__ == "__main__":
    event = threading.Event()
    with tempfile.TemporaryDirectory() as workdir:
        try:
            smoke(Path(workdir), event)
        finally:
            event.set()
