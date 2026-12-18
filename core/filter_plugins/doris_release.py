"""Shared release policy for the console and Ansible controller."""
from pathlib import Path, PurePosixPath
import re
import tarfile

from ansible.errors import AnsibleFilterError


BINARY = re.compile(
    r"(?:apache-)?doris-(?P<version>[234]\.\d+\.\d+(?:\.\d+)?(?:-rc\d+)?)"
    r"-bin-(?P<arch>x64|x86_64|amd64|arm64|aarch64)(?P<noavx>-noavx2)?\.(?:tar\.gz|tgz|tar\.xz)",
    re.I,
)


def release(path):
    name = Path(path).name
    match = BINARY.fullmatch(name)
    if not match:
        if name.lower().startswith(("apache-doris-", "doris-")):
            raise ValueError("请使用 Doris 2.x、3.x 或 4.x 存算一体二进制包，例如 apache-doris-3.0.7-bin-x64.tar.gz")
        return dict(modern=False, version="", arch="", java=[], avx2=False)
    version = match["version"]
    arm = match["arch"].lower() in ("arm64", "aarch64")
    if arm and match["noavx"]:
        raise ValueError("ARM64 安装包不使用 noavx2 后缀")
    return dict(modern=True, version=version, arch="arm64" if arm else "x64",
                java=[8] if version.startswith("2.") else [17],
                avx2=not arm and not match["noavx"])


def java_major(output):
    match = re.search(r'\bversion\s+"(?:1\.)?(\d+)', output)
    return int(match[1]) if match else 0


def inspect_package(path, broker=False):
    """Find the actual distribution root, independent of the download filename."""
    info = release(path)
    if not info["modern"]:
        return info
    files = set()
    try:
        with tarfile.open(path, "r|*") as archive:
            for item in archive:
                part = PurePosixPath(item.name)
                if part.is_absolute() or ".." in part.parts or item.isdev():
                    raise ValueError("安装包包含不安全的文件路径或设备")
                if item.issym() or item.islnk():
                    link = PurePosixPath(item.linkname)
                    depth = len(part.parent.parts) if item.issym() else 0
                    if link.is_absolute():
                        raise ValueError("安装包包含绝对链接")
                    for component in link.parts:
                        depth += -1 if component == ".." else 1
                        if depth < 0:
                            raise ValueError("安装包包含越界链接")
                if item.isfile() or item.islnk() or item.issym():
                    files.add(str(part))
    except (OSError, EOFError, tarfile.TarError) as exc:
        raise ValueError(f"无法读取 Doris 安装包 {path}：{exc}") from exc

    marker = "fe/bin/start_fe.sh"
    roots = [f[:-len(marker)] for f in files if f == marker or f.endswith("/" + marker)]
    if len(roots) != 1:
        raise ValueError("安装包中必须存在唯一的 fe/bin/start_fe.sh")
    root = roots[0]
    declared = re.search(r"(?:^|/)apache-doris-(\d+\.\d+\.\d+(?:\.\d+)?)(?=-|/)", root, re.I)
    if declared and declared[1] != info["version"].split("-")[0]:
        raise ValueError("包内目录版本与安装包文件名不一致")
    required = ["be/lib/doris_be"]
    for role, directory in (("fe", "fe"), ("be", "be"), ("broker", "apache_hdfs_broker")):
        if role == "broker" and not broker:
            continue
        required += [f"{directory}/bin/{op}_{role}.sh" for op in ("start", "stop")]
        required.append(f"{directory}/conf/{directory}.conf")
        if role != "be" and not any(f.startswith(root + directory + "/lib/") and f.endswith(".jar") for f in files):
            raise ValueError(f"安装包缺少 {directory}/lib/*.jar")
    missing = [name for name in required if root + name not in files]
    if missing:
        raise ValueError("存算一体安装包缺少 " + ", ".join(missing))
    return dict(info, root=root.rstrip("/") or ".")


def integrated_config(text):
    for key, value in re.findall(r"(?im)^\s*([\w.]+)\s*=\s*([^#\n]*)", text):
        value = value.strip().strip("\"'").lower()
        key = key.lower()
        if ((key in ("deploy_mode", "cluster_mode") and value == "cloud")
                or (key in ("cloud_unique_id", "meta_service_endpoint") and value)
                or (key == "enable_cloud_mode" and value == "true")):
            raise AnsibleFilterError(f"存算一体模式不允许配置 {key}={value}")
    return text


class FilterModule:
    def filters(self):
        return {"doris_release": release, "doris_inspect_package": inspect_package,
                "doris_java_major": java_major, "doris_integrated_config": integrated_config}
