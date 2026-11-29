const csrf = document.querySelector('meta[name="csrf-token"]').content;
const state = { tasks: [], releases: [], selectedTaskId: null, toastTimer: null };
const labels = {
  ready: "待开始", running: "进行中", waiting_approval: "待确认",
  blocked: "受阻", paused: "已暂停", cancelled: "已取消",
  completed: "已完成", failed: "失败", pending: "等待前置",
  submitted: "已提交", accepted: "已通过", changes_requested: "待修改",
  superseded: "已替代"
};

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body) {
    headers["Content-Type"] = "application/json";
    headers["X-CSRF-Token"] = csrf;
  }
  const response = await fetch(path, { ...options, headers, credentials: "same-origin" });
  const payload = await response.json();
  if (!response.ok || !payload.ok) {
    const error = payload.error || { code: "REQUEST_FAILED", message: response.statusText };
    throw new Error(`${error.code}: ${error.message || "請求失败"}`);
  }
  return payload.result;
}

function id(prefix) {
  return `${prefix}-${crypto.randomUUID()}`;
}

function showToast(message, error = false) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.toggle("error", error);
  toast.classList.add("visible");
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => toast.classList.remove("visible"), 3600);
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function stateBadge(status) {
  const badge = el("span", `state state-${status}`, labels[status] || status);
  return badge;
}

async function loadCatalog() {
  const catalog = await api("/api/catalog");
  document.getElementById("policy-status").textContent =
    catalog.policy_status === "draft_local" ? "本地草案" : catalog.policy_status;
  const select = document.getElementById("route-select");
  select.replaceChildren();
  for (const route of catalog.routes) {
    const option = el("option", "", `${route.route_id} · ${route.description}`);
    option.value = route.route_id;
    select.append(option);
  }
}

async function loadTasks(keepSelection = true) {
  state.tasks = await api("/api/tasks?limit=500");
  const body = document.getElementById("task-rows");
  body.replaceChildren();
  if (!state.tasks.length) {
    const row = el("tr");
    const cell = el("td", "empty", "还没有任务记录。可以从右侧创建第一条本地任务。");
    cell.colSpan = 5;
    row.append(cell);
    body.append(row);
  }
  for (const task of state.tasks) {
    const row = el("tr");
    const nameCell = el("td", "task-name");
    nameCell.append(el("strong", "", task.brand_id));
    nameCell.append(el("span", "", task.goal));
    const route = el("td", "route-code", task.route_id);
    const status = el("td");
    status.append(stateBadge(task.status));
    const revision = el("td", "route-code", `r${task.revision}`);
    const action = el("td");
    const open = el("button", "open-task", "查看");
    open.type = "button";
    open.addEventListener("click", () => openTask(task.task_id));
    action.append(open);
    row.append(nameCell, route, status, revision, action);
    body.append(row);
  }
  document.getElementById("stat-tasks").textContent = String(state.tasks.length);
  document.getElementById("stat-open").textContent = String(
    state.tasks.filter((task) => !["completed", "cancelled"].includes(task.status)).length
  );
  syncUsageSelects();
  if (keepSelection && state.selectedTaskId) {
    const stillExists = state.tasks.some((task) => task.task_id === state.selectedTaskId);
    if (stillExists) await openTask(state.selectedTaskId);
  }
}

async function loadExecutionOverview() {
  const overview = await api("/api/execution-overview");
  const body = document.getElementById("execution-rows");
  body.replaceChildren();
  if (!overview.length) {
    const row = el("tr");
    const cell = el("td", "empty", "暂无可计入统计的专家或 Skill 回执；误报为成员的 MCP 工具已排除，原记录仍保留在任务详情。");
    cell.colSpan = 7;
    row.append(cell);
    body.append(row);
  }
  for (const item of overview) {
    const row = el("tr");
    const name = el("td");
    name.append(el("strong", "", item.subject_id));
    name.append(el("span", "", item.subject_kind === "expert" ? "专家" : "Skill"));
    row.append(name);
    for (const value of [
      item.attempts, item.succeeded, item.failed, item.recovered,
      item.unreported,
      item.average_reported_seconds === null
        ? "—" : `${item.average_reported_seconds} 秒`
    ]) {
      row.append(el("td", "", String(value)));
    }
    body.append(row);
  }
}

