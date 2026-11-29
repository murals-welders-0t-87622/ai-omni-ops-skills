# 技能注册表（skill-registry）

> 本文件是 `douyin-fullflow-ops` 的 Skill 层单一真源。
> 只回答五件事：
> 1. 当前团队有哪些 Skill；
> 2. 每个 Skill 归哪个专家负责；
> 3. 什么时候该用它；
> 4. 最低输入是什么；
> 5. 产出什么。

---

## 一、使用规则

1. 新增 Skill 时，先补本表，再补路由文档和对应专家文档。
2. 上游专家原则上不维护完整 Skill 清单，只引用本表或 `video-skill-routing.md`。
3. 低层 Skill 的执行细节写在各自 `SKILL.md`，不回灌到主理人文档。
4. 涉及复盘、策略沉淀、版本变更的 Skill，必须同步检查 `weekly-review-methodology.md` 与 `expert-team-governance.md`。

---

## 二、策略层 Skill

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-content-form-mix-planning` | `douyin-strategy-expert` | 规划 5 类内容家族的月度/周度占比 | 品牌资料、业务目标、行业信息、竞品与数据结论、策略优化记录 | 内容家族配比、依据、待确认项 | 用户需确认配比方向 |

---

## 三、选题层 Skill

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-topic-digital-human-planning` | `douyin-topic-expert` | 需要走数字人口播型选题 | 品牌资料、选题目标、竞品/评论/搜索素材、策略优化记录 | 数字人口播型主选题/备选题 | 进入创作前需用户确认 |
| `douyin-topic-microdrama-planning` | `douyin-topic-expert` | 需要走剧情短片型选题 | 品牌资料、冲突方向、竞品与评论素材、策略优化记录 | 剧情短片型主选题/备选题 | 进入创作前需用户确认 |
| `douyin-topic-brand-promo-planning` | `douyin-topic-expert` | 需要走品牌广告型选题 | 品牌主张、产品卖点、活动目标、策略优化记录 | 品牌广告型主选题/备选题 | 进入创作前需用户确认 |
| `douyin-topic-explainer-planning` | `douyin-topic-expert` | 需要走科普讲解型选题 | 概念主题、数据/案例、用户疑问、策略优化记录 | 科普讲解型主选题/备选题 | 进入创作前需用户确认 |
| `douyin-topic-creative-planning` | `douyin-topic-expert` | 需要走创意吸睛型选题 | 品牌目标、视觉概念、传播点、策略优化记录 | 创意吸睛型主选题/备选题 | 进入创作前需用户确认 |
| `ft-douyin-topic-flova-planning` | `douyin-topic-expert` | 需要走 Flova 影师创意型选题 | 品牌资料、视觉钩子、呈现形式簇判定、竞品与评论素材、策略优化记录 | Flova 影师创意型主选题/备选题 + 呈现形式簇（F1–F8）+ 品牌融入身份 + 画幅要求 | 进入创作前需用户确认；与叙镜/灵场/岚序重叠时须报出对比由用户定 |

---

