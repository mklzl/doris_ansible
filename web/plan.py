"""Translate a validated console profile to an isolated Ansible project."""
import configparser
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import shlex
import shutil

import yaml

from core.filter_plugins.doris_release import release

ROOT = Path(__file__).resolve().parents[1]
OPERATIONS = {
    "deploy": "集群部署", "check_env": "环境检查", "setup": "安装集群",
    "add_roles": "注册节点", "start_all": "启动集群", "stop_all": "停止集群",
    "upgrade": "滚动升级", "scale_fe": "FE", "scale_be": "BE", "scale_broker": "Broker",
}
PORTS = ("query_port", "edit_log_port", "heartbeat_service_port", "broker_ipc_port")
SETUP_PATHS = ("doris_filepath", "dest_filepath", "doris_home", "fe_conf_path", "be_conf_path", "java_home")
UPGRADE_PATHS = ("newdoris_filepath", "newdoris_destpath", "newdoris_home", "upgrade_java_home")
ROLES = ("master", "follower", "be", "broker")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def initial_profile():
    ini = configparser.ConfigParser(allow_no_value=True, delimiters=("=",))
    ini.read(ROOT / "inventory.example.ini")
    nodes = {}
    for role, group in zip(ROLES, ("master", "follower", "backends", "brokers")):
        for host in ini["cluster1." + group]:
            nodes.setdefault(host, []).append(role)

    def read(name):
        return yaml.safe_load((ROOT / "conf" / (name + ".yml")).read_text())

    setup, network, upgrade = read("setup_vars"), read("cluster1"), read("upgrade_vars")
    profile = dict(name="cluster1", nodes=[dict(host=h, roles=r) for h, r in nodes.items()],
                   ssh_user="root", ssh_port=22, doris_mysql_user="root", doris_broker_name="broker1",
                   doris_timeout=120, doris_require_avx2=True, upgrade_broker=True)
    profile.update({k: setup[k] for k in (*SETUP_PATHS, *PORTS)})
    for key in ("doris_mysql_user", "doris_broker_name", "doris_timeout", "doris_require_avx2"):
        if key in setup:
            profile[key] = setup[key]
    profile.update({k: network[k] for k in ("fe_ip_conf", "be_ip_conf")})
    profile.update({k: upgrade[k] for k in UPGRADE_PATHS[:-1]})
    profile.update(upgrade_java_home=upgrade["java_home"], upgrade_broker=upgrade.get("upgrade_broker", True))
    return profile


def check_host(host):
    require(isinstance(host, str) and 0 < len(host) <= 253, "请输入主机地址")
    if re.fullmatch(r"[.0-9]+", host):
        try:
            ip = ipaddress.IPv4Address(host)
        except ValueError:
            raise ValueError("无效的 IPv4 地址")
        require(not (ip.is_unspecified or ip.is_loopback or ip.is_multicast), "请填写远端主机地址")
    else:
        require(host.lower() not in ("all", "ungrouped", "localhost", "localhost.localdomain")
                and all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", part)
                        for part in host.split(".")), "主机名不合法")


def validate(profile):
    require(isinstance(profile, dict) and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,39}", profile["name"]),
            "集群名请以字母开头，仅使用字母、数字、下划线和短横线，最多 40 个字符")
    require(isinstance(profile["nodes"], list) and 1 <= len(profile["nodes"]) <= 500, "请配置 1 至 500 台主机")
    seen, masters = set(), 0
    for node in profile["nodes"]:
        host, roles = node["host"], node["roles"]
        check_host(host)
        require(host.lower() not in seen, "主机地址重复")
        seen.add(host.lower())
        require(isinstance(roles, list) and roles and set(roles) <= set(ROLES)
                and len(set(roles)) == len(roles), "每台主机至少需要一个有效角色")
        require(not {"master", "follower"} <= set(roles), "同一台主机不能同时是 Master 和 Follower")
        masters += "master" in roles
    require(masters == 1, "集群必须有且仅有一个 FE Master")
    for key in (*PORTS, "ssh_port", "doris_timeout"):
        require(type(profile[key]) is int and 1 <= profile[key] <= 65535, f"{key} 应为 1 到 65535 的整数")
    require(len(set(profile[k] for k in PORTS)) == len(PORTS), "Doris 服务端口不能重复")
    for key in ("doris_filepath", "newdoris_filepath"):
        release(profile[key])
    for key in (*SETUP_PATHS, *UPGRADE_PATHS):
        path = profile[key]
        if key in ("fe_conf_path", "be_conf_path") and path == "":
            continue
        require(re.fullmatch(r"/[a-zA-Z0-9_./+@ -]{1,1023}", path) and not path.endswith("/")
                and ".." not in Path(path).parts and str(Path(path)) == path and not path.startswith("//"),
                f"{key} 请使用规范的绝对路径，不要以 / 结尾")
    for key in ("fe_ip_conf", "be_ip_conf"):
        try:
            for part in profile[key].split(";"):
                ipaddress.IPv4Network(part, strict=False)
        except (AttributeError, ValueError):
            raise ValueError(f"{key} 请使用 IPv4 网段，例如 192.168.1.0/24")
    for key in ("ssh_user", "doris_mysql_user"):
        require(re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_.-]{0,63}", profile[key]), f"{key} 用户名不合法")
    require(re.fullmatch(r"[a-zA-Z0-9_]{1,64}", profile["doris_broker_name"]), "Broker 名称不合法")
    for key in ("upgrade_broker", "doris_require_avx2"):
        require(type(profile[key]) is bool, f"{key} 必须为布尔值")


