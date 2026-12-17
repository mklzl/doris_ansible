# Doris Ansible

用 Ansible 安装和管理采用 FE、BE、可选 HDFS Broker 目录结构的 Apache Doris 集群。保留原有 9 个 `core/*.yml` 命令入口。示例配置沿用旧版 PALO 包路径，使用前请换成实际安装包、目录和 Java 版本。

**扩容用 `action=out`，缩容用 `action=in`。** 旧版 README 中有一组示例写反。请检查已经复制到脚本或运维平台的命令。

## 使用 Web 控制台

在 Linux 或 macOS 的 Ansible 控制机上，从仓库根目录启动。页面资源全部本地提供，无需 Node.js 或前端构建。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r web/requirements.txt
.venv/bin/python -m web.server
```

打开 [Doris Ansible 控制台](http://127.0.0.1:8765/)。首次启动会从仓库的示例清单和配置生成 `cluster1`。页面展示的是已配置的节点和角色，不能据此判断服务是否在线。

1. 点击左上角集群名，新建集群或切换已有集群。在「节点管理」选择一个 Master，并分配 Follower、BE 和 Broker。在「参数配置」填写安装路径、SSH 账户和端口，分别保存。
2. 在「集群部署」预览命令、目标主机和 Master。默认使用 `ansible-playbook --list-hosts` 离线校验，不连接远端。校验通过只代表能解析主机列表，不代表环境检查或实际部署成功。
3. 需要真实操作时，先确认当前没有在运行的任务，停止原进程，用下方命令重新启动。刷新页面，在右上角选择「真实执行」，检查执行计划并输入集群名。刷新页面或切换集群会恢复离线模式。

```bash
.venv/bin/python -m web.server --allow-execute
```

| 页面 | 可执行操作 |
| --- | --- |
| 集群部署 | 环境检查、安装集群、注册节点。可分步运行，整套部署在某一步失败后会停止 |
| 服务启停 | 按顺序启动或停止整个集群 |
| 集群扩缩容 | 选择 FE、BE 或 Broker，输入扩容目标或勾选缩容成员。确认操作生效后手动同步节点清单，尤其要等待 BE 数据迁移完成 |
| 滚动升级 | 保存新包路径、解压目录、Java 和 Broker 选项后逐台升级。执行前请阅读下方升级注意事项 |
| 任务记录 | 查看任务进度和输出。关闭日志弹窗不会停止任务。页面显示并下载最近 256000 字节的日志，完整文件保存在本机 |

**运行范围**。控制台仅监听本机回环地址，默认端口为 8765，可用 `--port` 调整。仅用于可信、单用户的控制机，不提供多用户身份认证。任何可以访问该端口的本机用户都能使用控制台，请勿转发端口或将服务暴露到公网。真实执行使用启动账户的 SSH 配置和已信任的主机密钥。MySQL 客户端凭据仍在 Master 配置。

**配置和日志**。控制台将集群配置、任务记录和日志写入被 Git 忽略的 `.doris-console/`。日志可能含主机名和本地路径，请妥善保管。每次执行会从已保存配置生成临时 inventory 和变量文件，复用仓库的 playbook。控制台不会导入或覆盖已有的 `inventory.ini`，也不会自动同步命令行的配置修改。一次只运行一个任务，请避免与命令行同时操作同一集群。

## 准备环境

控制端需要 Python 和 Ansible。离线测试使用 Python 3.12 和 ansible-core 2.19.15。被管端需要 Linux、Python、解压工具和对应版本的 Java，Master 还需要 MySQL 命令行客户端。默认通过 SSH 使用 root，可以用 `-e ansible_user=...` 指定有对应目录权限的账户。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install 'ansible-core==2.19.15'
cp inventory.example.ini inventory.ini
```

先编辑以下文件，确认示例 IP 全部替换完成。所有命令均从仓库根目录执行。

| 文件 | 需要配置的内容 |
| --- | --- |
| [inventory.example.ini](inventory.example.ini) 的本地副本 `inventory.ini` | 每个集群的 Master、Follower、BE、Broker 和本次扩缩容目标。可通过子组生成 frontends 和 doris_hosts |
| [conf/setup_vars.yml](conf/setup_vars.yml) | 控制端安装包、fe.conf 和 be.conf 的绝对路径，被管端解压目录、安装目录、JAVA_HOME 和端口 |
| [conf/cluster1.yml](conf/cluster1.yml) | FE、BE 的 priority_networks。多集群时按集群名新建文件，例如 cluster2.yml |
| [conf/upgrade_vars.yml](conf/upgrade_vars.yml) | 升级包、临时解压父目录、包内顶层目录、Java 和是否升级 Broker |

inventory 中每个集群应有且仅有一个 Master。使用节点在 Doris 中注册的 IPv4 地址或主机名。使用别名时填写 `ansible_host`，该地址也用于注册和端口探测。示例里的点号分组名及兼容参数 `action` 在部分 Ansible 版本中会产生警告，请保留组名中的点号。执行时请包含 localhost，以便运行控制端校验。

**从旧配置迁移**。节点列表统一放进 inventory。旧版 `conf/<集群>.yml` 里的 master、follower、backends、brokers 可在核对后删除。原有 `conf/scale_*_vars.yml` 里的目标也应移到对应的 scale 组，再移除旧文件。安装和注册会检查旧集群列表，扩缩容会检查对应的旧扩缩容文件，发现冲突会停止。

