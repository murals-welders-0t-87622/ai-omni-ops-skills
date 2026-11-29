# 中台 MCP 路径映射（小红书专用）

> 依赖：`ai-omni-ops` MCP（连接器名形如 `ai-omni-ops-<品牌名>`）+ `品牌运营助手` Skill
> `品牌运营助手` Skill 是**指挥 agent 如何调用 MCP 的说明书**，两者缺一不可。
> 本文件把业务话术（"网站上的哪个板块"）映射到 MCP 工具，避免成员靠猜。

---

## 一、调用总纪律（来自 品牌运营助手 Skill）

```
1. route_website_function_by_intent      ← 意图不清晰时先路由
2. get_website_function_execution_plan   ← 真正执行前必须拿执行计划
3. 补齐缺失信息
4. 按计划里的工具顺序执行
5. 返回结论、关键结果、下一步建议
```

**心法**：先路由再执行；先摘要再深挖；先读状态再写入或发布。

**优先用统一管理工具**，不要把一条完整业务链拆成一堆零散动作：

- `manage_brand_library` — 品牌资料库、知识库、采集板块
- `manage_growth_reports` — 增长报告、半年规划、营销日历、选题库、素材库
- `manage_xiaohongshu_video` — 小红书视频笔记
- `manage_wechat_workflow` / `manage_douyin_video_production` — 本团队一般不用

---

## 二、网站板块 → MCP 工具映射表

### 【品牌增长策略】→【品牌背景资料】

| 要什么 | 用什么工具 |
|---|---|
| 当前品牌上下文（第一个该调的） | `get_current_brand_context` |
| 品牌档案摘要 | `get_brand_archive_summary` |
| 品牌档案调研问卷 | `get_brand_archive_survey` |
| 产品资料 | `get_brand_products` |
| 自媒体账号（含小红书账号） | `get_platform_accounts` |
| 竞品账号 | `get_brand_competitor_accounts` |
| 行业资料 / 行业动态 | `get_brand_industry_feeds` |
| 业务资产 | `get_brand_business_assets` |

### 【品牌增长策略】→【收集数据】→【小红书】

统一入口：`manage_brand_library`（采集板块归它管）

采集与同步类专用工具：

| 要什么 | 用什么工具 |
|---|---|
| 小红书采集工作台总览（先看这个） | `get_xiaohongshu_collection_workspace` |
| 关键词搜索笔记（行业词/产品词/场景词） | `sync_xiaohongshu_search_notes` |
| 品牌自身作品信息及数据 | `sync_xiaohongshu_brand_notes` |
| 品牌账号同步 | `sync_xiaohongshu_brand_accounts` |
| 竞品账号同步 | `sync_xiaohongshu_competitor_accounts` |
| 对标/标杆笔记同步 | `sync_xiaohongshu_benchmark_notes` |
| 目标用户 | `sync_xiaohongshu_target_users` |
| 采集到的笔记加入素材库 | `add_xiaohongshu_note_to_material_library` |
| 查看小红书素材库条目 | `get_xiaohongshu_material_library_items` |
| 移出素材库 | `remove_xiaohongshu_note_from_material_library` |
| 删除误采集的笔记 | `delete_xhs_collected_note` |

> **数据充分性审计**：先 `get_xiaohongshu_collection_workspace` 看现有存量，不足才补采。补采优先按行业词 / 产品词 / 场景词 / 人群词做 `sync_xiaohongshu_search_notes`。

### 【品牌增长策略】→【品牌增长报告】

统一入口：`manage_growth_reports`

| 要什么 | 用什么工具 |
|---|---|
| 半年营销规划 | `manage_growth_reports` / `create_half_year_marketing_plan` |
| 品牌增长报告 | `manage_growth_reports` / `create_brand_growth_report` |
| 最新增长报告摘要 | `get_latest_brand_growth_report_summary` |
| 营销日历 / 每日热点 / 选题库 | `manage_growth_reports`（对应 section） |
| 小红书营销日历选项 | `get_xiaohongshu_marketing_calendar_options` |
| 机会洞察进度 | `get_opportunity_insight_workspace` |
| 机会洞察三步 | `generate_opportunity_insight_step_one` / `_two` / `_three` |

> 用户只说"做营销方案 / 营销规划 / 报告"时，优先让 `manage_growth_reports` 统一编排；明确只要某一份单体产物时才走专用创建工具。

### 【内容获客】→【小红书】

