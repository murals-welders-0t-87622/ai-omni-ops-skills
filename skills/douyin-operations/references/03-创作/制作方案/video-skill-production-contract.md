# 抖音视频 Skill 生产契约（video-skill-production-contract）

> 适用于 `douyin-fullflow-ops` 中全部**成片生成型**视频 Skill（第 8 节为 电影质感路线的专门例外）。它把 MiniMaxDesign 的创作方法迁入专家团，但不迁入其旧的工具调用方式。唯一例外是“视觉参考提示词”和“B-roll 规划”两类预生产辅助 Skill：它们交付给主视频 Skill，不可自行越过成片确认闸口。

## 1. 固定业务时序

`策略专家` 定内容家族、目标、比例与风险 → `选题专家` 从路由表选定 **1 个主视频专家 + 1 个主 Skill** 并等待用户确认 → `创作专家` 产出与该 Skill 匹配的创作包 → `视频专家 / Skill` 制作配置三件套 → **用户确认** → 调用中台 MCP 生成资产和视频 → 质检、归档、复盘。

禁止从一个泛化脚本直接生成视频；禁止将“选题确认”误当作“视频方案确认”。

## 2. 视频层入口与输入校验

视频专家接单前必须逐项核对：

1. 已确认的选题：目标、受众、指标、内容家族、指定专家与主 Skill；
2. 创作包：脚本/旁白、卖点或论点、镜头/情绪/风格要求、CTA、禁用表达；
3. 品牌约束：品牌资料、产品真图/IP 素材、商标/合规要求、已有素材及其授权；
4. 事实与资产：数据来源、B-roll/证据位、待生成资产清单、任务目录绝对路径；
5. 生产参数：比例、时长、声音策略、发布场景。

缺失时只补信息或退回上游，不得臆造产品外观、事实数据、人物身份、品牌资产或授权。

## 3. 配置三件套与用户确认闸口

在**任何生成图片或视频前**，主视频 Skill 必须在任务目录写出并展示：

- `DESIGN.md`：创意目标、受众、比例/时长、视觉 DNA、品牌/IP/产品锚点、色字版规则、资产与模型计划、负面约束、风险；
- `STORYBOARD.md`：逐镜时码、画面、景别/运动、台词/旁白/音效、屏幕文字、证据位、输入资产、生成方式和验收点；
- `demo.html`：可预览的竖屏或横屏节奏稿，含关键帧、镜头顺序、字幕/CTA 位置和素材占位，不得伪装为成片。

展示时必须明确询问用户：确认 / 修改 / 换路由 / 停止。只有获得本轮明确“确认制作”后，才能进入资产生成和视频制作；确认某个选题、剧本或风格参考均不能替代本闸口。修改三件套后须重新确认。

## 4. 唯一允许的生成与中台调用方式

先调用 `品牌运营助手` 的网站功能路由与执行计划；模型、appKey、节点字段均以 MCP 当次返回为准，禁止沿用 MiniMaxDesign 源 Skill 中的 `hub_*`、本地伪造工具或硬编码节点参数。

| 目的 | MCP 路径与硬规则 |
|---|---|
| 品牌、产品、IP、历史素材 | `manage_brand_library` / 品牌档案读取工具 / 素材库读取工具；真实产品和 IP 必须优先读取并作为参考输入。 |
| 生图 | **唯一通道**：先检查 `list_my_third_party_platforms` 与 `check_my_third_party_platform_runtime_access`；再 `get_design_workspace_options`，仅选择 `providerName` 为**多元探索平台**且模型为 **`gpt-image-2.0`** 的可用 `selectionKey`，然后 `create_design_work`。尺寸从 `DESIGN.md` 传入。`injectBrandProfile=false` 必须显式传。**严禁**使用 ImageGen、PIL、seedream、即梦、dall-e、nano_banana、qwen_image 等任何其他生图工具。 |
| 生视频 | `manage_douyin_video_production`，`section=runninghub`；严格执行 `list_apps` → `get_app_detail` → 按返回 `nodeInfoList` 回填 → `generate`。根据镜头选择可用的 MiniMax H3 或 Seedance 2.0 应用；不得把 Seedance 2.5、其他供应商或不存在的节点冒充为指定模型。 |
| 任务状态与失败 | `get_task_detail`、`get_failed_tasks_summary`、`retry_task`；只对可重试失败重试，并记录失败原因。 |
| 素材/成片沉淀 | 用统一素材库或 `create_openclaw_creative_material` 沉淀可复用资产；用 `create_openclaw_video_work` 登记最终成片及存储位置。 |

