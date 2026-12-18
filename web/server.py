"""Single-operator loopback console. Start with python -m web.server."""
import argparse
import fcntl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import ansible

from core.filter_plugins.doris_release import release, inspect_package

from .plan import ROOT, initial_profile, plan, require, revision, stage, validate

STATIC = Path(__file__).parent / "static"
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css"), "/cluster.svg": ("cluster.svg", "image/svg+xml")}


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False))
    tmp.replace(path)


class Console:
    def __init__(self, directory, allow_execute=False):
        self.directory = directory
        directory.mkdir(mode=0o700, exist_ok=True)
        self.lockfile = (directory / "lock").open("a")
        fcntl.flock(self.lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.lock = threading.Lock()
        self.allow_execute = allow_execute
        self.profiles = directory / "profiles.json"
        if not self.profiles.exists():
            write_json(self.profiles, {"cluster1": initial_profile()})
        self.jobs = json.loads((directory / "jobs.json").read_text()) if (directory / "jobs.json").exists() else []
        for job in self.jobs:
            if job["status"] == "running":
                job.update(status="interrupted", ended=time.time())
        self.persist()

    def persist(self):
        write_json(self.directory / "jobs.json", self.jobs)

    def dispatch(self, route, data):
        # Scanning a large archive must not block task logs or status requests.
        if route == "/api/package":
            path = data["path"]
            info = release(path)
            if data.get("inspect"):
                require(info["modern"], "包结构检查适用于 Doris 2.x、3.x、4.x 标准二进制安装包")
                require(Path(path).is_absolute() and Path(path).is_file(), "控制端找不到该安装包，请检查绝对路径")
                return inspect_package(path, bool(data.get("broker")))
            return info
        with self.lock:
            profiles = json.loads(self.profiles.read_text())
            if route == "/api/state":
                return dict(profiles=profiles, version=ansible.__version__, allowExecute=self.allow_execute,
                            revisions={name: revision(p) for name, p in profiles.items()}, jobs=self.jobs)
            if route == "/api/log":
                job = next((j for j in self.jobs if j["key"] == data["key"]), None)
                require(job, "找不到任务")
                with (self.directory / (job["key"] + ".log")).open("rb") as log:
                    log.seek(max(0, log.seek(0, 2) - 256000))
                    return dict(job=job, log=log.read().decode(errors="replace"))
            if route == "/api/save":
                p = data["profile"]
                validate(p)
                require(set(p) == set(profiles["cluster1"]), "参数字段不匹配")
                name = p["name"]
                require(name not in ("setup_vars", "upgrade_vars"), "集群名与配置文件冲突")
                require(data.get("revision") == (revision(profiles[name]) if name in profiles else None),
                        "集群名已存在或配置已更新，请刷新后重试")
                profiles[name] = p
                write_json(self.profiles, profiles)
                return {"name": name}
            require(route in ("/api/plan", "/api/run"), "未知接口")
            profile = profiles[data["name"]]
            require(data["revision"] == revision(profile), "配置已变更，请刷新后重试")
            task, commands = plan(profile, data)
            if task["mode"] == "live":
                require(self.allow_execute, "当前服务仅允许离线校验")
            if route == "/api/plan":
                return task
            require(data.get("plan") == task["id"], "执行计划已失效，请重新预览")
            require(task["mode"] == "offline" or data.get("confirm") == task["name"], "请输入正确的集群名")
            require(not any(j["status"] == "running" for j in self.jobs), "已有任务正在运行，请稍后再试")
            key = secrets.token_hex(10)
            job = dict(task, key=key, started=time.time(), status="running", completed=0)
            (self.directory / (key + ".log")).touch(mode=0o600)
            self.jobs.insert(0, job)
            self.persist()
            threading.Thread(target=self.run, args=(job, profile, commands), daemon=False).start()
            return {"key": key}

    def run(self, job, profile, commands):
        status = "failed"
        try:
            with tempfile.TemporaryDirectory(dir=self.directory) as tmp, (self.directory / (job["key"] + ".log")).open("a") as log:
                try:
                    stage(Path(tmp), profile, job)
                    binary = Path(sys.executable).with_name("ansible-playbook")
                    executable = str(binary) if binary.is_file() else shutil.which("ansible-playbook")
                    require(executable, "未找到 ansible-playbook，请检查虚拟环境")
                    for index, argv in enumerate(commands):
                        print("$", job["commands"][index], file=log, flush=True)
                        env = {**os.environ, "ANSIBLE_NOCOLOR": "1", "PYTHONUNBUFFERED": "1",
                               "ANSIBLE_LOCAL_TEMP": str(Path(tmp) / ".tmp")}
                        result = subprocess.run([executable, *argv[1:]], cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                                                stdout=log, stderr=subprocess.STDOUT, pass_fds=(self.lockfile.fileno(),))
                        if result.returncode:
                            print(f"任务停止，退出码 {result.returncode}", file=log)
                            return
                        with self.lock:
                            job["completed"] = index + 1
                            self.persist()
                    status = "success"
                    print("主机列表校验结束，未连接远端。" if job["mode"] == "offline" else "执行完成。", file=log)
                except Exception as exc:
                    print(f"执行失败：{exc}", file=log)
        finally:
            with self.lock:
                job.update(status=status, ended=time.time())
                self.persist()


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, content, kind="application/json"):
        if not isinstance(content, bytes):
            content = json.dumps(content, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(content)

    def local(self):
        host = self.headers.get("Host")
        return host in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}") and (
            self.headers.get("Origin") in (None, "http://" + host))

    def do_GET(self):
        if not self.local() or self.path not in ASSETS:
            return self.respond(404, {})
        filename, kind = ASSETS[self.path]
        content = (STATIC / filename).read_bytes()
        if self.path == "/":
            content = content.replace(b"__TOKEN__", self.server.token.encode())
        self.respond(200, content, kind)

    def do_POST(self):
        if not self.local() or self.headers.get("X-Console-Token") != self.server.token:
            return self.respond(403, {"error": "会话已失效，请刷新页面"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            require(0 < size <= 128000 and self.headers.get_content_type() == "application/json", "请求格式错误")
            data = json.loads(self.rfile.read(size))
            require(isinstance(data, dict), "请求格式错误")
            result = self.server.console.dispatch(self.path, data)
            self.respond(200, result)
        except ValueError as exc:
            self.respond(400, {"error": str(exc)})
        except (KeyError, TypeError, AttributeError):
            self.respond(400, {"error": "缺少必填参数或格式不正确"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument("--allow-execute", action="store_true", help="Enable real SSH operations after confirmation")
    args = parser.parse_args()
    os.umask(0o077)
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.console = Console(ROOT / ".doris-console", args.allow_execute)
        server.token = secrets.token_hex(32)
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