async function openTask(taskId) {
  state.selectedTaskId = taskId;
  const task = await api(`/api/tasks/${encodeURIComponent(taskId)}`);
  const panel = document.getElementById("task-detail");
  panel.replaceChildren();

  const heading = el("div", "detail-head");
  const title = el("div", "detail-title");
  title.append(el("h2", "", `${task.brand_id} · ${task.goal}`));
  title.append(el("p", "", `${task.task_id}  /  ${task.route_id}  /  修订 r${task.revision}  /  ${task.scope_end}`));
  const actions = el("div", "detail-actions");
  if (!["completed", "cancelled"].includes(task.status)) {
    const button = el("button", "button button-quiet", task.status === "paused" ? "恢复任务" : "暂停任务");
    button.type = "button";
    button.addEventListener("click", () => changeTaskState(task));
    actions.append(button);
  }
  heading.append(title, actions);

  const columns = el("div", "detail-columns");
  const stages = el("section", "detail-section");
  stages.append(el("h3", "", "阶段进度"));
  for (const stage of task.stages) {
    const line = el("div", "stage-row");
    line.append(el("span", "", stage.stage_key));
    line.append(el("span", "", labels[stage.status] || stage.status));
    stages.append(line);
  }

  const artifacts = el("section", "detail-section");
  artifacts.append(el("h3", "", `产物与确认 · ${task.artifacts.length} 项`));
  if (!task.artifacts.length) artifacts.append(el("div", "artifact-row", "尚未登记产物"));
  for (const artifact of task.artifacts) {
    const line = el("div", "artifact-row");
    line.append(el("strong", "", `${artifact.kind} · ${artifact.artifact_revision_id}`));
    line.append(el("span", "", `${artifact.sha256.slice(0, 16)}… · ${artifact.byte_length} bytes`));
    artifacts.append(line);
  }
  for (const approval of task.approvals) {
    const line = el("div", "artifact-row");
    line.append(el("strong", "", `确认：${approval.decision} · ${approval.scope}`));
    line.append(el("span", "", approval.artifact_revision_ids.join(", ")));
    artifacts.append(line);
  }
  for (const usage of task.version_usages) {
    const line = el("div", "artifact-row");
    line.append(el("strong", "", `版本 ${usage.package_version || usage.release_id}`));
    line.append(el("span", "", `安装 ${usage.installed_status} · 加载 ${usage.loaded_status}`));
    artifacts.append(line);
  }

  const events = el("section", "detail-section");
  events.append(el("h3", "", `事件记录 · ${task.events.length} 条`));
  const recent = task.events.slice(-6).reverse();
  if (!recent.length) events.append(el("div", "event-row", "暂无事件"));
  for (const event of recent) {
    const line = el("div", "event-row");
    line.append(el("strong", "", event.kind));
    line.append(el("span", "", `${event.from_revision} → ${event.to_revision} · ${event.created_at}`));
    events.append(line);
  }
  columns.append(stages, artifacts, events);
  panel.append(heading, columns);

  const traces = el("section", "trace-section");
  traces.append(el("h3", "", `专家 / Skill 执行时间线 · ${task.execution_traces.length} 次调用`));
  traces.append(el("p", "trace-note", "来源：MCP 工具上报或本地手工记录；没有 WorkBuddy 运行时证据时，专家身份和 Skill 实际加载均未独立验证。"));
  const list = el("div", "trace-list");
  if (!task.execution_traces.length) {
    list.append(el("div", "empty", "暂无执行调用回执；历史对话不会自动转为调用记录。"));
  }
  for (const trace of task.execution_traces) {
    const card = el("div", `trace-card ${trace.status}`);
    const heading = el("div", "trace-title");
    heading.append(el("strong", "", `${trace.subject_kind === "expert" ? "专家" : "Skill"} · ${trace.subject_id}`));
    const statusText = trace.status === "running_unverified" ? "开始后未回报"
      : trace.status === "succeeded" ? "上报成功" : "上报失败";
    heading.append(el("span", `state state-${trace.status}`, statusText));
    card.append(heading);
    if (trace.excluded_from_metrics) {
      card.append(el("span", "trace-error", "历史工具误报为专家/Skill：保留原记录，但不计入成员统计；上报间隔不是实际执行耗时。"));
    }
    const stage = task.stages.find((item) => item.stage_run_id === trace.stage_run_id);
    card.append(el("span", "trace-meta",
      `${stage ? stage.stage_key : "未绑定阶段"} · 第 ${trace.attempt_no} 次 · ${trace.started_at}` +
      `${trace.elapsed_seconds === null ? "" : ` · 上报间隔 ${trace.elapsed_seconds} 秒`}` +
      ` · ${trace.source_level === "workbuddy_tool_reported" ? "MCP 工具上报" : "本地记录"}`));
    if (trace.parent_invocation_id) {
      card.append(el("span", "trace-meta", `上级调用：${trace.parent_invocation_id}`));
    }
    if (trace.error_message) {
      card.append(el("span", "trace-error", `${trace.error_code || "失败"}：${trace.error_message}`));
    }
    if (trace.recovery_for_invocation_id) {
      card.append(el("span", "trace-recovery",
        `处理失败调用 ${trace.recovery_for_invocation_id}：${trace.recovery_method}`));
    }
    for (const recovery of trace.recovered_by) {
      const result = recovery.status === "succeeded" ? "恢复尝试上报成功"
        : recovery.status === "failed" ? "恢复尝试失败" : "恢复尝试未回报";
      card.append(el("span", "trace-recovery",
        `${recovery.subject_id} · ${recovery.method} · ${result}（不代表整个任务完成）`));
    }
    if (trace.evidence_refs.length) {
      card.append(el("span", "trace-meta", `证据引用：${trace.evidence_refs.join("、")}`));
    }
    list.append(card);
  }
  traces.append(list);
  panel.append(traces);

  const tools = el("section", "trace-section");
  tools.append(el("h3", "", `程序记录的 MCP 工具调用 · ${(task.tool_calls || []).length} 次受控操作`));
  tools.append(el("p", "trace-note", "由受控保存程序在调用前后记录，不计入专家或 Skill 成功率。发送中或结果未知不代表失败，也不能自动重试。"));
  const toolStates = {
    checking: "核查中 / 中断则待核实", sending: "已进入发送 / 结果待核实",
    verified: "保存且读回一致", existing: "已有记录，未重复创建",
    failed: "发送前失败", unknown: "结果未知，禁止重放"
  };
  if (!(task.tool_calls || []).length) {
    tools.append(el("div", "empty", "暂无受控工具调用；历史上报不会转换成程序观测记录。"));
  }
  for (const call of task.tool_calls || []) {
    const card = el("div", "trace-card");
    card.append(el("strong", "", `${call.tool_name} · ${toolStates[call.status] || call.status}`));
    card.append(el("span", "trace-meta", `${call.call_id} · ${call.started_at} → ${call.ended_at || "尚无结束回执"}`));
    if (call.topic_id) card.append(el("span", "trace-meta", `中台选题 ID：${call.topic_id}`));
    if (call.error_code) card.append(el("span", "trace-error", call.error_code));
    if (call.recovery_for) card.append(el("span", "trace-recovery", `恢复来源：${call.recovery_for}`));
    for (const event of call.events) {
      card.append(el("span", "trace-meta", `${event.created_at} · ${event.kind} · ${event.details.tool || ""}`));
      if (event.kind === "recheck_verified") {
        card.append(el("span", "trace-recovery", "只读复核通过：按中台字段规则核对；原始未知结果和调用结束时间已保留，没有再次创建。"));
      }
      if (event.details.error_code) {
        card.append(el("span", "trace-error", `当时结果：${event.details.error_code}`));
      }
      for (const normalized of event.details.normalizations || []) {
        card.append(el("span", "trace-meta",
          `字段规则 ${normalized.field}：${normalized.submitted} → ${normalized.stored ?? "不适用/不保存"}`));
      }
    }
    tools.append(card);
  }
  panel.append(tools);
}