默认在 Master 上通过 MySQL 客户端连接 127.0.0.1，用户名为 root。需要认证时请为远端执行账户配置受限权限的 MySQL 客户端配置文件。可在 setup_vars.yml 指定 `doris_mysql_client`、`doris_mysql_user` 和 `doris_broker_name`（默认 broker1）。不要把密码提交到仓库。

## 初始化与启停

```bash
ansible-inventory -i inventory.ini --graph
ansible-playbook -i inventory.ini -e cluster=cluster1 core/check_env.yml
ansible-playbook -i inventory.ini -e cluster=cluster1 core/setup.yml
ansible-playbook -i inventory.ini -e cluster=cluster1 core/add_roles.yml
```

1. 环境检查验证 Ansible 连通性、Java、MySQL 客户端和 BE 的 AVX2，并提示检查防火墙。确定安装包不要求 AVX2 时可设置 `doris_require_avx2: false`。
2. 安装时跳过已有的安装目录，按节点角色写入配置。FE 和 BE 使用控制端提供的配置文件，统一写入网段和相关端口，已有配置发生变化时会备份。Broker 使用包内配置并更新 IPC 端口。启动脚本通过环境变量获得 JAVA_HOME。
3. 先启动 Master，注册 Follower 再用 helper 启动，之后启动 BE 和 Broker。执行 add_roles 补齐缺失成员，已存在的地址和端口会跳过。最后通过 `SHOW FRONTENDS`、`SHOW BACKENDS` 和 `SHOW BROKER` 核对成员及 Alive 状态。

管理已有集群时，配置好实际目录、端口和节点分组后可直接执行启停命令。重新执行 setup 会同步配置，运行中的进程不会自动重启。启停按端口判断状态，须保证端口与服务对应且无其他进程占用。默认等待 120 秒，可用 `doris_timeout` 调整。

```bash
ansible-playbook -i inventory.ini -e cluster=cluster1 core/stop_all.yml
ansible-playbook -i inventory.ini -e cluster=cluster1 core/start_all.yml
```

## 扩缩容

只在本次操作对应的 `[cluster1.scale_fe]`、`[cluster1.scale_be]` 或 `[cluster1.scale_broker]` 中填写目标。下面以 BE 为例，FE 和 Broker 分别使用 `core/scale_fe.yml`、`core/scale_broker.yml`。执行前复核方向和主机列表，两个命令按需选一。

```bash
# 扩容
ansible-playbook -i inventory.ini -e 'cluster=cluster1 action=out' core/scale_be.yml

# 缩容
ansible-playbook -i inventory.ini -e 'cluster=cluster1 action=in' core/scale_be.yml
```

- FE 只管理 Follower。缩容前确认剩余的投票节点能维持多数派。脚本拒绝操作配置的 Master，删除前还会检查实际角色和 IsMaster。
- FE 和 Broker 在 DROP 成功后停进程。若 DROP 后停进程失败，请在该节点核对并手动处理残留进程。
- BE 缩容只提交 DECOMMISSION，不停进程、不删除数据。先检查副本与磁盘容量，再通过 SHOW BACKENDS 确认迁移和下线完成。
- 完成后更新常驻角色组，清空临时 scale 组。脚本不会改写 inventory。

## 滚动升级

先阅读[对应版本的 Doris 升级说明](https://doris.apache.org/docs/dev/admin-manual/cluster-management/upgrade/)，核对兼容性、备份元数据、检查副本和集群健康，并按版本要求处理副本修复与均衡。确认 inventory 中的 Master 与实际主节点一致。单 FE 重启期间会中断服务。

```bash
ansible-playbook -i inventory.ini -e cluster=cluster1 core/upgrade.yml
```

- `newdoris_home` 应为 `newdoris_destpath` 加上安装包顶层目录名。实际解压在该父目录下的独立临时目录。确保有足够空间容纳解压包、新二进制和备份。新包没有 Broker 且需要保留旧 Broker 时显式设置 `upgrade_broker: false`。
- 所有节点先检查包结构，再按 BE、Broker、Follower、Master 的顺序逐台更新。只替换 bin 和 lib，保留 conf、meta、storage 和 custom_lib。检查端口和 Doris 报告的 Alive 后再继续。升级后应另行核对版本、副本状态和业务查询。
- 任一步失败即停止后续批次。保留日志中记录的 `previous-*` 目录和失败现场，核对当前 bin、lib 与备份内容。先确认版本和元数据兼容性，再决定恢复方式。脚本不自动降级或回滚。成功后清理本次临时解压目录，旧二进制备份由运维人员在验证后清理。

## 开发与离线验证

入口 playbook 负责流程顺序，`core/plays/` 定义运行主机和批次，`core/tasks/` 复用单节点操作，`core/filter_plugins/doris.py` 解析 MySQL 批量输出。测试使用临时目录、模拟的 MySQL 客户端和本机回环端口，不需要实际 Doris 集群。集成测试需要 zip 解压工具。

```bash
python -m unittest discover -s tests -v
python tests/smoke.py
```

离线测试无法验证实际版本的包布局、脚本行为、选主、元数据兼容性和副本迁移。上线前请在同版本测试集群演练。Ansible 的 `--check` 会跳过实际升级，部分成员查询和端口检查仍会执行。
