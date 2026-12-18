"""Small synthetic tarballs, no remote hosts or Doris binaries required."""
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from ansible.errors import AnsibleFilterError
import yaml

from core.filter_plugins.doris_release import (
    inspect_package, integrated_config, java_major, release,
)
from web.plan import initial_profile, plan, stage
from web.server import Console


def make_archive(path, root="distribution", broker=False, extra=()):
    names = ["be/lib/doris_be", "fe/lib/doris-fe.jar"]
    for role, directory in (("fe", "fe"), ("be", "be"), ("broker", "apache_hdfs_broker")):
        if role == "broker":
            if not broker:
                continue
            names.append(directory + "/lib/broker.jar")
        names.extend((f"{directory}/bin/start_{role}.sh", f"{directory}/bin/stop_{role}.sh",
                      f"{directory}/conf/{directory}.conf"))
    with tarfile.open(path, "w:gz") as archive:
        for name in names + list(extra):
            item = tarfile.TarInfo(str(Path(root) / name))
            archive.addfile(item, io.BytesIO())


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)

    def test_version_architecture_matrix(self):
        for version, java in (("2.0.15", 8), ("2.1.7", 8), ("3.0.7", 17), ("3.1.1", 17), ("4.0.1", 17), ("4.1.0", 17)):
            for variant in ("x64", "x64-noavx2", "arm64"):
                with self.subTest(version=version, variant=variant):
                    name = f"apache-doris-{version}-bin-{variant}.tar.gz"
                    info = release(name)
                    self.assertEqual(info["version"], version)
                    self.assertEqual(info["java"], [java])
                    self.assertEqual(info["avx2"], variant == "x64")
                    self.assertEqual(info["arch"], variant.split("-")[0])
                    p = dict(initial_profile(), doris_filepath="/packages/" + name,
                             dest_filepath="/opt", doris_home="/opt/doris", fe_conf_path="", be_conf_path="")
                    task, _ = plan(p, dict(operation="setup", mode="offline"))
                    self.assertEqual(task["package"], info)

    def test_legacy_and_invalid(self):
        self.assertFalse(release("PALO-0.15.1-rc09-binary.tar.gz")["modern"])
        for suffix in ("3.1.2-src", "4.0.0-cloud-bin-x64", "5.0.0-bin-arm64", "2.1.2-bin-arm64-noavx2"):
            with self.assertRaises(ValueError):
                release("apache-doris-" + suffix + ".tar.gz")
        for setting in ("deploy_mode = cloud", "meta_service_endpoint = 10.0.0.1:5000", "cloud_unique_id=x"):
            with self.assertRaises(AnsibleFilterError):
                integrated_config(setting)
        self.assertEqual(java_major('openjdk version "1.8.0_392"'), 8)
        self.assertEqual(java_major('java version "17.0.10"'), 17)
        self.assertEqual(java_major("invalid"), 0)

    def test_real_layout_and_optional_broker(self):
        path = self.directory / "apache-doris-3.0.7-bin-x64.tar.gz"
        for root in (".", "apache-doris-3.0.7-bin-x64", "nested/wrapped"):
            make_archive(path, root)
            self.assertEqual(inspect_package(path)["root"], root)
            with self.assertRaisesRegex(ValueError, "broker"):
                inspect_package(path, True)
        make_archive(path, "apache-doris-2.1.7-bin-x64")
        with self.assertRaisesRegex(ValueError, "版本"):
            inspect_package(path)
        make_archive(path, extra=["../escape"])
        with self.assertRaisesRegex(ValueError, "路径"):
            inspect_package(path)
        path.write_bytes(b"not a tarball")
        with self.assertRaises(ValueError):
            inspect_package(path)

    def test_web_inspection_and_staging(self):
        app = Console(self.directory)
        self.addCleanup(app.lockfile.close)
        path = self.directory / "apache-doris-4.0.1-bin-arm64.tar.gz"
        req = dict(path=str(path), broker=True, inspect=True)
        with self.assertRaisesRegex(ValueError, "找不到"):
            app.dispatch("/api/package", req)
        make_archive(path, broker=True)
        self.assertEqual(app.dispatch("/api/package", req)["root"], "distribution")
        profile = dict(initial_profile(), newdoris_filepath=str(path), upgrade_java_home="/jdk17")
        task, _ = plan(profile, dict(operation="upgrade", mode="offline"))
        self.assertEqual(task["package"]["version"], "4.0.1")
        stage(self.directory, profile, task)
        upgrade = yaml.safe_load((self.directory / "conf/upgrade_vars.yml").read_text())
        self.assertEqual(upgrade["java_home"], "/jdk17")
        self.assertEqual(upgrade["newdoris_filepath"], str(path))
