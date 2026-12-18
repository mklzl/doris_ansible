"""These tests execute Ansible only with --list-hosts. Live runs use a stub."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

from web.plan import OPERATIONS, initial_profile, inventory, plan, validate
from web.server import Console


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = Console(Path(tmp.name))
        self.addCleanup(self.app.lockfile.close)
        self.state = self.app.dispatch("/api/state", {})
        self.profile = self.state["profiles"]["cluster1"]
        self.request = dict(name="cluster1", revision=self.state["revisions"]["cluster1"],
                            mode="offline", operation="deploy")

    def submit(self, request):
        preview = self.app.dispatch("/api/plan", request)
        key = self.app.dispatch("/api/run", dict(request, plan=preview["id"]))
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            result = self.app.dispatch("/api/log", key)
            if result["job"]["status"] != "running":
                return result
            time.sleep(.1)
        self.fail("Timed out waiting for Ansible")

    def test_every_playbook_offline(self):
        seen = set()
        for op in OPERATIONS:
            if op in ("check_env", "setup", "add_roles"):
                continue  # Covered by deploy.
            with self.subTest(operation=op):
                result = self.submit(dict(self.request, operation=op, direction="out", targets=["192.0.2.8"]))
                job = result["job"]
                seen.update(job["steps"])
                self.assertEqual(job["status"], "success", result["log"])
                self.assertEqual(job["completed"], len(job["steps"]))
                self.assertTrue(all(cmd.endswith("--list-hosts") for cmd in job["commands"]))
                self.assertIn("192.0.2.8" if op.startswith("scale_") else job["master"], result["log"])
                self.assertNotIn("Unable to parse", result["log"])
        self.assertEqual(seen, set(OPERATIONS) - {"deploy"})

    def test_scale_matches_role_and_direction(self):
        master = next(n["host"] for n in self.profile["nodes"] if "master" in n["roles"])
        follower = next(n["host"] for n in self.profile["nodes"] if "follower" in n["roles"])
        for component in ("fe", "be", "broker"):
            req = dict(self.request, operation="scale_" + component, direction="in", targets=[follower])
            task, commands = plan(self.profile, req)
            self.assertEqual(json.loads(commands[0][4])["action"], "in")
            groups = inventory(self.profile, component, task["targets"])["all"]["children"]
            self.assertEqual(list(groups["cluster1.scale_" + component]["hosts"]), [follower])
            for targets in ([], ["192.0.2.7"], [follower, follower]):
                with self.assertRaises(ValueError):
                    plan(self.profile, dict(req, targets=targets))
        for direction in ("in", "out"):
            with self.assertRaises(ValueError):
                plan(self.profile, dict(self.request, operation="scale_fe", direction=direction, targets=[master]))

    def test_save_isolated_and_stale_plans_rejected(self):
        req = self.request
        task = self.app.dispatch("/api/plan", req)
        original = initial_profile()
        changed = dict(self.profile, ssh_port=2202)
        self.app.dispatch("/api/save", dict(profile=changed, revision=req["revision"]))
        self.assertEqual(initial_profile(), original)
        self.assertEqual(self.app.dispatch("/api/state", {})["profiles"]["cluster1"]["ssh_port"], 2202)
        with self.assertRaises(ValueError):
            self.app.dispatch("/api/run", dict(req, plan=task["id"]))
        with self.assertRaises(ValueError):
            self.app.dispatch("/api/save", dict(profile=changed))

    def test_live_guard_and_failure_stops_deployment(self):
        req = dict(self.request, mode="live")
        with self.assertRaises(ValueError):
            self.app.dispatch("/api/plan", req)
        self.app.allow_execute = True
        task = self.app.dispatch("/api/plan", req)
        with self.assertRaises(ValueError):
            self.app.dispatch("/api/run", dict(req, plan=task["id"]))
        with self.assertRaises(ValueError):
            self.app.dispatch("/api/run", dict(req, operation="stop_all", plan=task["id"], confirm="cluster1"))
        with patch("web.server.subprocess.run", return_value=CompletedProcess([], 2)) as run:
            result = self.submit(dict(req, confirm="cluster1"))
            self.assertEqual(run.call_count, 1)
            self.assertNotIn("--list-hosts", run.call_args.args[0])
            self.assertEqual(result["job"]["status"], "failed")
            self.assertIn("退出码 2", result["log"])

    def test_reject_malformed_settings_and_commands(self):
        for invalid in (dict(name="../move"), dict(query_port=99999), dict(doris_home="/tmp/{{x}}"),
                        dict(nodes=[]), dict(ssh_user="x -o"), dict(fe_ip_conf="bad")):
            with self.assertRaises(ValueError):
                validate(dict(self.profile, **invalid))
        for op in ("shell", "../config", "scale_ssh"):
            with self.assertRaises(ValueError):
                plan(self.profile, dict(self.request, operation=op))