async function changeTaskState(task) {
  const resume = task.status === "paused";
  const reason = window.prompt(resume ? "填写恢复原因" : "填写暂停原因");
  if (!reason || !reason.trim()) return;
  const request = {
    schema_version: "1.0.0",
    command_id: id(resume ? "resume" : "pause"),
    idempotency_key: id(resume ? "resume" : "pause"),
    task_id: task.task_id,
    expected_revision: task.revision,
    action: resume ? "resume" : "pause",
    payload: { reason: reason.trim() }
  };
  await api(`/api/tasks/${encodeURIComponent(task.task_id)}/commands`, {
    method: "POST", body: JSON.stringify(request)
  });
  showToast(resume ? "任务已恢复" : "任务已暂停");
  await loadTasks();
}

function syncUsageSelects() {
  const taskSelect = document.getElementById("usage-task");
  const releaseSelect = document.getElementById("usage-release");
  const selectedTask = taskSelect.value;
  const selectedRelease = releaseSelect.value;
  taskSelect.replaceChildren();
  for (const task of state.tasks) {
    const option = el("option", "", `${task.brand_id} · ${task.goal}`);
    option.value = task.task_id;
    taskSelect.append(option);
  }
  releaseSelect.replaceChildren();
  for (const release of state.releases) {
    const option = el("option", "", `${release.version} · ${release.status}`);
    option.value = release.release_id;
    releaseSelect.append(option);
  }
  if (state.tasks.some((task) => task.task_id === selectedTask)) taskSelect.value = selectedTask;
  if (state.releases.some((release) => release.release_id === selectedRelease)) {
    releaseSelect.value = selectedRelease;
  }
}