| 板块 | 要什么 | 用什么工具 |
|---|---|---|
| 营销策划方案 | 一键生成小红书营销方案 | `manage_growth_reports`（营销策划方案 section）→ 必要时配合 `route_website_function_by_intent` 确认 functionKey |
| 每日计划 | 上传当日选题报告 | `create_openclaw_daily_plan` |
| 每日计划 | 查看已有每日计划 | `get_openclaw_daily_plans` |
| 每日复盘 | 上传复盘报告 | `create_openclaw_lobster_diary` |
| 每日复盘 | 查看已有复盘 | `get_openclaw_lobster_diaries` |
| 创作素材 | 上传笔记与图片素材 | `create_openclaw_creative_material` |
| 创作素材 | 查看已有素材 | `get_openclaw_creative_materials` |
| 作品列表 | 原创笔记落库 | `create_xiaohongshu_original_note` |
| 作品列表 | 二创笔记落库 | `create_xiaohongshu_rewrite_note` |
| 作品列表 | 查看近期原创作品 | `get_recent_xiaohongshu_original_works` |
| 原创参考模板 | 取原创参考模板 | `get_xiaohongshu_original_reference_templates` |
| 视频笔记 | 小红书视频 | `manage_xiaohongshu_video` |
| 草稿接力 | 手机端草稿 | `create_xiaohongshu_mobile_draft_session` / `get_xiaohongshu_mobile_draft_session` |
| 草稿接力 | 桌面端草稿 | `create_xiaohongshu_desktop_draft_session` / `get_xiaohongshu_desktop_draft_session` |

> **OpenClaw 板块性质**：每日计划、每日复盘、创作素材、视频作品都是**站内独立持久化归档区，不是生成引擎**。内容在本地生成好，再归档进去。

### 【多元探索平台】→ 图片生成

| 步骤 | 工具 |
|---|---|
| 1. 先看可用模型与选项 | `get_design_workspace_options` |
| 2. 创建生成任务（**必须用返回的 `selectionKey` 指定模型**） | `create_design_work` |
| 3. 查看近期作品 | `get_recent_design_works` |
| 4. 任务未完成时轮询 | `get_task_detail` |

**图片生成模型路径（本团队固定）**：

```
首选：【多元探索平台】的 gpt-image-2
失败：【APIZ / NEX AI 平台】的 gpt-image-2
两者都失败 → 停下报告用户，禁止擅自换模型或降级成占位图
```

### 任务与素材

| 要什么 | 用什么工具 |
|---|---|
| 近期任务摘要 | `get_recent_tasks_summary` |
| 失败任务分析 | `get_failed_tasks_summary` |
| 任务详情 | `get_task_detail` |
| 重试 / 取消任务 | `retry_task` / `cancel_task` |
| 统一素材库条目 | `get_unified_material_library_items` |
| 个人素材资产 | `list_personal_material_assets` |
| 本地素材库存储设置 | `get_local_material_storage_settings` / `update_local_material_storage_settings` |

---

## 三、需要先读后写的场景（默认先确认）

- 删除类动作
- 发布类动作
- 修改配置或密钥
- 高风险写操作
- 技能配置、第三方接口配置、团队邀请与权限

---

## 四、失败处理铁律

**禁止未授权降级。** 这条压倒一切，包括"尽快交付"。

| 失败场景 | ❌ 禁止行为 | ✅ 正确行为 |
|---|---|---|
| MCP 取不到品牌资料 | 自己编品牌背景、编产品卖点 | 停下报告，说明取不到什么、影响哪一步 |
| 采集接口无数据 | 假装有数据、编造对标笔记数据 | 先提交采集任务；仍失败则报告用户 |
| 图片生成两个平台都失败 | 换成纯色图/占位图/跳过配图 | 报告用户：哪步失败、原因、可选方案及代价，等用户选 |
| 上传归档失败 | 当成已上传、只说"已完成" | 明确告知未归档，给出重试方案 |

向用户说清三件事：**哪一步失败了、失败原因是什么、有哪些可选方案及各自代价。**

---

## 五、输出方式（对用户）

- 先给结论，再给关键结果，再给下一步建议
- **不直接抛原始 JSON**
- 不假装执行成功
- 不泄露系统字段、内部 ID、Provider 细节、明文密钥
- 需要回网页承接时，明确告诉用户去哪个页面、为什么、以及你已经帮他做了哪些前置检查