## 四、创作层 Skill

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-digital-human-copywriting` | `douyin-copywriting-expert` | 数字人口播型创作包 | 已确认选题、目标人群、卖点或案例、策略优化记录 | 口播文案、逐段证据 / B-roll 规划、资产缺口、制作能力需求 | 选题需已确认 |
| `douyin-microdrama-script-package` | `douyin-copywriting-expert` | 剧情短片型创作包 | 已确认选题、产品图、角色关系、冲突方向、策略优化记录 | 短剧脚本、分镜提示词、证据位/POV/世界观说明 | 选题需已确认 |
| `douyin-brand-promo-creative-brief` | `douyin-copywriting-expert` | 品牌广告型创作包 | 已确认选题、品牌主张、卖点层级、资产、策略优化记录 | 广告简报、镜头语言、风格参考 | 选题需已确认 |
| `douyin-explainer-creative-brief` | `douyin-copywriting-expert` | 科普讲解型创作包 | 已确认选题、讲解目标、案例或数据、策略优化记录 | 讲解结构、旁白、图解规划 | 选题需已确认 |
| `douyin-creative-video-creative-brief` | `douyin-copywriting-expert` | 创意吸睛型创作包 | 已确认选题、创意目标、参考风格、策略优化记录 | 创意概念包、场景/转场说明 | 选题需已确认 |
| `ft-douyin-flova-creative-brief` | `douyin-copywriting-expert` | Flova 影师创意型创作包 | 已确认选题（含呈现形式簇 F1–F8 与品牌融入身份）、视觉方向、画幅与时长、真实产品资产、策略优化记录 | 六项齐全的 Flova 创作简报：视觉方向 / 品牌融入点（逐镜）/ 画幅与时长 / 真实产品资产清单 / 禁止事项 / 音频方案 | 选题需已确认；缺任一项浮影可退回 |

---

## 五、视频层 Skill：数字人口播型

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-dh-landscape-html-video` | `douyin-digital-human-video-expert` | 横屏数字人口播、讲解、产品说明 | 创作包 + 策略优化记录；由视频专家在制作方案阶段先生成三件套 | 已确认配置包 + 横屏数字人成片 | 完整视频三件套需绑定版本确认 |
| `douyin-dh-landscape-remotion-video` | `douyin-digital-human-video-expert` | 横屏高质量口播、产品评测、复杂讲解、证据巡游 | 已确认创作包、逐段证据 / B-roll 规划、资产清单、任务目录、策略优化记录；由 Skill 先生成三件套 | 已确认配置包 + 横屏 Remotion 数字人成片 + 验收记录 | 完整视频三件套需绑定版本确认；详见 `remotion-landscape-production-contract.md` |
| `douyin-dh-vertical-abroll-video` | `douyin-digital-human-video-expert` | 竖屏数字人口播、ABroll 信息表达 | 创作包 + 策略优化记录；由视频专家在制作方案阶段先生成三件套 | 已确认配置包 + 竖屏数字人成片 | 完整视频三件套需绑定版本确认 |
| `douyin-transcript-broll-planner` | `douyin-digital-human-video-expert` | 口播已有、需要镜头和 Broll 规划 | 口播文案、结构重点、素材约束、策略优化记录 | Broll 规划、镜头说明、素材清单 | 视任务情况而定 |
| `dynamic-video-craft` | `douyin-digital-human-video-expert` | 数字人 A-roll + Remotion B-roll 混合成片；也可只做纯 B-roll 动态视频（产品片 / 解说片 / 单镜头复刻） | 已确认创作包、逐段证据 / B-roll 规划、资产清单、任务目录、策略优化记录；数字人路线另需透明背景人物图与配音 | `DESIGN.md` / `STORYBOARD.md` / `demo.html` + 横屏或竖屏成片 + 验收记录 | 所有完整视频路线均走三件套版本确认；独立片段或纯规划交付不自动触发 |

> `dynamic-video-craft` 是通用外部技能，不在本插件 `skills/` 目录内，安装位置为用户级 `~/.workbuddy/skills/dynamic-video-craft/`。
> 它与 `douyin-dh-landscape-remotion-video` 同属数字人家族横屏 Remotion 链路，二者择一使用，不并行。选型口径见 `video-skill-routing.md` 第三节备注。

---

## 六、视频层 Skill：剧情短片型

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-microdrama-commerce-video` | `douyin-drama-video-expert` | 短剧带货 | 脚本、分镜提示词、真实产品图、策略优化记录 | 剧情带货视频 | 产品与脚本约束需确认 |
| `douyin-3d-animation-short-video` | `douyin-drama-video-expert` | 3D 世界观剧情短片 | 3D 分镜、风格约束、角色/场景说明、策略优化记录 | 3D 剧情视频 | 关键世界观需确认 |
| `douyin-pov-short-film-video` | `douyin-drama-video-expert` | 第一视角、沉浸体验型短片 | POV 脚本、路径动作、场景约束、策略优化记录 | POV 短片视频 | 视角规则需确认 |
| `douyin-chinese-style-short-drama-video` | `douyin-drama-video-expert` | 国风、古风、东方叙事短片 | 剧情脚本、角色设定、美术规则、策略优化记录 | 国风剧情短片 | 风格与人物设定需确认 |
| `douyin-micro-expression-video` | `douyin-drama-video-expert` | 已确认剧情中的单个人物情绪转折镜头；不是完整短剧 | 已确认剧本段落、人物授权/虚构设定、前后镜连续性、情绪路线 | 连续微表情表演镜头、镜头验收记录 | 角色动机和连续性需确认；整片由主剧情 Skill 负责 |
| `douyin-suspense-title-sequence-video` | `douyin-drama-video-expert` | 悬疑开场、标题序列、氛围钩子 | 已确认剧情钩子、准确标题/署名、人物与场景设定、敏感边界 | 悬疑片头/标题序列片段、QA 报告 | 标题文字、悬念主题和版权边界需确认 |

---

## 七、视频层 Skill：品牌广告型

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-brand-promo-video` | `douyin-brand-promo-video-expert` | 品牌主张、品牌认知片 | 广告主张、品牌资产、镜头方向、策略优化记录 | 品牌宣传片 | 主张与风格需确认 |
| `douyin-minimalist-product-ad-video` | `douyin-brand-promo-video-expert` | 单产品极简广告 | 产品图、关键卖点、节奏要求、策略优化记录 | 极简产品广告片 | 产品与主卖点需确认 |
| `douyin-silkscreen-illustration-short-video` | `douyin-brand-promo-video-expert` | 装饰插画风、海报感视频 | 插画元素、配色、版式方向、策略优化记录 | 丝印插画风短片 | 风格需确认 |
| `douyin-digital-product-promo-video` | `douyin-brand-promo-video-expert` | 软件、课程、AI 工具、数字产品宣传 | 界面清单、用户路径、卖点层级、策略优化记录 | 数字产品宣传片 | 界面与卖点需确认 |
| `douyin-promo-video` | `douyin-brand-promo-video-expert` | 通用宣传片、活动传播片 | 主题、卖点、镜头节奏、CTA、策略优化记录 | 通用宣传视频 | 主题与 CTA 需确认 |
| `douyin-surreal-spot-video` | `douyin-brand-promo-video-expert` | 以超现实视觉隐喻表达真实产品卖点 | 已确认创作包、真实产品锚点、事实/禁用承诺、授权资产 | 超现实概念广告成片、三件套与 QA 报告 | 三件套确认；产品事实和合规边界需确认 |