async function loadReleases() {
  state.releases = await api("/api/releases");
  const list = document.getElementById("release-list");
  list.replaceChildren();
  document.getElementById("stat-releases").textContent = String(state.releases.length);
  if (!state.releases.length) list.append(el("div", "empty", "尚无候选快照。"));
  for (const release of state.releases) {
    const card = el("article", "release-card");
    const head = el("div", "release-head");
    head.append(el("strong", "", `版本 ${release.version}`));
    head.append(stateBadge(release.status));
    card.append(head);
    card.append(el("div", "release-hash", release.manifest_hash));
    card.append(el("div", "release-meta", `${release.asset_count} 个文件 · ${release.release_id}`));
    const actions = el("div", "release-actions");
    const verify = el("button", "button button-quiet", "校验快照");
    verify.type = "button";
    verify.addEventListener("click", async () => {
      const result = await api(`/api/releases/${encodeURIComponent(release.release_id)}/verify`);
      showToast(result.valid ? `快照校验通过：${result.asset_count} 个文件` : `快照校验失败：${result.errors.join("、")}`, !result.valid);
    });
    actions.append(verify);
    card.append(actions);
    list.append(card);
  }
  syncUsageSelects();
}

async function loadSourceDiff() {
  const diff = await api("/api/source-diff");
  const container = document.getElementById("source-summary");
  container.replaceChildren();
  const metrics = el("div", "source-metrics");
  metrics.append(el("div", "", `源修订 ${diff.source_revision.slice(0, 16)}…`));
  metrics.append(el("div", "", `${diff.asset_count} 个白名单文件`));
  metrics.append(el("div", "", diff.baseline_release_id
    ? `对比候选 ${diff.baseline_version} · ${diff.baseline_release_id}`
    : "尚无候选快照基线"));
  container.append(metrics);

  const changes = el("div", "change-counts");
  for (const [key, label] of [["added", "新增"], ["modified", "修改"], ["removed", "移除"]]) {
    const chip = el("span", `change-chip change-${key}`, `${label} ${diff.changes[key].length}`);
    changes.append(chip);
  }
  changes.append(el("span", "change-total", `共 ${diff.changes.count} 项变化`));
  container.append(changes);

  const impact = el("div", "impact-box");
  impact.append(el("strong", "", "影响提示"));
  const impactParts = [];
  if (diff.impact.experts.length) impactParts.push(`专家：${diff.impact.experts.join("、")}`);
  if (diff.impact.routes.length) impactParts.push(`路线：${diff.impact.routes.join("、")}`);
  impactParts.push(`活跃任务：${diff.impact.active_tasks.length} 条`);
  if (diff.impact.requires_manual_review) impactParts.push("存在需人工判断影响的文件");
  impact.append(el("span", "", impactParts.join("  ·  ") || "没有识别到受影响专家或路线"));
  container.append(impact);

  const paths = el("div", "diff-paths");
  for (const [key, label] of [["added", "新增文件"], ["modified", "修改文件"], ["removed", "移除文件"]]) {
    if (!diff.changes[key].length) continue;
    const group = el("div", "diff-path-group");
    group.append(el("strong", "", label));
    for (const path of diff.changes[key]) group.append(el("code", "", path));
    paths.append(group);
  }
  if (diff.impact.active_tasks.length) {
    const group = el("div", "diff-path-group");
    group.append(el("strong", "", "受影响的活跃任务"));
    for (const task of diff.impact.active_tasks) {
      group.append(el("code", "", `${task.task_id} · ${task.route_id} · ${labels[task.status] || task.status}`));
    }
    paths.append(group);
  }
  if (paths.childNodes.length) container.append(paths);
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.toggle("active", item === tab));
    document.querySelectorAll(".view").forEach((view) => view.classList.toggle("active", view.id === tab.dataset.tab));
  });
});

