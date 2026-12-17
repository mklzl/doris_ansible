"""Controller-side helpers for Doris inventory and mysql --batch output."""

import re

from ansible.errors import AnsibleFilterError


def addresses(hosts, hostvars):
    result = []
    for host in hosts:
        address = str(hostvars[host].get("ansible_host", host))
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", address):
            raise AnsibleFilterError(f"Invalid Doris address: {address!r}")
        if address in result:
            raise AnsibleFilterError(f"Duplicate Doris address: {address}")
        result.append(address)
    return result


def same_targets(value, expected):
    """Old configuration files allow either a single address or a list."""
    return sorted([value] if isinstance(value, str) else value) == sorted(expected)


def member(output, component, address, port, broker_name="broker1"):
    """Return an exact endpoint match. Never treat an unknown schema as absence."""
    rows = output.splitlines()
    if not rows:
        # The mysql CLI emits no header for an empty result.
        return {}
    columns = rows[0].lower().split("\t")
    host = "host" if "host" in columns else "ip"
    key = {"fe": "editlogport", "be": "heartbeatport", "broker": "port"}[component]
    required = {host, key, "alive"}
    if component == "broker":
        required.add("name")
    if not required.issubset(columns):
        raise AnsibleFilterError(f"Unexpected SHOW result for {component}: {columns}")
    for line in rows[1:]:
        fields = line.split("\t")
        if len(fields) != len(columns):
            raise AnsibleFilterError(f"Malformed SHOW result for {component}")
        row = dict(zip(columns, fields))
        if row[host] != address or row[key] != str(port):
            continue
        if component == "broker" and row["name"] != broker_name:
            continue
        return row
    return {}


class FilterModule:
    def filters(self):
        return {
            "doris_addresses": addresses,
            "doris_same_targets": same_targets,
            "doris_member": member,
        }