---

## 八、视频层 Skill：科普讲解型

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-paper-collage-explainer-video` | `douyin-explainer-video-expert` | 纸拼贴讲解 | 讲解结构、旁白、拼贴元素、策略优化记录 | 纸拼贴科普视频 | 结构需确认 |
| `douyin-papercraft-stop-motion-explainer-video` | `douyin-explainer-video-expert` | 纸艺定格讲解 | 定格镜头表、纸艺元素、顺序设计、策略优化记录 | 纸艺定格讲解视频 | 结构需确认 |
| `douyin-vox-style-video` | `douyin-explainer-video-expert` | 数据新闻、议题解释、观点拆解 | 论点结构、图表/地图/字幕层、策略优化记录 | Vox 风格讲解视频 | 论点需确认 |
| `douyin-line-doodle-explainer-video` | `douyin-explainer-video-expert` | 流程说明、线条图解 | 关系图、步骤图、线条逻辑、策略优化记录 | 线条图解视频 | 结构需确认 |
| `douyin-mg-voiceover-animation-video` | `douyin-explainer-video-expert` | MG 配音讲解、信息密度高的视频 | 旁白、动效规则、图表/字幕脚本、策略优化记录 | MG 讲解视频 | 旁白与结构需确认 |

---

## 九、视频层 Skill：创意吸睛型

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-handdrawn-live-video` | `douyin-creative-video-expert` | 手绘与实拍融合 | 实拍基底、手绘规则、关键场景、策略优化记录 | 手绘融合创意视频 | 风格需确认 |
| `douyin-fpv-tour-video` | `douyin-creative-video-expert` | 第一视角空间穿越 | 路线、点位、速度控制、策略优化记录 | FPV 创意视频 | 路线需确认 |
| `douyin-live-sketch-motion-video` | `douyin-creative-video-expert` | 实景动态显影、描边创意 | 关键帧、描边逻辑、显影顺序、策略优化记录 | 动态显影创意视频 | 风格需确认 |
| `douyin-ip-toy-grid-motion-video` | `douyin-creative-video-expert` | 已授权 IP/吉祥物的潮玩六宫格动态海报 | 已确认选题、授权角色图、身份约束、标题/音频要求 | 静态海报、6 秒动态海报、QA 报告 | IP 权利、身份锁和版式方案需确认 |
| `douyin-music-video-subtitle-video` | `douyin-creative-video-expert` | 由已确认音乐、节拍与歌词驱动的音乐美学 MV | 授权 Master Audio、锁定歌词、人物/场景资产、目标时长与画幅 | 音乐美学 MV、节拍/歌词映射与 QA | 音频版权、歌词和视觉方案需确认 |
| `douyin-film-reference-prompt-writer` | `douyin-creative-video-expert` | 把影视/广告参考转译为有证据边界的视觉与运镜提示 | 参考名称/图片、主视频 Skill、目标镜头、来源约束 | `FILM-REFERENCE-BRIEF.md` 与可执行提示词 | 辅助 Skill；不单独产出成片或调用生成/发布工具 |