document.getElementById("create-task-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const formElement = event.currentTarget;
  const form = new FormData(formElement);
  const request = {
    schema_version: "1.0.0",
    command_id: id("task-create"),
    idempotency_key: id("task-create"),
    brand_id: form.get("brand_id").trim(),
    goal: form.get("goal").trim(),
    scope_end: form.get("scope_end").trim(),
    route_hint: form.get("route_hint"),
    source_refs: form.get("source_refs").split(/\r?\n/).map((item) => item.trim()).filter(Boolean)
  };
  try {
    const result = await api("/api/tasks", { method: "POST", body: JSON.stringify(request) });
    formElement.reset();
    showToast(`任务已创建：${result.task_id}`);
    await loadTasks(false);
    await openTask(result.task_id);
  } catch (error) {
    showToast(error.message, true);
  }
});

document.getElementById("release-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const level = form.get("level");
  const request = {
    command_id: id("release"),
    idempotency_key: id("release"),
    version: form.get("version").trim(),
    contract_version: form.get("contract_version").trim(),
    policy_version: form.get("policy_version").trim(),
    validation_refs: form.get("validation_refs").split(/\r?\n/).map((item) => item.trim()).filter(Boolean),
    compatibility: {
      previous_release_id: state.releases[0]?.release_id || null,
      level,
      migration_required: level === "MAJOR",
      reason: form.get("reason").trim()
    }
  };
  try {
    const result = await api("/api/releases", { method: "POST", body: JSON.stringify(request) });
    const verification = await api(`/api/releases/${encodeURIComponent(result.release_id)}/verify`);
    showToast(verification.valid ? `候选快照已生成并校验：${result.version}` : `候选快照校验失败：${verification.errors.join("、")}`, !verification.valid);
    await loadReleases();
  } catch (error) {
    showToast(error.message, true);
  }
});

document.getElementById("usage-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const phase = form.get("phase");
  const release = state.releases.find((item) => item.release_id === form.get("release_id"));
  const request = {
    schema_version: "1.0.0",
    command_id: id("usage"),
    idempotency_key: id("usage"),
    task_id: form.get("task_id"),
    release_id: form.get("release_id"),
    client_id: "local-workbench",
    phase,
    desired_manifest_hash: release.manifest_hash,
    installed: { state: "unverified", evidence_refs: [] },
    loaded: { state: "unverified", evidence_refs: [] },
    drift: false
  };
  try {
    const result = await api("/api/version-usage", { method: "POST", body: JSON.stringify(request) });
    const receipt = document.getElementById("usage-receipt");
    receipt.textContent = `${phase === "start" ? "开始" : "结束"}登记已保存：${result.usage_id}。安装/加载状态保持未验证。`;
    showToast("版本使用记录已保存");
    await loadTasks();
  } catch (error) {
    showToast(error.message, true);
  }
});

document.getElementById("backup-button").addEventListener("click", async () => {
  try {
    const result = await api("/api/backup", { method: "POST", body: JSON.stringify({}) });
    showToast(`备份已生成：${result.backup_path}`);
  } catch (error) {
    showToast(error.message, true);
  }
});

document.getElementById("refresh-tasks").addEventListener("click", () =>
  Promise.all([loadTasks(), loadExecutionOverview()]));
document.getElementById("refresh-execution").addEventListener("click", () => loadExecutionOverview());
document.getElementById("refresh-releases").addEventListener("click", () => loadReleases());
document.getElementById("refresh-diff").addEventListener("click", () => loadSourceDiff());

setInterval(() => {
  if (!document.hidden) {
    Promise.all([loadTasks(), loadExecutionOverview()])
      .catch((error) => showToast(error.message, true));
  }
}, 10000);

Promise.all([loadCatalog(), loadTasks(false), loadExecutionOverview(), loadReleases(), loadSourceDiff()])
  .catch((error) => showToast(error.message, true));
