#!/usr/bin/env python3
"""Build the detailed, source-driven business-flow section in the HTML report."""

from __future__ import annotations

import html
import json
import re
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "专家团当前流程与规划对照报告.html"
PLUGIN = ROOT / ".codebuddy-plugin" / "plugin.json"
EXPERTS = ROOT / "references" / "expert-registry.md"
SKILLS = ROOT / "references" / "skill-registry.md"
ROUTES = ROOT / "governance" / "routes.json"
CAPABILITIES = ROOT / "governance" / "capabilities.json"
BEGIN = "<!-- BEGIN GENERATED BUSINESS DETAIL -->"
END = "<!-- END GENERATED BUSINESS DETAIL -->"

FAMILIES = {
    "cross_family": "跨内容家族",
    "digital_human": "数字人口播",
    "drama": "剧情短片",
    "brand_promo": "品牌广告",
    "explainer": "科普讲解",
    "creative": "创意吸睛",
    "weekly_review": "周度复盘",
}
ROLES = {
    "primary": "主执行 Skill",
    "planner": "规划/前置 Skill",
    "auxiliary": "辅助 Skill",
}
FIELD_LABELS = {
    "brand_scope": "品牌范围",
    "goal": "业务目标",
    "source_refs": "来源引用",
    "verified_context": "已核验上下文",
    "gap_list": "缺项清单",
    "strategy_plan": "策略方案",
    "family_priorities": "内容家族优先级",
    "topic_candidates": "选题候选",
    "evidence": "依据证据",
    "content_family": "内容家族",
    "capability_needs": "能力需求",
    "selected_topic_candidate_revision": "选题候选修订版",
    "approved_topic": "已批准选题",
    "creative_package": "创作包",
    "asset_plan": "素材计划",
    "capability_availability": "能力可用性",
    "primary_skill_selection": "主 Skill 选择",
    "accepted_production_plan": "已批准制作方案",
    "authorized_capabilities": "已授权能力",
    "video_package": "视频包",
    "project_files": "项目文件",
    "readable_video_package": "可读取的视频包",
    "verification_evidence": "验收证据",
    "delivery_report": "交付报告",
    "supplied_script_or_brief": "用户提供的脚本/简报",
    "verified_input_package": "已核验输入包",
    "input_gaps": "输入缺项",
    "artifact_revision": "产物修订版",
    "change_request": "变更请求",
    "impact_map": "影响范围图",
    "invalidated_approvals": "失效审批",
    "current_inputs": "当前输入",
    "revised_artifact_revisions": "修订后产物版本",
    "impacted_checks": "受影响的检查",
    "revision_delivery_report": "修订交付报告",
    "authorized_accounts": "已授权账号",
    "date_range": "日期范围",
    "data_sample": "数据样本",
    "coverage_report": "覆盖率报告",
    "review_report": "复盘报告",
    "evidence_links": "证据链接",
    "prioritized_actions": "优先行动项",
    "baseline_metrics": "基线指标",
    "verification_metrics": "验证指标",
    "requested_result": "请求结果",
    "authority": "权限范围",
    "acceptance_criteria": "验收标准",
    "bounded_task_brief": "有界任务简报",
    "capability_decision": "能力判定",
    "requested_artifact": "请求产物",
    "limitations": "限制说明",
    "acceptance_record": "验收记录",
}
ROUTE_TITLES = {
    "brand_to_plan": "品牌资料 → 策略与选题计划",
    "topic_to_video": "已确认选题 → 创作包 → 完整视频",
    "script_to_video": "已有脚本/简报 → 完整视频",
    "revise_deliverable": "既有产物修改与受影响阶段重跑",
    "weekly_review": "授权账号数据 → 周度复盘与下一轮动作",
    "bounded_ad_hoc": "标准路线外的有界需求",
}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def md_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def inline_markdown(value: str) -> str:
    value = html.escape(value, quote=False)
    value = re.sub(r"`([^`]+)`", r"<code>\1</code>", value)
    value = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", value)
    value = value.replace("&lt;br&gt;", "<br>")
    return value


