"use strict";
const $ = (selector) => document.querySelector(selector);
const esc = (text) =>
  String(text ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const icons = {
  deploy: "M12 15 9 12c2-6 6-9 12-9 0 6-3 10-9 12Z M9 10H5l-3 4 6 1 1 6 4-3v-4 M5 18l-2 3 M15 9l1-1",
  nodes: "M9 3h6v5H9z M3 16h6v5H3z M15 16h6v5h-6z M12 8v4 M6 16v-4h12v4",
  config:
    "M4 6h10m4 0h2M4 12h2m4 0h10M4 18h8m4 0h4 M18 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M10 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M16 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  power: "M12 2v10 M6 5a9 9 0 1 0 12 0",
  scale: "M14 4h6v6 M20 4l-7 7 M4 14v6h6 M4 20l7-7",
  upgrade: "M12 16V3 M6 9l6-6 6 6 M4 15v5h16v-5",
  history: "M3 12a9 9 0 1 0 2-5.65L3 9 M3 4v5h5 M12 7v5l3 2",
  panel: "M3 4h18v16H3z M9 4v16",
  right: "m9 6 6 6-6 6",
  down: "m6 9 6 6 6-6",
  help: "M12 6c-3-2-6-2-10-1v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1Zm0 0v14",
  shield: "M12 2c3 2 6 3 9 3 0 10-3 14-9 17C6 19 3 15 3 5c3 0 6-1 9-3ZM8 12l3 3 5-6",
  terminal: "M4 5h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1ZM7 9l3 3-3 3m6 0h4",
  play: "M6 4.5q0-1 1-.5l13 7.5q1 .5 0 1L7 20q-1 .5-1-.5Z",
  edit: "m15 5 4 4 M4 20l4-1L21 6l-3-3L5 16Z M13 20h8",
  plus: "M12 5v14M5 12h14",
  close: "M6 6l12 12M6 18 18 6",
  server:
    "M4 4h16a1 1 0 0 1 1 1v5H3V5a1 1 0 0 1 1-1Zm-1 10h18v5a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1Z M6.5 7h1m-1 10h1",
  box: "m12 2 9 5v10l-9 5-9-5V7Z M3 7l9 5 9-5 M12 12v10 M7.5 4.5l9 5",
  layers: "m12 3 10 5-10 5L2 8Z M2 12l10 5 10-5 M2 16l10 5 10-5",
  user: "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21a8 6 0 0 1 16 0",
  globe: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM2 12h20 M12 2c-6 5-6 15 0 20 6-5 6-15 0-20Z",
  folder: "M3 5h7l2 3h9v12H3ZM3 11h18",
  port: "M4 5h16v12h-4v3H8v-3H4z M8 5v5 M12 5v5M16 5v5",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM12 11v5 M12 7v.4",
  check: "m4 12 5 5L20 6",
  refresh: "M20 11a8 8 0 1 0-2 6 M20 4v7h-7",
  copy: "M9 9h12v12H9z M5 15H3V3h12v2",
  trash: "M3 6h18 M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7",
  list: "M8 6h13M8 12h13M8 18h13 M3 6h.5M3 12h.5M3 18h.5",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
};
const icon = (name, size = 18) =>
  name
    ? `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[name]}"/></svg>`
    : "";
const btn = (action, label, glyph = "", classes = "btn", value = "") =>
  `<button type="button" class="${classes}" data-action="${action}" data-value="${esc(value)}">${icon(glyph, 16)}${label}</button>`;
const ib = (action, label, glyph, value = "") =>
  `<button type="button" class="icon" aria-label="${label}" title="${label}" data-action="${action}" data-value="${value}">${icon(glyph, 17)}</button>`;
const pages = {
  deploy: "集群部署",
  nodes: "节点管理",
  config: "参数配置",
  power: "服务启停",
  scale: "集群扩缩容",
  upgrade: "滚动升级",
  history: "任务记录",
};
const steps = [
  ["check_env", "环境检查", "检查 SSH 连通性、Java、MySQL 客户端和 AVX2"],
  ["setup", "安装集群", "分发安装包，写入配置并启动各节点服务"],
  ["add_roles", "注册节点", "向 Master 注册 Follower、BE 和 Broker"],
];
const modal = $("#modal");
let state,
  profile,
  page = "deploy",
  mode = "offline",
  draft,
  scale = { component: "be", direction: "out", text: "", selection: [] };
let pending, activeLog, pollTimer, toastTimer;
const live = () => mode === "live";
const modeName = (m) => (m === "live" ? "真实执行" : "离线校验");
const jobs = () => state.jobs.filter((j) => j.name === profile.name);
const active = () => state.jobs.find((j) => j.status === "running");
const statusName = (status, m) =>
  ({
    success: m === "live" ? "已完成" : "校验通过",
    running: m === "live" ? "执行中" : "校验中",
    failed: "失败",
    interrupted: "已中断",
    pending: m === "live" ? "待执行" : "待校验",
  })[status];
const status = (s, m = mode) => `<span class="status ${s}"><i class="dot"></i>${statusName(s, m)}</span>`;
const head = (title, actions = "") => `<div class="ph"><h2>${title}</h2>${actions}</div>`;
const heading = (intro, actions = "") =>
  `<div class="between heading"><div><h1>${pages[page]}</h1><p class="sub">${intro}</p></div><div class="actions">${actions}</div></div>`;
const note = (text) => `<p class="note">${icon("info", 15)}${text}</p>`;
function toast(text) {
  clearTimeout(toastTimer);
  $("#toast").textContent = text;
  $("#toast").hidden = false;
  toastTimer = setTimeout(() => ($("#toast").hidden = true), 3500);
}
async function api(route, data = {}) {
  const res = await fetch("/api/" + route, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Console-Token": $('meta[name="token"]').content },
    body: JSON.stringify(data),
  });
  const body = await res.json();
  if (!res.ok) throw Error(body.error || "请求失败");
  return body;
}
function alertError(error) {
  const box = modal.open ? $("#modal .error") : $("#form-error");
  if (box) {
    box.textContent = error.message;
    box.scrollIntoView({ block: "nearest" });
  } else toast(error.message);
}
function openModal(title, body, footer = "", large = false) {
  activeLog = null;
  modal.className = large ? "large" : "";
  modal.innerHTML = `<div class="dh between"><h2 id="dialogTitle">${title}</h2>${ib("close", "关闭", "close")}</div><div class="db">${body}<div class="error" role="alert"></div></div>${footer ? `<div class="df actions">${footer}</div>` : ""}`;
  modal.setAttribute("aria-labelledby", "dialogTitle");
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
const nav = (key) =>
  `<button class="nav ${page === key ? "active" : ""}" data-action="nav" data-value="${key}">${icon(key, 19)}${pages[key]}</button>`;
function frame() {
  const group = ["deploy", "nodes", "config"].includes(page)
    ? "集群管理"
    : page === "history"
      ? "任务中心"
      : "运维操作";
  $("#sidebar").innerHTML = `<div class="brand">
    <svg width="32" height="34" viewBox="0 0 34 36" aria-hidden="true"><path fill="#2459ea" d="m17 16 16 9-16 9L1 25z"/><path fill="#fff" d="m17 10 16 9-16 9L1 19z"/><path fill="#357bfd" d="m17 9 16 9-16 9L1 18z"/><path fill="#fff" d="m17 3 16 9-16 9L1 12z"/><path fill="#2464ff" d="M17 2 33 11 17 20 1 11Z"/><path fill="#75adff" d="m17 2 16 9-16 1-16-1z"/></svg>
    <div>Doris<span> Ansible</span></div></div>
    <button class="switch" data-action="switch"><span class="row">${icon("layers")}<span class="ell">${esc(profile.name)}</span></span>${icon("down", 15)}</button>
    <div class="nav-label">集群管理</div>${nav("deploy")}${nav("nodes")}${nav("config")}
    <div class="nav-label">运维操作</div>${nav("power")}${nav("scale")}${nav("upgrade")}
    <div class="nav-label">任务中心</div>${nav("history")}
    <div class="foot"><div class="engine"><div class="ansible"><svg width="24" height="24" viewBox="0 0 24 24"><path stroke="white" stroke-width="2" fill="none" stroke-linejoin="round" d="M5 20 12 4l7 16-10-8"/></svg></div><div>Ansible Core<small>v${esc(state.version)}</small></div><i class="dot" title="Ansible 已安装"></i></div></div>`;
  $("#bar").innerHTML =
    `<div class="row crumb">${ib("fold", "切换导航栏", "panel")}<span class="vr"></span><span>${group}</span>${icon("right", 14)}<strong>${pages[page]}</strong></div>
    <div class="row top-actions"><button class="mode ${live() ? "live" : ""}" data-action="mode">${icon("shield", 15)}${modeName(mode)}${icon("down", 13)}</button><i class="vr"></i><button aria-label="使用指南" data-action="help">${icon("help", 17)}<span class="help-text">使用指南</span></button></div>`;
}
function navigate(key) {
  page = key;
  document.body.classList.remove("open");
  draft = structuredClone(profile);
  render();
  window.scrollTo(0, 0);
}
function render() {
  frame();
  document.title = pages[page] + " · Doris Ansible";
  $("#main").innerHTML = {
    deploy: dashboard,
    nodes: nodePage,
    config: configPage,
    power: powerPage,
    scale: scalePage,
    upgrade: upgradePage,
    history: historyPage,
  }[page]();
  if ($("#package-info")) showPackage();
}
const roleLabel = { master: "FE Master", follower: "FE Follower", be: "BE", broker: "Broker" };
const badges = (n) =>
  `<span class="badges">${Object.keys(roleLabel)
    .filter((r) => n.roles.includes(r))
    .map((r) => `<span class="tag ${r}">${roleLabel[r]}</span>`)
    .join("")}</span>`;
function topology() {
  const nodes = profile.nodes,
    list = [...nodes]
      .sort((a, b) => Number(b.roles.includes("master")) - Number(a.roles.includes("master")))
      .slice(0, 3);
  return `<section class="panel topology">${head("集群拓扑", btn("nav", "编辑节点", "edit", "link", "nodes"))}
    <div class="canvas"><div class="root"><img src="/cluster.svg" alt=""><b class="ell">${esc(profile.name)}</b><small>${nodes.length} 台主机 · ${nodes.reduce((a, n) => a + n.roles.length, 0)} 个实例</small></div>
    <div class="hosts">${list
      .map((n, i) => {
        const y = 36 + ((list.length - 1) / 2 - i) * 72;
        return `<button class="host" data-action="node" data-value="${nodes.indexOf(n)}">
      <svg class="wire" viewBox="0 0 100 72" preserveAspectRatio="none" aria-hidden="true"><path d="M-14 ${y} H9 C 49 ${y} 37 36 83 36 H100"/></svg><span class="socket"></span>
      <span class="row"><span class="server">${icon("server", 17)}</span><span class="ip ell" title="${esc(n.host)}">${esc(n.host)}</span></span>${badges(n)}</button>`;
      })
      .join(
        "",
      )}</div>${nodes.length > 3 ? btn("nav", "查看全部 " + nodes.length + " 台 →", "", "link all-hosts", "nodes") : ""}</div></section>`;
}
function dashboard() {
  const file = profile.doris_filepath.split("/").pop();
  const version = file.match(/\d+\.\d+\.\d+(?:-rc\d+)?/i)?.[0] || file;
  const specs = [
    ["box", "安装版本", version],
    ["user", "SSH 用户", profile.ssh_user],
    ["port", "查询端口", profile.query_port],
    ["globe", "FE 网段", profile.fe_ip_conf],
    ["globe", "BE 网段", profile.be_ip_conf],
    ["folder", "解压目录", profile.dest_filepath],
  ];
  const results = steps.map(([op]) => {
    const job = jobs().find(
      (j) => j.mode === mode && j.revision === state.revisions[profile.name] && j.steps.includes(op),
    );
    if (!job) return "pending";
    const index = job.steps.indexOf(op);
    return index < job.completed ? "success" : index === job.completed ? job.status : "pending";
  });
  const count = results.filter((r) => r === "success").length;
  return (
    heading(
      "配置 Apache Doris 集群，按顺序完成环境检查、安装和节点注册。",
      btn("preview", "预览命令", "terminal", "btn", "deploy") +
        btn("plan", "开始部署", "play", "btn primary", "deploy"),
    ) +
    `<div class="overview">${topology()}<section class="panel params">${head("部署参数", btn("nav", "编辑参数", "edit", "link", "config"))}
    <div class="specs">${specs.map(([g, k, v], i) => `<div class="spec"><span>${icon(g, 16)}${k}</span><b class="ell ${i === 0 ? "tag" : ""}" title="${esc(i === 0 ? file : v)}">${esc(v)}</b></div>`).join("")}</div></section></div>
    <section class="panel flow">${head("部署流程", `<div class="progress-label"><div class="track"><i class="p${count}"></i></div>${count} / 3 ${live() ? "已完成" : "已校验"}</div>`)}
    <div class="steps">${steps.map(([op, label, desc], i) => `<div class="step"><span class="num">${results[i] === "success" ? icon("check", 17) : i + 1}</span><div><h3>${label}</h3><small>${op}.yml</small></div><div class="desc">${desc}</div>${status(results[i])}${btn("plan", "单步执行", "play", "btn sm", op)}</div>`).join("")}</div></section>` +
    note(
      live()
        ? "真实执行会通过 SSH 连接目标主机，任一步失败后停止后续步骤。"
        : "当前为离线校验模式，仅解析 Playbook 和主机列表，不会连接或修改远端主机。",
    )
  );
}

const saveBar = () =>
  `<div class="error" id="form-error" role="alert"></div><div class="form-buttons actions">${btn("revert", "撤销更改")}${btn("save", "保存配置", "check", "btn primary")}</div>`;
function nodePage() {
  return (
    heading(
      "一台主机可以部署多个组件。集群需要且只能有一个 FE Master。",
      btn("add", "添加主机", "plus", "btn primary"),
    ) +
    `<section class="panel">${head("主机清单", `<small>共 ${draft.nodes.length} 台</small>`)}
  <div class="table"><table class="node-editor"><thead><tr><th>主机地址</th><th>FE 角色</th><th class="center">BE</th><th class="center">Broker</th><th>操作</th></tr></thead><tbody>
  ${draft.nodes
    .map(
      (
        n,
        i,
      ) => `<tr><td><input data-host="${i}" aria-label="主机 ${i + 1}" placeholder="IPv4 或主机名" value="${esc(n.host)}"></td>
    <td><span class="mobile-label">FE 角色</span><select data-role="${i}" aria-label="FE 角色 ${i + 1}"><option value="">不部署</option>${["master", "follower"].map((r) => `<option value="${r}" ${n.roles.includes(r) ? "selected" : ""}>${r === "master" ? "Master" : "Follower"}</option>`).join("")}</select></td>
    ${["be", "broker"].map((r) => `<td><label class="check"><input type="checkbox" aria-label="${r} ${i + 1}" data-component="${r}" data-index="${i}" ${n.roles.includes(r) ? "checked" : ""}><span class="mobile-label">${roleLabel[r]}</span></label></td>`).join("")}
    <td>${ib("remove", "移除主机", "trash", i)}</td></tr>`,
    )
    .join("")}</tbody></table></div></section>` +
    note("保存仅更新控制台配置。请通过集群扩缩容完成实际成员变更，确认生效后再同步主机清单。") +
    saveBar()
  );
}
const fieldLabels = {
  doris_filepath: "Doris 安装包 · 控制端",
  dest_filepath: "解压目录",
  doris_home: "Doris 安装目录",
  java_home: "JAVA_HOME",
  fe_conf_path: "fe.conf · 留空使用包内配置",
  be_conf_path: "be.conf · 留空使用包内配置",
  ssh_user: "SSH 用户",
  ssh_port: "SSH 端口",
  doris_mysql_user: "MySQL 用户",
  doris_broker_name: "Broker 名称",
  doris_timeout: "启停超时（秒）",
  doris_require_avx2: "检查 BE 的 AVX2 支持（标准包自动判断）",
  fe_ip_conf: "FE 网段",
  be_ip_conf: "BE 网段",
  query_port: "查询端口",
  edit_log_port: "Edit Log 端口",
  heartbeat_service_port: "BE 心跳端口",
  broker_ipc_port: "Broker IPC 端口",
  newdoris_filepath: "新版本安装包 · 控制端",
  newdoris_destpath: "解压父目录",
  newdoris_home: "解压后的版本目录",
  upgrade_java_home: "升级 JAVA_HOME",
  upgrade_broker: "同时升级 Broker",
};
const fields = (title, keys) =>
  `<section class="panel">${head(title)}<div class="body fields">${keys
    .split(" ")
    .map((k) => {
      const value = draft[k];
      if (typeof value === "boolean")
        return `<label class="check"><input type="checkbox" data-field="${k}" ${value ? "checked" : ""}>${fieldLabels[k]}</label>`;
      return `<label>${fieldLabels[k]}<input data-field="${k}" type="${typeof value === "number" ? "number" : "text"}" value="${esc(value)}"></label>`;
    })
    .join("")}</div></section>`;

function packagePanel() {
  const upgrading = page === "upgrade";
  const path = draft[upgrading ? "newdoris_filepath" : "doris_filepath"];
  const version =
    path
      .split("/")
      .pop()
      .match(/doris-([234]\.\d+\.\d+(?:\.\d+)?(?:-rc\d+)?)-bin-/i)?.[1] || "";
  const arch = /arm64|aarch64/i.test(path) ? "arm64" : /noavx2/i.test(path) ? "x64-noavx2" : "x64";
  return `<section class="panel">
    ${head(upgrading ? "存算一体升级包" : "存算一体安装包", btn("inspect-package", "检查包结构", "box", "link"))}
    <div class="body stack">
      <div class="package-builder">
        <label class="field">版本系列<select id="major">${["2", "3", "4"].map((n) => `<option value="${n}" ${n === (version[0] || "3") ? "selected" : ""}>Doris ${n}.x</option>`).join("")}</select></label>
        <label class="field">完整版本号<input id="version" value="${esc(version || "3.0.7")}" placeholder="例如 3.0.7"></label>
        <label class="field">目标架构<select id="arch">${[
          ["x64", "x64 · AVX2"],
          ["x64-noavx2", "x64 · 无 AVX2"],
          ["arm64", "ARM64"],
        ]
          .map(
            ([value, label]) =>
              `<option value="${value}" ${arch === value ? "selected" : ""}>${label}</option>`,
          )
          .join("")}</select></label>
        ${btn("use-package", "生成路径", "check", "btn")}
      </div>
      <small>按当前目录填写包路径和版本目录，不会下载文件。${upgrading ? "请核对升级路径与版本兼容性。" : "生成后默认使用包内 FE、BE 配置，可在下方改为自定义文件。"}请确认目标机的 JAVA_HOME。</small>
      <div class="notice" role="status" id="package-info">正在识别已填写的安装包…</div>
    </div>
  </section>`;
}

function releaseText(info) {
  if (!info.modern) return "兼容模式 · 使用原有安装包目录和环境设置";
  return `Doris ${info.version} · 存算一体 · ${info.arch === "arm64" ? "ARM64" : info.avx2 ? "x64 AVX2" : "x64 无 AVX2"} · JDK ${info.java.join(" / ")}`;
}

let releaseTimer,
  releaseRequest = 0;
async function showPackage(inspect = false) {
  const output = $("#package-info");
  if (!output) return;
  const request = ++releaseRequest;
  const upgrading = page === "upgrade";
  const path = draft[upgrading ? "newdoris_filepath" : "doris_filepath"];
  const broker = draft.nodes.some((n) => n.roles.includes("broker")) && (!upgrading || draft.upgrade_broker);
  output.className = "notice";
  if (inspect) output.textContent = "正在控制端读取压缩包目录，请稍候…";
  try {
    const info = await api("package", { path, broker, inspect });
    if (request !== releaseRequest) return;
    output.textContent =
      releaseText(info) + (inspect ? ` · 结构检查通过，包内根目录为 ${info.root}` : " · 按文件名识别");
    const avx = $('[data-field="doris_require_avx2"]');
    if (avx) {
      avx.disabled = info.modern;
      avx.checked = info.modern ? info.avx2 : draft.doris_require_avx2;
    }
  } catch (err) {
    if (request !== releaseRequest) return;
    output.className = "notice warning";
    output.textContent = err.message;
  }
}

async function usePackage() {
  const version = $("#version").value.trim(),
    major = $("#major").value;
  if (!version.startsWith(major + ".") || !/^[234]\.\d+\.\d+(?:\.\d+)?(?:-rc\d+)?$/.test(version)) {
    $("#package-info").textContent = `请输入 ${major}.x 系列完整版本号`;
    return;
  }
  const upgrading = page === "upgrade",
    key = upgrading ? "newdoris_filepath" : "doris_filepath";
  const name = `apache-doris-${version}-bin-${$("#arch").value}`;
  const dirname = draft[key].slice(0, draft[key].lastIndexOf("/"));
  draft[key] = `${dirname}/${name}.tar.gz`;
  draft[upgrading ? "newdoris_home" : "doris_home"] =
    `${draft[upgrading ? "newdoris_destpath" : "dest_filepath"].replace(/\/+$/, "")}/${name}`;
  if (!upgrading) {
    draft.fe_conf_path = "";
    draft.be_conf_path = "";
    draft.doris_require_avx2 = $("#arch").value === "x64";
  }
  const javaKey = upgrading ? "upgrade_java_home" : "java_home";
  if (["/usr/java/jdk1.8.0_131", "/usr/lib/jvm/java-8", "/usr/lib/jvm/java-17"].includes(draft[javaKey])) {
    draft[javaKey] = major === "2" ? "/usr/lib/jvm/java-8" : "/usr/lib/jvm/java-17";
  }
  render();
  toast("路径已填写，请核对后保存");
}

function configPage() {
  return (
    heading("安装包和配置文件使用控制端绝对路径，其余路径均位于目标主机。") +
    packagePanel() +
    fields("安装与配置文件", "doris_filepath dest_filepath doris_home java_home fe_conf_path be_conf_path") +
    fields(
      "网络与端口",
      "fe_ip_conf be_ip_conf query_port edit_log_port heartbeat_service_port broker_ipc_port",
    ) +
    fields(
      "连接与环境",
      "ssh_user ssh_port doris_mysql_user doris_broker_name doris_timeout doris_require_avx2",
    ) +
    note("通过控制端的 SSH 密钥或 SSH Agent 登录，MySQL 凭据由 Master 上的客户端配置提供。") +
    saveBar()
  );
}
function powerPage() {
  return (
    heading("按组件依赖顺序管理整个集群。执行前请确认当前主机清单和服务端口。") +
    `<div class="grid2">${[
      ["start_all", "启动集群", "按 FE → BE → Broker 顺序启动，已监听服务端口的节点会跳过启动。", "play"],
      ["stop_all", "停止集群", "按 Broker → BE → FE 顺序停止。停止整个集群会中断业务访问。", "power"],
    ]
      .map(
        ([op, label, desc, g], i) =>
          `<section class="panel pad stack"><div class="title-line"><span class="op-icon ${i ? "red" : ""}">${icon(g, 23)}</span><h2>${label}</h2></div><p class="op-desc">${desc}</p><div class="between"><small class="mono">${op}.yml</small>${btn("plan", label, g, "btn " + (i ? "danger" : "primary"), op)}</div></section>`,
      )
      .join("")}</div>` +
    members()
  );
}
function members() {
  return `<section class="panel">${head("目标主机", btn("nav", "节点管理", "nodes", "link", "nodes"))}<div class="table"><table><thead><tr><th>主机地址</th><th>配置角色</th></tr></thead><tbody>${profile.nodes.map((n) => `<tr><td>${esc(n.host)}</td><td>${badges(n)}</td></tr>`).join("")}</tbody></table></div></section>`;
}
function scalePage() {
  const { component: c, direction: d } = scale;
  const eligible = profile.nodes.filter((n) => n.roles.includes(c === "fe" ? "follower" : c));
  return (
    heading("逐台变更集群成员，操作成功后请同步节点管理中的主机清单。") +
    `<section class="panel ops">${head("扩缩容设置")}<div class="body stack">
    <div class="field">目标组件<div class="tabs">${["fe", "be", "broker"].map((k) => btn("component", k === "broker" ? "Broker" : k.toUpperCase(), "", k === c ? "selected" : "", k)).join("")}</div></div>
    <div class="grid2">${[
      ["out", "扩容", "安装并注册新成员"],
      ["in", "缩容", c === "be" ? "提交 DECOMMISSION，不停止进程" : "移除成员后停止进程"],
    ]
      .map(([v, label, help]) =>
        btn(
          "direction",
          `<div>${label}<small>${help}</small></div>`,
          v === "out" ? "plus" : "scale",
          "choice " + (v === d ? "selected" : ""),
          v,
        ),
      )
      .join("")}</div>
    ${
      d === "out"
        ? `<label class="field">新增主机<textarea id="targets" rows="4" placeholder="输入 IPv4 或主机名，每行一个">${esc(scale.text)}</textarea></label>`
        : `<div class="field">选择要移除的成员<div class="host-list">${eligible.map((n) => `<label class="check"><input type="checkbox" data-target="${esc(n.host)}" ${scale.selection.includes(n.host) ? "checked" : ""}>${esc(n.host)}</label>`).join("") || '<span class="muted">暂无可移除的成员</span>'}</div></div>`
    }
    <div class="notice ${d === "in" ? "warning" : ""}">${d === "out" ? "扩容使用已保存的部署参数。" + (c === "fe" ? "新 FE 将以 Follower 身份加入。" : "请确认新主机符合运行环境要求。") : { fe: "只能移除 Follower。请确认剩余投票节点可以维持多数派。", be: "请先检查副本和磁盘容量。提交成功后，通过 SHOW BACKENDS 确认数据迁移和下线完成。", broker: "请确认没有业务依赖即将移除的 Broker。" }[c]}</div>
    <div id="form-error" class="error" role="alert"></div><div class="actions">${btn("preview", "预览命令", "terminal", "btn", "scale_" + c)}${btn("plan", d === "out" ? "开始扩容" : "开始缩容", "scale", "btn " + (d === "out" ? "primary" : "danger"), "scale_" + c)}</div>
  </div></section>`
  );
}
function upgradePage() {
  return (
    heading("先检查安装包结构，再逐台替换 bin 和 lib，保留配置、元数据和数据目录。") +
    packagePanel() +
    fields("升级参数", "newdoris_filepath newdoris_destpath newdoris_home upgrade_java_home upgrade_broker") +
    `<section class="panel">${head("升级顺序")}<div class="body stack"><div class="row wrap" id="order">${order()}</div>
    <div class="notice warning">升级前请核对版本兼容性，备份元数据并检查副本状态。健康检查失败将停止后续升级，不会自动回滚。</div></div></section>
    <div class="error" id="form-error" role="alert"></div><div class="form-buttons actions">${btn("save", "保存参数", "check")}${btn("preview", "预览命令", "terminal", "btn", "upgrade")}${btn("plan", "开始升级", "upgrade", "btn primary", "upgrade")}</div>`
  );
}
function order() {
  return ["BE", ...(draft.upgrade_broker ? ["Broker"] : []), "Follower", "Master"]
    .map((k) => `<span class="tag">${k}</span>`)
    .join(icon("right", 14));
}
function historyPage() {
  return (
    heading("查看当前集群的离线校验与真实执行记录。", btn("refresh", "刷新", "refresh")) +
    `<section class="panel">${head("任务列表", `<small>共 ${jobs().length} 条</small>`)}
  ${
    jobs().length
      ? `<div class="table"><table class="job-list"><thead><tr><th>操作</th><th>运行模式</th><th>开始时间</th><th>步骤</th><th>状态</th><th>日志</th></tr></thead><tbody>${jobs()
          .map(
            (j) =>
              `<tr><td>${esc(j.label)}</td><td>${modeName(j.mode)}</td><td>${new Date(j.started * 1000).toLocaleString("zh-CN", { hour12: false })}</td><td>${j.completed} / ${j.steps.length}</td><td>${status(j.status, j.mode)}</td><td>${btn("log", "查看日志", "terminal", "link", j.key)}</td></tr>`,
          )
          .join("")}</tbody></table></div>`
      : `<div class="empty">${icon("history", 36)}<p>当前集群暂无任务记录</p>${btn("nav", "前往部署", "deploy", "btn", "deploy")}</div>`
  }</section>`
  );
}

async function reload(name = profile?.name || localStorage.getItem("doris.cluster")) {
  state = await api("state");
  profile = Object.hasOwn(state.profiles, name) ? state.profiles[name] : state.profiles.cluster1;
  if (!state.allowExecute) mode = "offline";
}
function pick(name) {
  profile = state.profiles[name];
  localStorage.setItem("doris.cluster", name);
  mode = "offline";
  scale = { component: "be", direction: "out", text: "", selection: [] };
  modal.close();
  navigate("deploy");
}
function switcher() {
  openModal(
    "切换集群",
    Object.keys(state.profiles)
      .map((k) =>
        btn(
          "pick",
          `<div>${esc(k)}<small>${state.profiles[k].nodes.length} 台主机</small></div>`,
          "layers",
          "choice " + (profile.name === k ? "selected" : ""),
          k,
        ),
      )
      .join(""),
    btn("new", "新建集群", "plus", "btn primary"),
  );
}
function modes() {
  openModal(
    "运行模式",
    `<button class="choice ${!live() ? "selected" : ""}" data-action="offline">${icon("shield", 22)}<div>离线校验<small>调用 Ansible 列出匹配主机，不执行远端任务。</small></div></button>
    <button class="choice ${live() ? "selected" : ""}" data-action="live" ${state.allowExecute ? "" : "disabled"}>${icon("terminal", 22)}<div>真实执行<small>通过 SSH 操作主机，提交前需输入集群名。</small></div></button>
    ${state.allowExecute ? "" : '<div class="notice">当前服务未开启真实执行。如需部署，请在控制端停止当前服务，使用以下命令重新启动。</div><pre>.venv/bin/python -m web.server --allow-execute</pre>'}`,
  );
}
function help() {
  openModal(
    "使用指南",
    `<div class="guide stack">
    <div><h3>1　准备集群</h3>首次加载的是仓库示例。选择左上角的集群名可新建集群。在节点管理中设置唯一的 Master，按需分配 Follower、BE 和 Broker。</div>
    <div><h3>2　检查参数</h3>确认安装包、配置文件、Java 目录和端口。控制端需要能够免密 SSH 登录目标机，并已信任主机密钥。Master 需要可用的 MySQL 客户端凭据。</div>
    <div><h3>3　校验并部署</h3>离线校验只列出主机，无法验证 SSH 或依赖。通过右上角切换模式后，可单独执行环境检查，或按顺序运行完整流程。真实执行可能影响业务，请在测试集群先行验证。</div>
    <div><h3>4　跟进任务</h3>关闭日志窗口后任务继续运行，可在任务记录查看结果。配置和日志保存在控制机的 .doris-console 目录，不会改写仓库配置。扩缩容后需手动同步节点清单。</div></div>`,
    btn("mode", "运行模式", "shield", "btn primary"),
  );
}
async function save() {
  const { name } = await api("save", { profile: draft, revision: state.revisions[profile.name] });
  await reload(name);
  navigate(page);
  toast("配置已保存");
}
async function preview(op, commandsOnly = false) {
  if (page === "upgrade" && JSON.stringify(draft) !== JSON.stringify(profile))
    throw Error("请先保存修改后的升级参数");
  const req = { name: profile.name, operation: op, mode, revision: state.revisions[profile.name] };
  if (op.startsWith("scale_"))
    Object.assign(req, {
      direction: scale.direction,
      targets: scale.direction === "in" ? scale.selection : scale.text.split(/[\s,，]+/).filter(Boolean),
    });
  const task = await api("plan", req);
  if (profile.name !== req.name || mode !== req.mode) return;
  pending = { ...req, plan: task.id };
  const details = `<div class="detail"><span>集群名称</span><b>${esc(task.name)}</b><span>运行模式</span><b>${modeName(mode)}</b><span>目标主机</span><div>${task.targets.map(esc).join("、")}</div><span>Master</span><div>${esc(task.master)}</div><span>SSH 连接</span><div>${esc(profile.ssh_user)} · 端口 ${profile.ssh_port}</div></div>`;
  const message = live()
    ? "将连接上述主机，按计划执行实际操作。" +
      (op === "stop_all"
        ? "停止集群会中断业务。"
        : op === "upgrade"
          ? "升级中断不会自动回滚。"
          : req.direction === "in"
            ? "缩容将变更集群成员。"
            : "请确认目标与配置无误。")
    : "仅使用 --list-hosts 解析主机列表，不会执行远端任务或修改集群。";
  openModal(
    (commandsOnly ? "命令预览" : "确认操作") + " · " + esc(task.label),
    details +
      (task.package ? `<div class="notice">${esc(releaseText(task.package))}</div>` : "") +
      `<div class="notice ${live() ? "warning" : ""}">${message}</div>
    <div class="between"><h3>Ansible 命令</h3>${btn("copy", "复制", "copy", "link")}</div><pre id="commands">${esc(task.commands.join("\n\n"))}</pre>
    <small>命令在本次任务的独立目录中执行，inventory.yml 和配置文件由控制台生成。</small>` +
      (live() && !commandsOnly
        ? `<label class="field">请输入集群名 ${esc(profile.name)} 确认<input id="confirm" autocomplete="off"></label>`
        : ""),
    btn("close", commandsOnly ? "关闭" : "取消") +
      (commandsOnly ? "" : btn("run", live() ? "确认执行" : "开始校验", "play", "btn primary")),
    true,
  );
}
async function run() {
  const result = await api("run", { ...pending, confirm: $("#confirm")?.value });
  await reload();
  render();
  await showLog(result.key);
}
async function showLog(key) {
  openModal(
    "任务日志",
    `<div class="between"><span id="log-status">正在读取…</span>${btn("download", "下载当前日志", "download", "link")}</div><pre id="logtext"></pre>`,
    btn("close", "关闭"),
    true,
  );
  activeLog = key;
  await poll();
}
async function poll() {
  clearTimeout(pollTimer);
  const key = activeLog;
  let again = false;
  try {
    if (key) {
      const { job, log } = await api("log", { key });
      if (key !== activeLog || !modal.open) return;
      $("#dialogTitle").textContent = job.label + " · " + modeName(job.mode);
      $("#log-status").innerHTML =
        `${status(job.status, job.mode)}　${job.completed} / ${job.steps.length} 步骤完成`;
      const pre = $("#logtext"),
        follow = pre.scrollHeight - pre.scrollTop - pre.clientHeight < 35;
      pre.textContent = log || "正在准备任务…";
      if (follow) pre.scrollTop = pre.scrollHeight;
      again = job.status === "running";
    }
    if (active()) {
      const latest = await api("state");
      state.jobs = latest.jobs;
      if (["history", "deploy"].includes(page)) render();
      again = again || !!active();
    }
  } catch (err) {
    alertError(err);
  }
  if (again) pollTimer = setTimeout(poll, 1100);
}
modal.addEventListener("close", () => {
  activeLog = null;
  clearTimeout(pollTimer);
  if (active()) pollTimer = setTimeout(poll, 500);
});
document.addEventListener("input", (e) => {
  const el = e.target,
    d = el.dataset;
  if (el.id === "major") $("#version").value = { 2: "2.1.7", 3: "3.0.7", 4: "4.0.1" }[el.value];
  if (d.field) {
    if (["doris_filepath", "newdoris_filepath", "upgrade_broker"].includes(d.field)) {
      clearTimeout(releaseTimer);
      releaseRequest++;
      releaseTimer = setTimeout(() => showPackage(), 250);
    }
    draft[d.field] =
      el.type === "checkbox" ? el.checked : el.type === "number" ? Number(el.value) : el.value.trim();
    if (d.field === "upgrade_broker") $("#order").innerHTML = order();
  }
  if (d.host != null) draft.nodes[d.host].host = el.value.trim();
  if (d.role != null) {
    const node = draft.nodes[d.role];
    node.roles = node.roles.filter((r) => !["master", "follower"].includes(r));
    if (el.value) node.roles.unshift(el.value);
  }
  if (d.component) {
    const n = draft.nodes[d.index];
    n.roles = n.roles.filter((r) => r !== d.component);
    if (el.checked) n.roles.push(d.component);
  }
  if (el.id === "targets") scale.text = el.value;
  if (d.target)
    scale.selection = [...document.querySelectorAll("[data-target]:checked")].map((n) => n.dataset.target);
});
document.addEventListener("click", async (e) => {
  if (document.body.classList.contains("open") && !e.target.closest("#sidebar") && !modal.open) {
    document.body.classList.remove("open");
    return;
  }
  const el = e.target.closest("button[data-action]");
  if (!el || el.disabled) return;
  const { action: a, value: v } = el.dataset;
  el.disabled = true;
  try {
    switch (a) {
      case "inspect-package":
        clearTimeout(releaseTimer);
        await showPackage(true);
        break;
      case "use-package":
        await usePackage();
        break;
      case "nav":
        navigate(v);
        break;
      case "fold":
        document.body.classList.toggle(matchMedia("(max-width:1000px)").matches ? "open" : "fold");
        break;
      case "mode":
        modes();
        break;
      case "live":
      case "offline":
        mode = a;
        modal.close();
        render();
        break;
      case "help":
        help();
        break;
      case "close":
        modal.close();
        break;
      case "switch":
        switcher();
        break;
      case "pick":
        pick(v);
        break;
      case "new":
        openModal(
          "新建集群",
          `<label class="field">集群名称<input id="new-name" placeholder="例如 cluster2"></label><label class="field">Master 主机地址<input id="new-host" placeholder="IPv4 或主机名"></label><div class="notice">将沿用当前集群的安装参数，仅保留新填的 Master。请在节点管理中继续添加角色。</div>`,
          btn("close", "取消") + btn("create", "创建集群", "plus", "btn primary"),
        );
        break;
      case "create": {
        const p = {
          ...profile,
          name: $("#new-name").value.trim(),
          nodes: [{ host: $("#new-host").value.trim(), roles: ["master"] }],
        };
        await api("save", { profile: p });
        await reload(p.name);
        pick(p.name);
        navigate("nodes");
        break;
      }
      case "node":
        navigate("nodes");
        document.querySelector('[data-host="' + v + '"]').focus();
        break;
      case "add":
        draft.nodes.push({ host: "", roles: ["be"] });
        render();
        document.querySelector('[data-host="' + (draft.nodes.length - 1) + '"]').focus();
        break;
      case "remove":
        draft.nodes.splice(+v, 1);
        render();
        break;
      case "revert":
        navigate(page);
        break;
      case "save":
        await save();
        break;
      case "component":
      case "direction":
        scale[a] = v;
        scale.selection = [];
        render();
        break;
      case "preview":
      case "plan":
        await preview(v, a === "preview");
        break;
      case "run":
        await run();
        break;
      case "refresh":
        await reload();
        render();
        if (active()) await poll();
        break;
      case "log":
        await showLog(v);
        break;
      case "copy":
        await navigator.clipboard.writeText($("#commands").textContent);
        el.textContent = "已复制";
        break;
      case "download": {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(new Blob([$("#logtext").textContent], { type: "text/plain" }));
        link.download = "doris-" + activeLog + ".log";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
        break;
      }
    }
  } catch (err) {
    alertError(err);
  } finally {
    el.disabled = false;
  }
});
reload()
  .then(() => {
    navigate("deploy");
    if (active()) poll();
  })
  .catch((e) => ($("#main").textContent = "加载失败，请刷新页面。" + e.message));