---

## 十、视频层 Skill：Flova 影师创意型

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `ft-douyin-flova-video-production` | `ft-douyin-flova-video-expert` | Flova 平台 165 技能选型与 MCP 调用主入口（三层选型：Priority 卡→分类地图→明细矩阵） | 已确认 Flova 创作简报、画幅/时长/风格需求、品牌融入点、策略优化记录 | 技能选型结论（`skill_id` + 预期画幅 + 预期时长 + 中文乱码风险等级）、成片、定级结论 | **生成前必须过配置确认闸**（技能与理由 / 画幅 / 品牌融入方式 / 音频方案 / 预估额度），未获确认不提交 |

> **三件套的适用口径**：Flova 路线不产出本地 Remotion 工程，因此不适用 `DESIGN.md / STORYBOARD.md / demo.html` 的本地工程三件套；它以**配置确认闸 + 简报版本**替代，确认对象必须绑定到「选定的 `skill_id` + 画幅 + 品牌融入描述 + 音频方案」这一组具体参数。详见 `references/video-skill-production-contract.md` 第 8 节。
>
> **通道互斥**：Flova 出片走 Flova MCP 连接器（`upload_ticket` → `upload_complete` → `run` → `run_status` → `run_result` → `export_video` → `download_all`），不走 `manage_douyin_video_production`；数字人对口型仍唯一走 LTX2.3。

## 十一、数据分析与复盘层 Skill

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-weekly-work-data-fetch` | `douyin-data-review-expert` | 拉取最近一周品牌作品信息及数据 | 时间范围、品牌上下文、作品工作区状态 | 最近一周作品数据样本池、关键指标汇总 | 样本范围需确认 |
| `douyin-weekly-review-analysis` | `douyin-data-review-expert` | 周度多维复盘 | 作品数据样本池、作品脚本/视频形式/素材信息、历史复盘 | 每周复盘分析结论 | 分析范围需确认 |
| `douyin-weekly-optimization-plan` | `douyin-data-review-expert` | 把复盘结论转成下周动作单 | 周复盘结论、历史动作账本 | 下周优化行动单、可量化验证指标 | 优化动作优先级需确认 |
| `douyin-strategy-optimization-record-manager` | `douyin-data-review-expert` | 更新“策略优化记录”，并周期压缩 | 已验证有效的优化结论、现有策略优化记录、压缩周期规则 | 策略优化记录更新、压缩说明 | 仅允许写入已验证结论 |
| `douyin-growth-memory-update` | `douyin-data-review-expert` | 更新品牌增长长期记忆，沉淀少量高价值规律 | 周复盘结论、策略优化记录、历史记忆 | 品牌增长记忆卡、长期规则摘要 | 需满足“多次验证”标准 |

---

## 十二、治理类 Skill

| Skill ID | 归属专家 | 适用场景 | 最低输入 | 输出产物 | 前置确认 |
|---|---|---|---|---|---|
| `douyin-task-records` | `douyin-fullflow-ops-team-lead` | 新任务、阶段交接、暂停/恢复与归档补记 | 任务请求、当前 task/revision、阶段或产物回执 | 可恢复的任务上下文、幂等命令与事件记录 | 真实成员调用仍需 WorkBuddy 正式协作能力 |
| `douyin-version-governance` | `douyin-fullflow-ops-team-lead` | 专家包变更、不可变快照、任务版本使用和备份 | 专家包目录、测试证据、兼容性判断、task_id | 候选 release manifest、文件哈希与使用记录 | 候选快照不代表发布、安装或已加载 |

治理 Skill 通过隔离副本内的 `tooling.governance` 实现。若目标客户端不能访问本地 Python 工具，须将该环节标为未执行，不得以对话文本代替持久化回执。

## 十三、扩展规则

后续新增 Skill 时，按这个顺序处理：

1. 先判断归属哪个专家；
2. 在本表增加一行；
3. 如果是视频层 Skill，再同步更新 `video-skill-routing.md`；
4. 如果改变了上游输入要求，再同步更新 `handoff-contracts.md`；
5. 如果新增的是复盘、治理、版本相关 Skill，再同步更新 `weekly-review-methodology.md` 或 `expert-team-governance.md`；
6. 最后再让专家文档引用，而不是在专家文档里重复维护完整清单。