def revision(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def inventory(profile, component="", targets=()):
    name = profile["name"]
    groups = {}
    for role, group in zip(ROLES, ("master", "follower", "backends", "brokers")):
        groups[name + "." + group] = {"hosts": {node["host"]: {} for node in profile["nodes"]
                                                  if role in node["roles"]}}
    for group, children in (("frontends", ("master", "follower")),
                            ("doris_hosts", ("frontends", "backends", "brokers"))):
        groups[name + "." + group] = {"children": {name + "." + c: {} for c in children}}
    if component:
        groups[name + ".scale_" + component] = {"hosts": {h: {} for h in targets}}
    return {"all": {"children": groups}}


def plan(profile, request):
    validate(profile)
    op, mode = request["operation"], request["mode"]
    require(op in OPERATIONS and mode in ("offline", "live"), "无效的操作或模式")
    steps = ["check_env", "setup", "add_roles"] if op == "deploy" else [op]
    label = OPERATIONS[op]
    nodes = profile["nodes"]
    targets = [n["host"] for n in nodes]
    master = next(n["host"] for n in nodes if "master" in n["roles"])
    extra = dict(cluster=profile["name"], ansible_user=profile["ssh_user"], ansible_port=profile["ssh_port"])
    component = ""
    if op.startswith("scale_"):
        component = op[6:]
        direction, targets = request["direction"], request["targets"]
        require(direction in ("in", "out") and isinstance(targets, list) and 1 <= len(targets) <= 500,
                "请选择方向并指定目标节点")
        existing = {n["host"].lower() for n in nodes if ("follower" if component == "fe" else component) in n["roles"]}
        for h in targets:
            check_host(h)
            require(component != "fe" or h.lower() != master.lower(), "禁止扩缩容 Master")
            require((h.lower() in existing) == (direction == "in"), "缩容需选择现有成员，扩容需选择新成员")
        require(len({h.lower() for h in targets}) == len(targets), "目标主机重复")
        extra["action"] = direction
        label += " 扩容" if direction == "out" else " 缩容"
    if op == "upgrade":
        require(str(Path(profile["newdoris_home"]).parent) == profile["newdoris_destpath"]
                and profile["newdoris_home"] != profile["doris_home"], "请检查升级目录，必须与原安装目录分开，并位于解压目录下")
    package = None
    if op == "upgrade":
        package = release(profile["newdoris_filepath"])
    elif op in ("deploy", "check_env", "setup") or extra.get("action") == "out":
        package = release(profile["doris_filepath"])
        if package["modern"]:
            require(str(Path(profile["doris_home"]).parent) == profile["dest_filepath"],
                    "Doris 安装目录必须是解压目录的直接子目录")
    commands = []
    for step in steps:
        argv = ["ansible-playbook", "-i", "inventory.yml", "-e", json.dumps(extra, separators=(",", ":")),
                "core/" + step + ".yml"]
        if mode == "offline":
            argv.append("--list-hosts")
        commands.append(argv)
    result = dict(name=profile["name"], operation=op, label=label, mode=mode, steps=steps, master=master,
                  targets=targets, component=component, commands=[shlex.join(c) for c in commands],
                  revision=revision(profile))
    if package:
        result["package"] = package
    result["id"] = revision(result)
    return result, commands


def stage(directory, profile, task):
    """Only explicit settings enter the playbooks. Never accept arbitrary extra-vars."""
    shutil.copytree(ROOT / "core", directory / "core", ignore=shutil.ignore_patterns("__pycache__"))
    (directory / "conf").mkdir()
    setup = {k: profile[k] for k in (*SETUP_PATHS, *PORTS, "doris_timeout", "doris_mysql_user",
                                     "doris_broker_name", "doris_require_avx2")}
    upgrade = {k: profile[k] for k in (*UPGRADE_PATHS[:-1], "upgrade_broker")}
    upgrade["java_home"] = profile["upgrade_java_home"]
    files = {"inventory.yml": inventory(profile, task["component"], task["targets"]),
             "conf/setup_vars.yml": setup, "conf/upgrade_vars.yml": upgrade,
             "conf/" + profile["name"] + ".yml": {k: profile[k] for k in ("fe_ip_conf", "be_ip_conf")}}
    for filename, data in files.items():
        (directory / filename).write_text(yaml.safe_dump(data, sort_keys=False))