def table_records(path: Path, id_pattern: re.Pattern[str]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = md_cells(line)
        if cells and id_pattern.fullmatch(cells[0].strip("`")):
            key = cells[0].strip("`")
            result[key] = cells
    return result


def family_text(items: list[str]) -> str:
    return ", ".join(FAMILIES.get(item, item) for item in items) or "未限定"


def field_chips(items: list[str]) -> str:
    if not items:
        return "<span class=\"muted\">无</span>"
    chips = []
    for item in items:
        label = FIELD_LABELS.get(item, item.replace("_", " "))
        chips.append(
            f'<span class="field-chip"><b>{html.escape(label)}</b>'
            f'<code>{html.escape(item)}</code></span>'
        )
    return " ".join(chips)


def owner_skills(catalog: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for entry in catalog:
        grouped[entry["owner_expert_id"]].append(entry)
    return grouped


def stage_skill_hint(route_id: str, stage: dict, catalog: list[dict]) -> str:
    key = stage["key"]
    owner = stage["owner"]
    by_owner = owner_skills(catalog)

    if route_id == "brand_to_plan" and key == "topics":
        matches = [
            item["skill_id"]
            for item in by_owner["douyin-topic-expert"]
            if item["role"] == "planner"
        ]
        return "按五类内容家族择一：" + ", ".join(f"<code>{html.escape(x)}</code>" for x in matches)
    if route_id in {"topic_to_video", "script_to_video"} and key == "creative":
        matches = [
            item["skill_id"]
            for item in by_owner["douyin-copywriting-expert"]
            if item["role"] == "planner"
        ]
        return "按已确认内容家族择一：" + ", ".join(f"<code>{html.escape(x)}</code>" for x in matches)
    if route_id == "weekly_review":
        mapping = {
            "data_fetch": ["douyin-weekly-work-data-fetch"],
            "analysis": ["douyin-weekly-review-analysis"],
            "recommendations": [
                "douyin-weekly-optimization-plan",
                "douyin-strategy-optimization-record-manager",
                "douyin-growth-memory-update",
            ],
        }
        ids = mapping.get(key, [])
        suffix = "（后两项按验证/沉淀条件执行）" if key == "recommendations" else ""
        return ", ".join(f"<code>{html.escape(x)}</code>" for x in ids) + suffix
    if owner == "selected_video_expert":
        return (
            "由内容家族确定视频专家；该专家在本阶段选定且记录一个主 Skill。"
            "候选和择一规则见下方逐专家 Skill 清单。"
        )
    if owner == "responsible_artifact_expert" or owner == "owners_from_impact_map":
        return "由影响分析确定产物责任专家，只重跑受影响阶段及检查；不固定绑定单一 Skill。"
    if owner == "selected_capable_expert":
        return "主理人按有界简报选择最小能力集合；无固定 Skill。"
    if route_id == "brand_to_plan" and key in {"intake", "strategy"}:
        return "读取品牌资料/策略记录；策略规划使用 <code>douyin-content-form-mix-planning</code>。"
    if key == "topic_confirmation":
        return "主理人协调用户确认；治理记录 Skill 属本地辅助能力，不代表客户端已接入。"
    if key == "input_review":
        return "创作专家先核实用户脚本/简报、事实和权利；保持用户确认内容，不静默改写。"
    if key == "delivery":
        return "同一责任专家提交交付报告、可读取文件引用和验收证据。"
    if route_id == "bounded_ad_hoc" and key == "clarify":
        return "主理人梳理目标、权限、能力和验收条件；先判定是否存在合适专家/Skill。"
    return "遵循该路线的阶段契约和上下游依赖。"


def render_expert_cards(
    plugin: dict,
    registry: dict[str, list[str]],
    skill_registry: dict[str, list[str]],
    catalog: list[dict],
) -> tuple[str, set[str]]:
    ids = {item["skill_id"] for item in catalog}
    grouped = owner_skills(catalog)
    all_support: set[str] = set()
    cards: list[str] = []
    for member in plugin["members"]:
        expert_id = member["id"]
        if expert_id not in registry:
            raise ValueError(f"Missing expert registry row: {expert_id}")
        cells = registry[expert_id]
        agent_path = ROOT / "agents" / f"{expert_id}.md"
        source = agent_path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^skills:\s*\[([^\]]*)\]", source)
        declared = [x.strip() for x in match.group(1).split(",")] if match else []
        support = [x for x in declared if x not in ids]
        all_support.update(support)
        skills = grouped.get(expert_id, [])
        rows = []
        for item in skills:
            skill_id = item["skill_id"]
            spec = skill_registry[skill_id]
            status = (
                "外部依赖；未随插件 Skill 目录打包"
                if item["external_dependency"]
                else "插件内部 Skill"
            )
            requirements = item.get("required_capabilities", [])
            conditional = item.get("conditional_capabilities", [])
            incompatible = item.get("incompatible_with", [])
            guards = []
            if requirements:
                guards.append("必需能力：" + ", ".join(requirements))
            if conditional:
                guards.append("条件能力：" + ", ".join(conditional))
            if incompatible:
                guards.append("互斥：" + ", ".join(incompatible))
            if not guards:
                guards.append("能力目录未声明额外平台能力")
            contract = (
                "<details><summary>机器契约字段</summary>"
                f"<p><b>读取：</b>{field_chips(item.get('consumes', []))}</p>"
                f"<p><b>生成：</b>{field_chips(item.get('produces', []))}</p>"
                f"<p><b>依赖：</b>{html.escape('; '.join(guards))}</p>"
                f"<p><b>运行状态：</b><code>{html.escape(item['status'])}</code>；"
                "目录状态不证明 WorkBuddy 已加载/调用。</p></details>"
            )
            rows.append(
                "<tr>"
                f"<td><code>{html.escape(skill_id)}</code><br>"
                f"<span class=\"tag\">{html.escape(ROLES.get(item['role'], item['role']))}</span> "
                f"<span class=\"tag\">{html.escape(status)}</span><br>"
                f"<span class=\"muted\">家族：{html.escape(family_text(item['content_families']))}</span>"
                f"{contract}</td>"
                f"<td>{inline_markdown(spec[2])}</td>"
                f"<td>{inline_markdown(spec[3])}</td>"
                f"<td>{inline_markdown(spec[4])}</td>"
                f"<td>{inline_markdown(spec[5])}</td>"
                "</tr>"
            )
        display = member["displayName"]["zh"]
        cards.append(
            f'<details class="expert-card" id="member-{html.escape(expert_id)}">'
            f"<summary><span>{html.escape(display)} · {html.escape(member['profession']['zh'])}</span>"
            f"<span>{len(skills)} 项能力目录 Skill</span></summary>"
            '<div class="expert-card-body">'
            f'<p><b>层级 / 家族：</b>{inline_markdown(cells[1])} / {inline_markdown(cells[2])}</p>'
            f'<p><b>职责：</b>{inline_markdown(cells[3])}</p>'
            f'<p><b>上游输入：</b>{inline_markdown(cells[4])}</p>'
            f'<p><b>标准交付：</b>{inline_markdown(cells[5])}</p>'
            f'<p><b>交给：</b>{inline_markdown(cells[6])}</p>'
            f'<p><b>该成员声明的共享/平台 Skill 依赖：</b>'
            f'{", ".join(f"<code>{html.escape(x)}</code>" for x in support) or "无额外声明"}</p>'
            '<div class="table-wrap"><table class="skill-table">'
            "<thead><tr><th>Skill / 职能 / 家族 / 状态</th><th>何时使用</th>"
            "<th>最低输入</th><th>交付输出</th><th>前置确认</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div></div></details>"
        )
    return "\n".join(cards), all_support


def render_routes(routes: dict, catalog: list[dict], names: dict[str, str]) -> str:
    rendered = []
    for route in routes["routes"]:
        route_id = route["route_id"]
        rows = []
        for index, stage in enumerate(route["stages"], start=1):
            owner = stage["owner"]
            owner_text = names.get(owner, {
                "selected_video_expert": "由内容家族选定的视频专家",
                "responsible_artifact_expert": "产物责任专家",
                "owners_from_impact_map": "影响图中的各阶段责任专家",
                "selected_capable_expert": "能力匹配的专家",
            }.get(owner, owner))
            work_mode = stage.get("work_mode", "专家执行/交接")
            approval = stage.get("approval")
            gate = work_mode + (f"；确认规则：{approval}" if approval else "")
            rows.append(
                "<tr>"
                f"<td>{index}. <code>{html.escape(stage['key'])}</code>"
                f"<br><span class=\"muted\">依赖："
                f"{', '.join(stage.get('depends_on', [])) or '路线起点'}</span></td>"
                f"<td>{html.escape(owner_text)}</td>"
                f"<td>{stage_skill_hint(route_id, stage, catalog)}</td>"
                f"<td>{field_chips(stage.get('requires', []))}</td>"
                f"<td>{field_chips(stage.get('produces', []))}</td>"
                f"<td>{html.escape(gate)}</td>"
                "</tr>"
            )
        title = ROUTE_TITLES.get(route_id, route_id)
        rendered.append(
            f'<details class="route-card" id="route-{html.escape(route_id)}">'
            f"<summary><code>{html.escape(route_id)}</code> · {html.escape(title)}</summary>"
            f"<p>{html.escape(route['description'])}</p>"
            '<div class="table-wrap"><table class="route-table">'
            "<thead><tr><th>顺序 / 阶段 / 前置依赖</th><th>负责成员</th>"
            "<th>Skill 如何介入</th><th>接收输入字段</th><th>阶段交付字段</th>"
            f"<th>工作模式 / 确认</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
            f"<p><b>终态产物：</b><code>{html.escape(route['terminal_artifact'])}</code>"
            f"　<b>路线规则：</b>{', '.join(f'<code>{html.escape(x)}</code>' for x in route.get('rules', [])) or '遵循共享规则'}</p>"
            "</details>"
        )
    return "\n".join(rendered)


def build_section() -> str:
    plugin = read_json(PLUGIN)
    routes = read_json(ROUTES)
    capability_doc = read_json(CAPABILITIES)
    catalog = capability_doc["entries"]
    skill_registry = table_records(SKILLS, re.compile(r"douyin-[a-z0-9-]+|dynamic-video-craft"))
    expert_registry = table_records(EXPERTS, re.compile(r"douyin-[a-z0-9-]+"))
    if len(plugin["agents"]) != 10 or len(plugin["members"]) != 10:
        raise ValueError("Expected ten registered agents/members")
    if len(catalog) != 46 or len({x["skill_id"] for x in catalog}) != 46:
        raise ValueError("Capability catalog count/IDs changed; review report expectations")
    internal_ids = {x["skill_id"] for x in catalog if not x["external_dependency"]}
    manifest_ids = {item.rsplit("/", 1)[-1] for item in plugin["skills"]}
    local_ids = {
        folder.name
        for folder in (ROOT / "skills").iterdir()
        if folder.is_dir() and (folder / "SKILL.md").is_file()
    }
    if internal_ids != manifest_ids or internal_ids != local_ids:
        raise ValueError("Plugin manifest, internal capability rows, and local Skill folders differ")
    if set(skill_registry) != {x["skill_id"] for x in catalog}:
        raise ValueError("Capability catalog and Skill registry do not match exactly")
    names = {member["id"]: member["displayName"]["zh"] for member in plugin["members"]}
    cards, shared = render_expert_cards(plugin, expert_registry, skill_registry, catalog)
    if shared != {"品牌运营助手", "multi-search-engine", "microdrama-ad-prompts"}:
        raise ValueError(f"Review changed shared dependencies: {sorted(shared)}")
    routes_html = render_routes(routes, catalog, names)
    family_counts = defaultdict(int)
    for item in catalog:
        family_counts[item["owner_expert_id"]] += 1
    counts = "；".join(f"{names[owner]} {count} 项" for owner, count in family_counts.items())
    return f"""
      <section id="deep-dive">
        <h2>专家团业务流转详报：总览、成员、阶段、全部 Skill</h2>
        <div class="callout warn">
          <strong>先读状态：</strong>下面把专家资产与规则目录完整展开，说明“应该怎样流转”，不是 WorkBuddy 的真实运行日志。
          当前依据隔离副本中的成员/能力/路由真源；路线目录状态为
          <code>{html.escape(routes['catalog_status'])}</code>，能力目录状态为
          <code>{html.escape(capability_doc['catalog_status'])}</code>。真实 Expert 调用、Skill 加载回执和 Ontology 联合运行仍未验收。
        </div>
        <div class="detail-summary">
          <div><b>10</b><span>在册 Agent 成员</span></div>
          <div><b>45</b><span>插件内部 Skill 目录 / manifest 引用</span></div>
          <div><b>46</b><span>能力目录记录：45 内部 + 1 外部</span></div>
          <div><b>6</b><span>业务路由；每条路线再拆至阶段</span></div>
        </div>
        <div class="callout warn"><strong>数量差异：</strong>初始 A0 基线记为 43 个内部 Skill；当前插件清单和目录是 45 个，新增/变更来源尚未完成历史溯源。本详报按当前清单完整列出 46 条能力记录，不把初始基线数字冒充当前数字。</div>
        <p class="muted">当前能力数量按源文件实算：45 个本地 Skill 目录均有 <code>SKILL.md</code>；
          <code>capabilities.json</code> 有 46 条，其中外部 <code>dynamic-video-craft</code> 不属于插件内部目录。
          另有 3 个专家运行依赖不在这 46 条业务能力目录中：{", ".join(f"<code>{html.escape(x)}</code>" for x in sorted(shared))}。
          它们属于共享/平台依赖，不混入本报告的 46 条能力计数。
        </p>

        <h3>典型完整链条：任务如何穿过专家、Skill 和确认节点</h3>
        <p>“品牌资料到成片再复盘”通常由 <code>brand_to_plan</code> 接 <code>topic_to_video</code>，不是单一路由 ID。
          下列顺序是系统规则；如果用户从已有脚本、单独选题或周度复盘起跑，则改走后面的对应路线。</p>
        <ol class="handoff-chain">
          <li><b>用户 → 主理人「拾光」</b>：提出目标、品牌范围、授权和交付要求；主理人判断起跑路线、建立任务上下文、检查 MCP/入口 Skill 与关键资料，不代替专业专家做判断。</li>
          <li><b>主理人 → 策略专家「顾远策」</b>：传品牌资料、目标、数据和有效策略记录；调用 <code>douyin-content-form-mix-planning</code> 规划五类内容组合，交回配比、依据、优先级和待确认项。</li>
          <li><b>策略专家 → 选题专家「甄一鸣」</b>：传策略优先级、已核验事实与任务目录；根据家族择一调用五个 <code>douyin-topic-*</code> Skill，交回候选题、证据、内容家族和制作能力需求。此时不锁主视频 Skill。</li>
          <li><b>主理人 ↔ 用户（选题闸）</b>：主理人展示主/备选题和家族；用户确认具体选题修订版后，才把 <code>approved_topic</code> 交给创作专家。未确认或选题版本改变，不进入创作。</li>
          <li><b>主理人 → 创作专家「文见深」</b>：只交已确认选题、目标人群、事实、家族、限制和策略记录；按家族择一调用五个创作 Skill，交脚本/广告简报/讲解结构/创意概念包，并明确素材缺口与制作能力。</li>
          <li><b>主理人 → 对应视频专家</b>：依内容家族分别交给「映序」数字人、「叙镜」剧情、「岚序」品牌广告、「解幕」科普讲解或「灵场」创意视频专家；视频专家核验上游创作包并路由自己的 Skill。<strong>每次完整制作只选一个主 Skill</strong>；片段规划等辅助 Skill 不取代主 Skill。</li>
          <li><b>视频专家 → 用户（方案闸）→ 同一视频专家</b>：视频专家在 <code>production_plan</code> 选定主 Skill，提交 <code>DESIGN.md</code>、<code>STORYBOARD.md</code>、<code>demo.html</code>；用户确认这三份文件的精确版本后，同一专家/主 Skill 才能制作。</li>
          <li><b>视频专家 → 主理人 → 用户</b>：视频专家提交视频包、项目文件、验收证据和交付说明；主理人汇总。视频交付不等于发布授权，发布需另行明确授权。</li>
          <li><b>发布数据 → 复盘专家「复衡」→ 下一轮专家</b>：取得授权账号和周期数据后，依次取数、分析、制定动作、更新已验证策略记录/增长记忆；主理人把有效结论回传策略、选题、创作和视频专家。</li>
        </ol>
        <div class="callout">
          <strong>视频专家分支：</strong>
          数字人口播 → <a href="#member-douyin-digital-human-video-expert">映序</a>；
          剧情短片 → <a href="#member-douyin-drama-video-expert">叙镜</a>；
          品牌广告 → <a href="#member-douyin-brand-promo-video-expert">岚序</a>；
          科普讲解 → <a href="#member-douyin-explainer-video-expert">解幕</a>；
          创意吸睛 → <a href="#member-douyin-creative-video-expert">灵场</a>。
          具体 Skill 选择看下方各成员清单和机器路由字段。
        </div>

        <h3 id="detail-routes">一、六条路线：每一步由谁接、拿什么、交什么、Skill 在哪里介入</h3>
        <p>每张路线表按机器路由的阶段顺序列出 owner、输入字段、输出字段和 Skill 选择规则。
          字段 chip 同时显示中文含义与原始字段名。视频主 Skill 不能在选题阶段提前锁定，必须由视频专家在 <code>production_plan</code> 依据完整输入和可用能力择一。</p>
        {routes_html}

        <h3 id="detail-members">二、10 位成员：职责边界、交接对象与名下每项 Skill</h3>
        <p>以下成员顺序来自插件成员声明；每位成员的职责、最低输入、输出和下游来自专家注册表。
          各成员卡片默认展开。每个 Skill 行均展示适用场景、最低输入、输出、确认要求；
          展开“机器契约字段”还可查看消费/产出字段、能力依赖和目录运行状态。</p>
        <div class="callout">
          <strong>非现行成员：</strong><code>douyin-video-expert</code> 是废弃兼容文件，不在当前 10 位 Agent 成员中、没有现行 Skill；旧单视频职责已拆给数字人视频专家和剧情短片视频专家。另，主理人名下的两个治理 Skill 在插件清单/能力目录已登记，但主理人 Agent frontmatter 未直接声明它们；其 WorkBuddy 运行时激活方式仍待验。
        </div>
        <p class="small muted">能力目录按 owner 的数量：{html.escape(counts)}。</p>
        {cards}

        <h3 id="detail-gates">三、贯穿全流程的交接与确认闸</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>闸口</th><th>谁负责</th><th>必须满足 / 记录</th><th>未满足时怎么办</th></tr></thead>
          <tbody>
            <tr><td>启动依赖检查</td><td>主理人</td><td><code>ai-omni-ops</code> MCP、品牌运营助手 Skill、首次查询/生成验收；确认用户/品牌/权限/目标/任务目录。</td><td>核心依赖缺失或权限不明时停止正式业务步骤；不得声称已拉数、写库或调用专家。</td></tr>
            <tr><td>交接字段检查</td><td>当前上游专家；主理人中转</td><td>跨专家必须带完整产物引用、版本、目标、内容家族、事实来源、资产状态、能力需求、限制和任务目录。</td><td>缺 hard 输入则阻断并回传；optional 缺项允许继续须记录假设与影响。</td></tr>
            <tr><td>选题确认</td><td>主理人协调用户</td><td>用户确认选题候选修订版和内容家族；记录被选择的确切修订版。</td><td>未确认不得进入创作；候选变更后旧批准不能沿用。</td></tr>
            <tr><td>视频方案确认</td><td>被选中的视频专家产出，主理人协调用户</td><td><code>DESIGN.md</code>、<code>STORYBOARD.md</code>、<code>demo.html</code> 三件套及所选主 Skill、版本、理由、依赖、缺口；用户批准须绑定三件套当前版本。</td><td>未确认不得进入完整视频生产；任一核心文件实质变化，失效并重审受影响阶段。</td></tr>
            <tr><td>质量与权限闸</td><td>阶段 owner + 主理人验收</td><td>hard / conditional / quality / optional 分开判断；适用质量分默认阈值 0.80；具备独立授权范围。</td><td>hard 缺失不能用高分抵消；没有适用质量项时使用 hard_only 或人工复核；交付不等于公开发布授权。</td></tr>
            <tr><td>返工 / 版本变更</td><td>受影响产物的责任专家</td><td>创建变更请求，分析依赖，保留历史修订、证据和任务 ID，只重跑受影响阶段与检查。</td><td>使受影响审批和下游失效；不能覆盖历史产物、不能把未加载/未发布版本写成已生效。</td></tr>
            <tr><td>周度回流</td><td>数据复盘专家 → 主理人 → 各执行专家</td><td>样本覆盖、观察/因果区分、行动 owner、基线指标、验证周期；有效经验进入策略优化记录/品牌记忆。</td><td>样本不足须标注代表性；未验证结论不得当成长期策略；下周复盘先检查上周动作执行情况。</td></tr>
          </tbody>
        </table></div>

        <h3 id="detail-links">四、总览怎么读</h3>
        <ol>
          <li>先看上方七步标准业务流程，理解一条从品牌输入到复盘回流的主链。</li>
          <li>再看“六条路线逐阶段交接”，确认起点不同会跳过或改变哪些阶段。</li>
          <li>在成员卡片中按 owner 找专家，再按内容家族/Skill role 找可用能力；不把主 Skill 与辅助 Skill 混为一谈。</li>
          <li>最后对照贯穿全程的确认闸和当前实际架构；本报告定义的是期望流程，不证明 WorkBuddy 已按此运行。</li>
        </ol>
        <p class="small muted">成员职责来源：<code>references/expert-registry.md</code>；
          Skill 场景/输入/输出/确认来源：<code>references/skill-registry.md</code>；
          机器阶段与能力契约来源：<code>governance/routes.json</code>、
          <code>governance/capabilities.json</code>；在册成员与插件内部目录来源：
          <code>.codebuddy-plugin/plugin.json</code> 和 <code>agents/*.md</code>。
        </p>
      </section>
"""


def main() -> None:
    report = REPORT.read_text(encoding="utf-8")
    section = build_section()
    generated = f"{BEGIN}\n{section}\n{END}"
    if BEGIN in report and END in report:
        start = report.index(BEGIN)
        finish = report.index(END, start) + len(END)
        report = report[:start] + generated + report[finish:]
    else:
        marker = '      <section id="architecture">'
        if marker not in report:
            raise ValueError("Could not locate architecture section in HTML report")
        report = report.replace(marker, f"      {generated}\n{marker}", 1)
    nav_item = '<a href="#deep-dive">专家与 Skill 逐项流转</a>'
    if nav_item not in report:
        nav_marker = '      <a href="#architecture">系统结构</a>'
        if nav_marker not in report:
            raise ValueError("Could not locate report navigation")
        report = report.replace(nav_marker, nav_marker + "\n" + nav_item, 1)
    report = report.replace(
        "<h2>业务流程与六条路线</h2>",
        "<h2>业务流程：七步主链与六条路线</h2>",
    )
    report = report.replace(
        "六路线、44 条能力目录和静态校验完成",
        "六路线、46 条能力目录（45 内部 + 1 外部）和静态校验完成",
    )
    report = report.replace(
        "43 个内部 Skill 与 1 个外部能力",
        "45 个内部 Skill 与 1 个外部能力（共 46 条）",
    )
    report = report.replace(
        "44 条能力目录",
        "46 条能力目录（45 内部 + 1 外部）",
    )
    report = report.replace(
        "附 43 个内部 Skill。",
        "附 45 个插件内部 Skill。",
    )
    report = report.replace(
        "共 44 条目录记录",
        "共 46 条能力目录记录",
    )
    REPORT.write_text(report, encoding="utf-8")
    print(f"Updated {REPORT.name} with 10 experts and {len(read_json(CAPABILITIES)['entries'])} capability rows.")


if __name__ == "__main__":
    main()