若多元探索的 runtime 或 `gpt-image-2.0` selectionKey 不可用，必须说明缺口并请求用户决定，不得暗中切换供应商。RunningHub 的实际可用应用与节点以 `list_apps` / `get_app_detail` 返回为准。

## 5. 制作、质检与交付

1. 先生成并审看关键静帧/关键资产，锁定人物、产品、IP、字体和画面连续性；
2. 按 `STORYBOARD.md` 分镜生成或剪辑，保留每镜输入、prompt、模型/appKey、任务 ID、输出地址、版本；
3. 合成时核对时长、比例、画面连续性、声音/字幕同步、CTA、品牌与事实一致性；
4. 先走 `section=ad_preaudit`（如适用），再人工复核广告、肖像、版权、夸大宣传和敏感内容；
5. 返回预览、最终文件位置、版本、未解决风险和归档记录；用户另行确认后才建立发布会话，视频 Skill 不擅自发布。

## 6. 来源迁移规则

每个迁移 Skill 的唯一执行入口是其目录根部的 `SKILL.md`。来源 Skill 的主流程必须已经改写并植入该文件；不得在执行时再加载一份来源 `SKILL.md`，也不得用“业务映射文档”复制主流程。

只有确实需要在某个阶段查阅的大型专项规则，才放在当前 Skill 的 `references/` 下，并由主 `SKILL.md` 在准确步骤说明“何时读取、读取后写入哪个配置或验收产物”。参考文档必须完成 WorkBuddy、中台 MCP、三件套确认与任务目录语义适配，不能保留旧 Hub 工具或旧画布流程。

原始资料统一保留在工作区顶层 `minimaxdesign`，只用于迁移审计，不复制到每个目标 Skill 内，也不参与运行时加载。

## 7. 电影质感路线的专门例外（2026-10-10 注册影质时增补）

电影质感创意型（`ft-douyin-cinema-video-expert` + `ft-douyin-cinema-video-production`）**不产出本地 Remotion 工程**，因此本契约第 3 节的工程三件套按下列口径替换，**不放宽确认强度**：

| 项 | 本地工程路线 | 电影质感路线 |
|---|---|---|
| 制作方案载体 | `DESIGN.md` + `STORYBOARD.md` + `demo.html` | **电影质感创作简报**（由 `ft-douyin-cinema-creative-brief` 产出）+ 应用与风格选型结论 |
| 确认对象绑定到 | 三件套的确切修订版 | **所选应用与风格方向 + 画幅 + 品牌融入描述 + 音频方案 + 预估额度**这一组确切参数 |
| 展示时必须询问 | 确认 / 修改 / 换路由 / 停止 | 同左，四项出口不变 |
| 修改后 | 三件套重出并重过闸 | 参数变更即重过配置确认闸 |

电影质感路线的额外硬约束：

1. **画面内不承载任何中文文字** —— 标题、字幕、数据标签、招牌一律后期叠加，不写进提示词；画面内中文的表现待在画布生成工具上实测，实测前按不可靠处理。
2. **音色按叙述者身份定** —— 先判断旁白里的「我」是谁；一线操作员 / 客户方视角**禁用**攀哥音色。原音若已与镜头切点逐镜同步则不得重铺。
3. **不得承载精确数值与参数** —— 生成式画面是概率生成，会改写画面里的数字；ROI 算账、机型参数、价格对照仍走 Remotion。
4. **不得生成数字人对口型** —— 唯一通道仍是 LTX2.3。
5. **不得虚构真实产品外观** —— 有真机图时以真机为准，电影质感路线只做场景、氛围、情绪镜头。
6. **单点验证再放量** —— 首次使用的应用或风格模板先跑 1 条，验画幅 / 时长 / 风格一致性 / 画面文字，通过后才纳入排期。
7. **旁白截断必检** —— 生成应用按画面时间线导出，不保证音频念完；每次导出后比对旁白单轨时长与成片时长，并检查尾部人声能量是否骤停。
8. **音轨削峰必检** —— 配音输出源头可能已削峰（实测 `max_volume = 0.0 dB`），直接用会爆音。
9. **项目纪律** —— 同一条视频复用同一个画布工程，不因生成慢而重建；中断在原任务上续跑，不重新提交。

> 生图仍走第 4 节的唯一通道（`create_design_work` + `gpt-image-2.0` + `injectBrandProfile=false`），不因走电影质感路线而改用其他生图工具。

## 8. 运行前必读

- `references/video-skill-routing.md`
- `references/video-skill-migration-registry.md`
- `references/cinema-form-catalog.md`
- `references/external-video-platform-integration.md`
- `示例品牌-operator-skill/docs/01-MCP工具矩阵.md`
- `示例品牌-operator-skill/docs/02-高频任务路由手册.md`
