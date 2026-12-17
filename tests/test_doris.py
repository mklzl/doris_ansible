import unittest

from ansible.errors import AnsibleFilterError

from core.filter_plugins.doris import addresses, member, same_targets


class DorisFilters(unittest.TestCase):
    def test_inventory(self):
        hosts = {"fe": {"ansible_host": "10.1.1.1"}, "be": {}}
        self.assertEqual(addresses(["fe", "be"], hosts), ["10.1.1.1", "be"])
        self.assertTrue(same_targets("10.1.1.1", ["10.1.1.1"]))
        self.assertFalse(same_targets(["a"], ["b"]))
        for names in (["fe", "fe"], ['bad"host']):
            with self.assertRaises(AnsibleFilterError):
                addresses(names, {name: {} for name in names})

    def test_exact_endpoint(self):
        table = "IP\tAlive\tHeartbeatPort\n10.1.1.10\ttrue\t9050\n10.1.1.1\tfalse\t9051"
        self.assertFalse(member(table, "be", "10.1.1.1", 9050))
        self.assertEqual(member(table, "be", "10.1.1.1", 9051)["alive"], "false")
        self.assertFalse(member("", "be", "a", 9050))

    def test_broker_name(self):
        table = "Name\tHost\tPort\tAlive\na\th\t8000\ttrue"
        self.assertFalse(member(table, "broker", "h", 8000))
        self.assertTrue(member(table, "broker", "h", 8000, "a"))

    def test_unknown_or_truncated_output_fails_closed(self):
        for table in ("Unexpected", "Host\tEditLogPort\tAlive\nh\t9010"):
            with self.assertRaises(AnsibleFilterError):
                member(table, "fe", "h", 9010)
