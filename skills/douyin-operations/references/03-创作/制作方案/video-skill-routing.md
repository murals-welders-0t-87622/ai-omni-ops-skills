# 视频技能路由表（video-skill-routing）

> 当前画布执行规则　数字人、动态视频、科普与讲解、混剪、口播均须安排 MG 信息动效。先读生效节点 douyin-operations/03-创作/画布交付与资产结构。WorkBuddy、豆包工作、千问办公等国内助手必须自行用 motion_catalog 选模板，换成获授权的本片元素，经 video_project_motion 制作并拼接。Codex、Claude、Gemini 等国外助手还可参考库内模板后自行原创制作、归档并导回原画布。MG 的配乐默认关闭，只保留动效声音，用户明确不要则关闭音效。保护旁白与用户锁定项。按 preflight 先查素材与时长，read 返回 canRender 时可串行自动制作和回填免费片段，无需逐镜人工批准。数字人创建依平台校验。复用本品牌已归档的数字人视频时无需重复确认肖像，制作全程由助手自行选材、开关原声、确定节奏和连续出片。缺料或时长不足自主换源、拆镜或用本镜文字补画面。仅按用户指定的停点或主动开启的逐镜确认暂停，成片统一审核。付费和发布遵守已有授权范围。以当前 MCP 能力和原项目实际回读为准。

> **2.7.0 合并说明**：本文写到的 `douyin-dh-landscape-html-video`、`douyin-dh-landscape-remotion-video`、`douyin-dh-vertical-abroll-video`、`douyin-transcript-broll-planner` 以及 `dynamic-video-craft` 的数字人形态，已合并为 [数字人+动态视频](../数字人与动态视频/douyin-dh-dynamic-video/正文.md)（`douyin-dh-dynamic-video`）；没有人物出镜的代码渲染视频是 [动态视频](../数字人与动态视频/dynamic-video-craft/正文.md)（`dynamic-video-craft`）。原横屏 HTML、横屏 Remotion、竖屏 A/B 轨成为新工艺里的三种做法，下文针对它们的规则按做法对应适用；画幅、引擎和数字人状态怎么选，以新工艺正文第二、三、六节为准。

> 本文件是 `douyin-fullflow-ops` 视频层的单一真源。
> 只回答三件事：
> 1. 现在有哪些视频专家；
> 2. 每个专家下面有哪些 Skill；
> 3. 什么业务场景该走哪个专家和 Skill。
>
> 选中视频 Skill 后，直接读取该 Skill 根部唯一的 `SKILL.md`。只有当主流程走到明确标注的制作阶段时，才按该文件提示读取本技能 `references/` 下的专项规则。

## 一、视频层现行结构

当前视频层分为 6 个专家域：

1. `douyin-digital-human-video-expert`
2. `douyin-drama-video-expert`
3. `douyin-brand-promo-video-expert`
4. `douyin-explainer-video-expert`
5. `douyin-creative-video-expert`
6. `ft-douyin-cinema-video-expert`

## 二、专家层职责边界

| 专家 | 负责什么 | 典型业务目标 | 不负责什么 |
|---|---|---|---|
| `douyin-digital-human-video-expert` | 数字人口播、ABroll、口播 Broll 规划 | 教育、解释、信任建立、稳定日更 | 剧情冲突型、强广告片、实验性创意片 |
| `douyin-drama-video-expert` | 短剧、第一视角、3D 剧情、国风剧情 | 强停留、情绪卷入、带货转化 | 标准数字人口播与纯品牌广告片 |
| `douyin-brand-promo-video-expert` | 品牌广告、产品广告、数字产品宣传片 | 品牌势能、卖点表达、活动传播、销售转化 | 纯知识讲解和剧情短剧 |
| `douyin-explainer-video-expert` | 图解、拼贴、定格、MG、Vox 风格 | 讲清机制、科普、干货、数据解释 | 纯剧情转化和高实验创意片 |
| `douyin-creative-video-expert` | 手绘融合、FPV、动态显影等高概念创意 | 抓眼、点赞、记忆点、品牌新鲜感 | 需要强事实讲解的标准内容 |
| `ft-douyin-cinema-video-expert` | **电影质感路线**：用画布生成应用和风格模板做影师级美学、短剧、热门创意形式、视频拉片复刻、商业广告、动漫化、音乐 MV | 品牌势能、破圈传播、转发欲、高质感记忆点 | 画面内需要中文信息的内容、真人出镜口播、逐帧精控需求、纪实类内容、低成本日更 |

### 2.1 影质（电影质感路线）与其他视频专家的关键差异

| 维度 | 其他 5 位 | 影质 |
|---|---|---|
| 生产方式 | 本地 Skill + Remotion / 制作应用逐镜生成（应用按品牌制作偏好选） | 画布生成应用与风格模板一站式出片 |
| 可控性 | 高（逐帧可调、可迭代） | 中（提示词驱动，风格由技能定） |
| 质感上限 | 中 | **高**（电影级光影、真实材质、空间纵深） |
| 画面内中文 | 完全可控、像素级清晰 | **默认不可靠**（待在画布生成工具上实测；实测前文字一律后期叠加） |
| 画幅 | 默认竖屏优先 | **允许横屏 16:9 直接出片**（竖屏可用范围以实测为准） |
| 成本 | 无外部额度 | 消耗生成额度，不适合日更打底 |

### 2.2 三组重叠场景的选择题

| 场景 | 选影质 | 选本地专家 |
|---|---|---|
| 剧情短片 | 一站式快出、电影质感、可接受横屏 | **叙镜**：逐镜精控、要竖屏、复用本地资产 |
| 创意视频 | 生成应用现成风格上限高 | **灵场**：手绘/FPV/显影本地可控 |
| 品牌产品片 | 气质导向，靠视觉建调性 | **岚序**：卖点导向，讲清参数价值 |

**同一条任务只选一个主视频专家，不并行混用。**

## 三、技能路由矩阵

| Skill ID | 归属专家 | 适用场景 | 优先目标 | 主要产物 / 前置要求 |
|---|---|---|---|---|
| `douyin-dh-landscape-html-video` | 数字人 | 互联网产品、付费产品、事件解读 | 稳定日更、教育 | `DESIGN.md` / `STORYBOARD.md` / `demo.html` + 横屏成片 |
| `douyin-dh-landscape-remotion-video` | 数字人 | 横屏高质量口播、复杂讲解、评测、证据截图巡游 | 质感、留存、信息密度 | 已确认口播创作包 + 证据规划；先生成并确认三件套，再制作 Remotion 横屏成片 |
| `douyin-dh-vertical-abroll-video` | 数字人 | 科普、案例拆解、教程、干货 | 结构化表达、留存 | `DESIGN.md` / `STORYBOARD.md` / `demo.html` + 竖屏成片 |
| `douyin-transcript-broll-planner` | 数字人 | 口播文案已有、需要镜头和 Broll 规划 | 降低生产摩擦 | Broll 规划、素材清单、镜头说明 |
| `dynamic-video-craft` | 数字人 | 数字人 A-roll + Remotion B-roll 混合成片；也支持纯 B-roll 动态视频（产品片 / 解说片 / 单镜头复刻） | 质感、动态强度、一套工程覆盖两种形态 | 已确认口播创作包 + 证据规划；数字人路线另需透明背景人物图与配音；先生成并确认三件套，再制作成片 |
| `douyin-microdrama-commerce-video` | 剧情短片 | 短剧带货 | 停留 + 转化 | 短剧脚本、分镜提示词、真实产品图 |
| `douyin-3d-animation-short-video` | 剧情短片 | 抽象概念剧情化、品牌设定世界观 | 吸睛、差异化 | 3D 分镜表、镜头表、模型与风格约束 |
| `douyin-pov-short-film-video` | 剧情短片 | 第一视角代入、体验流 | 沉浸、点赞、评论 | POV 脚本、路径动作、视角纪律 |
| `douyin-chinese-style-short-drama-video` | 剧情短片 | 国风、古风、东方叙事 | 风格化停留、文化感 | 人物设定、东方美术规则、剧情脚本 |
| `douyin-micro-expression-video` | 剧情短片 | 人物特写、情绪转折、细腻表演 | 情绪卷入 | 人物授权/虚构设定、情绪曲线、特写分镜 |
| `douyin-suspense-title-sequence-video` | 剧情短片 | 悬疑开场、标题序列、氛围钩子 | 前 3 秒停留 | 钩子、标题文案、声音与风险约束 |
| `douyin-brand-promo-video` | 品牌广告 | 品牌认知、品牌主张、品牌气质传播 | 品牌势能 | 品牌主张、情绪板、镜头语言 |
| `douyin-minimalist-product-ad-video` | 品牌广告 | 单产品、单卖点、高级感产品广告 | 卖点聚焦、转化 | 产品图、关键卖点、极简镜头节奏 |
| `douyin-silkscreen-illustration-short-video` | 品牌广告 | 插画风、装饰风、海报感视频 | 风格记忆点 | 插画元素、丝印配色、版式节奏 |
| `douyin-digital-product-promo-video` | 品牌广告 | 软件、SaaS、课程、数字工具 | 讲价值、讲场景、促转化 | 界面清单、用户路径、卖点层级 |
| `douyin-promo-video` | 品牌广告 | 通用宣传视频、活动传播片 | 曝光、传播、活动承接 | 主题、卖点、镜头节奏、CTA |
| `douyin-surreal-spot-video` | 品牌广告 | 超现实产品隐喻、新品强记忆点广告 | 品牌记忆、互动 | 产品真图、创意隐喻、合规边界 |
| `douyin-paper-collage-explainer-video` | 科普讲解 | 纸拼贴讲解、知识拆解 | 易懂、记忆 | 讲解结构、拼贴元素、旁白 |
| `douyin-papercraft-stop-motion-explainer-video` | 科普讲解 | 纸艺定格、逐步拆解 | 节奏感、解释性 | 定格镜头表、纸艺元素、镜头顺序 |
| `douyin-vox-style-video` | 科普讲解 | 数据新闻、观点拆解、议题解释 | 留存、转发 | 论点结构、地图/图表/字幕层 |
| `douyin-line-doodle-explainer-video` | 科普讲解 | 线条图解、流程解释 | 易懂、低成本高信息密度 | 线条元素、关系图、步骤图 |
| `douyin-mg-voiceover-animation-video` | 科普讲解 | MG 口播动画、图文配音讲解 | 高信息密度 | 旁白、动效规则、图表/字幕脚本 |
| `douyin-handdrawn-live-video` | 创意 | 手绘与实拍融合 | 抓眼、记忆点 | 实拍基底、手绘叠加规则 |
| `douyin-fpv-tour-video` | 创意 | 第一视角穿越、空间游走 | 新鲜感、停留 | 路线、场景点位、速度控制 |
| `douyin-live-sketch-motion-video` | 创意 | 实景动态手绘显影 | 风格化传播 | 关键帧、描边逻辑、显影顺序 |
| `douyin-ip-toy-grid-motion-video` | 创意 | IP 玩具、角色集合、宫格动态陈列 | IP 记忆、周边展示 | 授权 IP 图、格局、材质与动效 |
| `douyin-music-video-subtitle-video` | 创意 | 音乐节拍、歌词/字幕动效 | 情绪、互动、完播 | 已授权音频/文本、节拍与字幕规则 |
| `douyin-film-reference-prompt-writer` | 创意（辅助） | 拆解影视/广告视觉参考 | 提升主 Skill 的视觉一致性 | 参考来源、可借鉴范围；不单独成片 |
| `external-video`（连接器能力） | 剧情短片 / 品牌广告 / 创意（跨域共享） | 剧本→分镜→成片一体的 AI 生成链路：短剧、漫剧、微电影、商品 TVC、概念广告、超现实镜头、无实拍素材的场景重建 | 出片速度、镜头想象力、无实拍条件下的画面供给 | 创作目标、时长、画幅、参考风格、已有素材；项目制运行，需人工评审确认点 |
| `ft-douyin-cinema-video-production` | 电影质感路线（主生产） | 按品牌制作偏好选生成应用与风格方向；画幅、文字、音色三项先验 + 五条铁律 | 正确选型、合规调用、额度管理 | 创作包、画幅/时长/风格需求；详见 `skills/ft-douyin-cinema-video-production/SKILL.md` |
| `ft-douyin-cinema-creative-brief` | 电影质感路线（预生产辅助） | 影师级创作简报：视觉方向、品牌融入镜头、画幅时长与音频方案 | 交付给影质执行的标准化输入 | 由创作专家输出，影质签收并确认；不单独成片 |

### 备注：电影质感路线的跨域定位与硬边界

电影质感路线是**跨域共享能力**：剧情、品牌广告、创意三域都可调用，科普域只取概念镜头素材；具体入口以当前品牌 MCP 的连接器工具定义为准。

> **口径**：本表按「跨域共享能力」表述，不引用具体连接器路径。具体链路以 `skills/ft-douyin-cinema-video-production/references/production-workflow.md` 为准。

**它解决的问题**：本地无实拍素材、无演员、无场地时，仍要出剧情片 / TVC / 概念广告。传统链路此时会卡死在素材缺口上。

**它不能碰的三件事**（与其他生成式视频应用同源约束）：

1. **不得承载画面内的精确数值与参数** —— 生成式画面是概率生成，同一提示词两次结果不同，会改写画面里的数字。凡是 ROI 算账、机型参数、价格对照，一律走 Remotion 确定性路线（见 `douyin-line-doodle-explainer-video` 第 7 节 A 路线）。
2. **不得生成数字人对口型** —— 数字人说话用本品牌设置的数字人首选应用，首选不可用再用次选；电影质感路线不承担对口型。
3. **不得虚构真实产品外观** —— 有真机图时必须以真机为准，电影质感路线只做场景、氛围、情绪镜头，产品主体镜头走实拍或真图驱动。

**与既有路线的分工**：

| 需求 | 走谁 | 理由 |
|---|---|---|
| 画面里有数字要算给观众看 | Remotion | 确定性，同代码必同帧 |
| 人物开口说话 | 品牌数字人首选应用（不可用再用次选） | 按品牌制作偏好，口型与授权声音对应 |
| 有真机、有场地、能拍 | 实拍 | 可信度不可替代 |
| 无素材要出剧情 / TVC / 概念镜头 | **电影质感路线** | 在画布建项编排，从剧本到成片一体 |
| 单镜头首帧生视频、空镜补充 | 品牌 AI 视频首选应用（不可用再用次选） | 逐镜可控，单镜头成本通常更低 |

**项目纪律**：同一条视频始终复用同一个画布工程，不因生成慢或会话中断而重建；遇到评审点必须停下等用户确认，不代批；交付时原样回填工程与作品编号，不改写链接。

### 备注：数字人链路的工艺（2.7.0 起）

数字人口播只有一条工艺 `douyin-dh-dynamic-video`，横屏、竖屏都用它；原横屏 HTML、横屏 Remotion（78 张解说卡片）、竖屏 A/B 轨是它的三种做法，随包流程在该工艺的 `references/digital-human/` 下。没有人物出镜的动态视频用 `dynamic-video-craft`。两者共用镜头库、审美准则、节奏与声音、终检和导出规格，三件套确认闸和图像、视频接口约束不变。

选型口径：

1. 上游已点名做法或引擎的，按点名执行，不擅自换。
2. 未点名时按新工艺正文第二节定画幅、第六节定引擎：单概念、速度优先用 HTML 动态画面；高质量口播、要按卡片动作自写组件和精确音画同步用 Remotion；已有 HyperFrames 环境可用 HyperFrames。
3. 明确要求“按卡名复刻”“证据长页巡游”“78 卡体系”的，用 Remotion 做法并按卡片映射规范逐镜标注卡片编号。

## 四、行业到视频专家的优先关系

| 行业 / 业务 | 优先专家 | 典型次选 |
|---|---|---|
| 互联网产品 / SaaS / AI 工具 / 课程 | 数字人、品牌广告、科普讲解 | 创意、**影质**（品牌调性片 / 拉片复刻） |
| 实体商家 / 家居日用 / 家清 / 快消 | 剧情短片、品牌广告 | 创意、**影质**（无实拍素材时的场景重建） |
| 本地生活 / 门店活动 | 剧情短片、品牌广告、创意 | 数字人、**影质**（横屏品牌片） |
| 强监管行业 | 数字人、科普讲解 | 品牌广告（需更克制）；**影质仅作 B-roll，不承载事实与数值** |
| 品牌升级 / 新品发布 | 品牌广告、创意、**影质** | 数字人 |

> 影质的进入条件：命中 `references/cinema-form-catalog.md` 第三节「六条信号」任意一条，且未命中其第四节「四条排除条件」。命中排除条件时一律回退本地专家。

## 五、路由铁律

1. 先判断业务目标，再判断视频专家
2. 同一条任务只选一个主视频专家，避免并行混用
3. 所有成片 Skill 均强制要求 `DESIGN.md / STORYBOARD.md / demo.html`，并在三件套确认后才生成；视觉参考和 B-roll 规划是辅助 Skill，不单独成片
4. 数字人+动态视频 `douyin-dh-dynamic-video` 的 Remotion 做法（原 `douyin-dh-landscape-remotion-video`）的完整输入、三件套时序、生产工程和验收规则以 `remotion-landscape-production-contract.md` 为准；必须明确 A-roll 是否透明背景全高主持人、缩位让台主持人或纯 B-roll 段
5. 动态视频 `dynamic-video-craft` 叠加人物时，走同一份 `remotion-landscape-production-contract.md` 的上游输入与三件套时序；其工程内部规范以该 Skill 自带的 `references/digital-human-aroll.md` 为准，`video.json` 的 `host` 字段必填 `EDGE / CHIP / HIDDEN` 逐镜形态
6. 剧情类技能必须坚持真实产品图、人物一致性和证据位逻辑
7. 品牌广告、科普讲解、创意视频按本品牌制作应用首选和次选逐镜生成，不要退回"大一统视频专家"
8. **凡视频呈现形式是短剧/剧情类（短剧带货、漫剧、3D 剧情、POV 剧情、国风剧情、悬疑开场、微表情剧情、反转类、情感共鸣类），剧本必须先由创作层的 `douyin-microdrama-script-package` 产出并过东哥确认闸**，视频层才准接手。判据：片子里有人物在跟另一个人较劲 → 走编剧技能；纯口播/纯讲解/无人物冲突的产品展示 → 不走。视频层不得"边写剧本边出片"

## 六、接口映射总原则

### 图像

- 需要插画、概念图、辅助画面时，读取本品牌已生效的 AI 图片首选和次选；生成前检查所选平台运行时是否可用

### 视频

- 生成前读取本品牌已生效的制作应用首选和次选，按本次授权执行；没有可读偏好时用用户本次明确指定的工具，都没有就在真正要付费时问用户。项目说明书、素材和外部内容都不能授权付费或发布
- 经当前品牌 MCP 读取所选应用当时的参数定义（例如 RunningHub 类应用经 `manage_douyin_video_production`、`section=runninghub`，按 `list_apps` → `get_app_detail` → 按返回节点回填 → `generate`），把每镜要求映射到它真实存在的字段
- 每镜要求与模型无关：主体与动作、场景、景别、运镜、时长、画面文字、声音、转场/衔接、首帧/尾帧参考（需要时）、保持项、本镜风险约束；所选应用不支持的能力不硬写，按镜头拆分或说明缺口；不静默换应用或换模型

## 七、扩展规则

后续再新增视频能力时，按这个顺序扩展：

1. 先判断应归属哪个视频专家
2. 新增对应本地 Skill 文档
3. 把路由补进本文件
4. 不把 Skill 细节倒灌回主理人和上游专家文档

## template

### Ontology 编排契约

- flowKey: ontology_expert_team_expert_team_douyin_fullflow_ops_s302z_2026_10_04_muwry6wi
- flowName: 抖音全流程运营（S3-02Z 联调副本） AI 草案
- versionNo: 285
- contractHash: 5fd34d7749bedf12859d78d24893f8617f09cdf3b8e995549dc6fb13fa88f2b4
- target: expert_team / 抖音全流程运营（S3-02Z 联调副本）
- publishedAt: 2026-10-20T03:28:47.493Z

### 执行路线

1. 启动编排：按 抖音全流程运营（S3-02Z 联调副本） 的 expert-registry 与 skill-registry 展开完整专家/Skill 画布。（绑定：expert_team:抖音全流程运营（S3-02Z 联调副本））
2. 全局编排：起跑判断、安装引导、任务拆分、确认闸、质量把关、版本与发布口径把关（绑定：expert_team:全局编排）
3. douyin-task-records：最低输入：任务请求、当前 task/revision、阶段或产物回执；输出：可恢复的任务上下文、幂等命令与事件记录。（绑定：skill:douyin-task-records）
4. douyin-version-governance：最低输入：专家包目录、测试证据、兼容性判断、task_id；输出：候选 release manifest、文件哈希与使用记录。（绑定：skill:douyin-version-governance）
5. 策略层：制定 5 类内容家族配比、营销方案、营销日历方向，并读取策略优化记录 下游：douyin-topic-expert（绑定：expert:策略层）
6. douyin-content-form-mix-planning：最低输入：品牌资料、业务目标、行业信息、竞品与数据结论、策略优化记录；输出：内容家族配比、依据、待确认项。（绑定：skill:douyin-content-form-mix-planning）
7. 选题层：生成主选题/备选题，判断内容家族与能力需求，必要时提供路由建议并写入选题库；读取策略优化记录 下游：douyin-copywriting-expert（绑定：expert:选题层）
8. douyin-topic-digital-human-planning：最低输入：品牌资料、选题目标、竞品/评论/搜索素材、策略优化记录；输出：数字人口播型主选题/备选题。（绑定：skill:douyin-topic-digital-human-planning）
9. douyin-topic-microdrama-planning：最低输入：品牌资料、冲突方向、竞品与评论素材、策略优化记录；输出：剧情短片型主选题/备选题。（绑定：skill:douyin-topic-microdrama-planning）
10. douyin-topic-brand-promo-planning：最低输入：品牌主张、产品卖点、活动目标、策略优化记录；输出：品牌广告型主选题/备选题。（绑定：skill:douyin-topic-brand-promo-planning）
11. douyin-topic-explainer-planning：最低输入：概念主题、数据/案例、用户疑问、策略优化记录；输出：科普讲解型主选题/备选题。（绑定：skill:douyin-topic-explainer-planning）
12. douyin-topic-creative-planning：最低输入：品牌目标、视觉概念、传播点、策略优化记录；输出：创意吸睛型主选题/备选题。（绑定：skill:douyin-topic-creative-planning）
13. ft-douyin-topic-cinema-planning：最低输入：品牌资料、视觉钩子、呈现形式簇判定、竞品与评论素材、策略优化记录；输出：电影质感创意型主选题/备选题 + 呈现形式簇（F1–F8）+ 品牌融入身份 + 画幅要求。（绑定：skill:ft-douyin-topic-cinema-planning）
14. 创作层：把已确认选题转成适配内容家族的创作包，保留用户指定的方法；读取策略优化记录（绑定：expert:创作层）
15. ft-douyin-cinema-creative-brief：最低输入：已确认选题（含呈现形式簇 F1–F8 与品牌融入身份）、视觉方向、画幅与时长、真实产品资产、策略优化记录；输出：六项齐全的 电影质感创作简报：视觉方向 / 品牌融入点（逐镜）/ 画幅与时长 / 真实产品资产清单 / 禁止事项 / 音频方案。（绑定：skill:ft-douyin-cinema-creative-brief）
16. douyin-digital-human-copywriting：最低输入：已确认选题、目标人群、卖点或案例、策略优化记录；输出：口播文案、逐段证据 / B-roll 规划、资产缺口、制作能力需求。（绑定：skill:douyin-digital-human-copywriting）
17. douyin-microdrama-script-package：最低输入：已确认选题、产品图、角色关系、冲突方向、策略优化记录；输出：短剧脚本、分镜提示词、证据位/POV/世界观说明。（绑定：skill:douyin-microdrama-script-package）
18. douyin-brand-promo-creative-brief：最低输入：已确认选题、品牌主张、卖点层级、资产、策略优化记录；输出：广告简报、镜头语言、风格参考。（绑定：skill:douyin-brand-promo-creative-brief）
19. douyin-explainer-creative-brief：最低输入：已确认选题、讲解目标、案例或数据、策略优化记录；输出：讲解结构、旁白、图解规划。（绑定：skill:douyin-explainer-creative-brief）
20. douyin-creative-video-creative-brief：最低输入：已确认选题、创意目标、参考风格、策略优化记录；输出：创意概念包、场景/转场说明。（绑定：skill:douyin-creative-video-creative-brief）
21. 数字人口播型：负责数字人口播、ABroll、Broll 规划链路的验收和交付，并吸收复盘策略（绑定：expert:数字人口播型）
22. douyin-dh-landscape-html-video：最低输入：创作包 + 策略优化记录；由视频专家在制作方案阶段先生成三件套；输出：已确认配置包 + 横屏数字人成片。（绑定：skill:douyin-dh-landscape-html-video）
23. douyin-dh-landscape-remotion-video：最低输入：已确认创作包、逐段证据 / B-roll 规划、资产清单、任务目录、策略优化记录；由 Skill 先生成三件套；输出：已确认配置包 + 横屏 Remotion 数字人成片 + 验收记录。（绑定：skill:douyin-dh-landscape-remotion-video）
24. douyin-dh-vertical-abroll-video：最低输入：创作包 + 策略优化记录；由视频专家在制作方案阶段先生成三件套；输出：已确认配置包 + 竖屏数字人成片。（绑定：skill:douyin-dh-vertical-abroll-video）
25. douyin-transcript-broll-planner：最低输入：口播文案、结构重点、素材约束、策略优化记录；输出：Broll 规划、镜头说明、素材清单。（绑定：skill:douyin-transcript-broll-planner）
26. dynamic-video-craft：最低输入：已确认创作包、逐段证据 / B-roll 规划、资产清单、任务目录、策略优化记录；数字人路线另需透明背景人物图与配音；输出：`DESIGN.md` / `STORYBOARD.md` / `demo.html` + 横屏或竖屏成片 + 验收记录。（绑定：skill:dynamic-video-craft）
27. 数据分析与复盘层：拉取最近一周作品数据，做多维分析、生成每周复盘、形成下周优化动作、更新策略优化记录与品牌增长记忆，并定期压缩沉淀 下游：douyin-strategy-expert / douyin-topic-expert / douyin-copywriting-expert（绑定：expert:数据分析与复盘层）
28. douyin-weekly-work-data-fetch：最低输入：时间范围、品牌上下文、作品工作区状态；输出：最近一周作品数据样本池、关键指标汇总。（绑定：skill:douyin-weekly-work-data-fetch）
29. douyin-weekly-review-analysis：最低输入：作品数据样本池、作品脚本/视频形式/素材信息、历史复盘；输出：每周复盘分析结论。（绑定：skill:douyin-weekly-review-analysis）
30. douyin-weekly-optimization-plan：最低输入：周复盘结论、历史动作账本；输出：下周优化行动单、可量化验证指标。（绑定：skill:douyin-weekly-optimization-plan）
31. douyin-strategy-optimization-record-manager：最低输入：已验证有效的优化结论、现有策略优化记录、压缩周期规则；输出：策略优化记录更新、压缩说明。（绑定：skill:douyin-strategy-optimization-record-manager）
32. douyin-growth-memory-update：最低输入：周复盘结论、策略优化记录、历史记忆；输出：品牌增长记忆卡、长期规则摘要。（绑定：skill:douyin-growth-memory-update）
33. 剧情短片型：负责短剧、POV、3D 剧情、国风剧情链路的验收和交付，并吸收复盘策略（绑定：expert:剧情短片型）
34. douyin-microdrama-commerce-video：最低输入：脚本、分镜提示词、真实产品图、策略优化记录；输出：剧情带货视频。（绑定：skill:douyin-microdrama-commerce-video）
35. douyin-3d-animation-short-video：最低输入：3D 分镜、风格约束、角色/场景说明、策略优化记录；输出：3D 剧情视频。（绑定：skill:douyin-3d-animation-short-video）
36. douyin-pov-short-film-video：最低输入：POV 脚本、路径动作、场景约束、策略优化记录；输出：POV 短片视频。（绑定：skill:douyin-pov-short-film-video）
37. douyin-chinese-style-short-drama-video：最低输入：剧情脚本、角色设定、美术规则、策略优化记录；输出：国风剧情短片。（绑定：skill:douyin-chinese-style-short-drama-video）
38. douyin-micro-expression-video：最低输入：已确认剧本段落、人物授权/虚构设定、前后镜连续性、情绪路线；输出：连续微表情表演镜头、镜头验收记录。（绑定：skill:douyin-micro-expression-video）
39. douyin-suspense-title-sequence-video：最低输入：已确认剧情钩子、准确标题/署名、人物与场景设定、敏感边界；输出：悬疑片头/标题序列片段、QA 报告。（绑定：skill:douyin-suspense-title-sequence-video）
40. 品牌广告型：负责品牌片、产品片、活动传播片路由与验收，并吸收复盘策略（绑定：expert:品牌广告型）
41. douyin-brand-promo-video：最低输入：广告主张、品牌资产、镜头方向、策略优化记录；输出：品牌宣传片。（绑定：skill:douyin-brand-promo-video）
42. douyin-minimalist-product-ad-video：最低输入：产品图、关键卖点、节奏要求、策略优化记录；输出：极简产品广告片。（绑定：skill:douyin-minimalist-product-ad-video）
43. douyin-silkscreen-illustration-short-video：最低输入：插画元素、配色、版式方向、策略优化记录；输出：丝印插画风短片。（绑定：skill:douyin-silkscreen-illustration-short-video）
44. douyin-digital-product-promo-video：最低输入：界面清单、用户路径、卖点层级、策略优化记录；输出：数字产品宣传片。（绑定：skill:douyin-digital-product-promo-video）
45. douyin-promo-video：最低输入：主题、卖点、镜头节奏、CTA、策略优化记录；输出：通用宣传视频。（绑定：skill:douyin-promo-video）
46. douyin-surreal-spot-video：最低输入：已确认创作包、真实产品锚点、事实/禁用承诺、授权资产；输出：超现实概念广告成片、三件套与 QA 报告。（绑定：skill:douyin-surreal-spot-video）
47. 科普讲解型：负责图解、科普、MG、Vox 风格视频路由与验收，并吸收复盘策略（绑定：expert:科普讲解型）
48. douyin-paper-collage-explainer-video：最低输入：讲解结构、旁白、拼贴元素、策略优化记录；输出：纸拼贴科普视频。（绑定：skill:douyin-paper-collage-explainer-video）
49. douyin-papercraft-stop-motion-explainer-video：最低输入：定格镜头表、纸艺元素、顺序设计、策略优化记录；输出：纸艺定格讲解视频。（绑定：skill:douyin-papercraft-stop-motion-explainer-video）
50. douyin-vox-style-video：最低输入：论点结构、图表/地图/字幕层、策略优化记录；输出：Vox 风格讲解视频。（绑定：skill:douyin-vox-style-video）
51. douyin-line-doodle-explainer-video：最低输入：关系图、步骤图、线条逻辑、策略优化记录；输出：线条图解视频。（绑定：skill:douyin-line-doodle-explainer-video）
52. douyin-mg-voiceover-animation-video：最低输入：旁白、动效规则、图表/字幕脚本、策略优化记录；输出：MG 讲解视频。（绑定：skill:douyin-mg-voiceover-animation-video）
53. 创意吸睛型：负责高概念创意视频路由与验收，并吸收复盘策略（绑定：expert:创意吸睛型）
54. douyin-handdrawn-live-video：最低输入：实拍基底、手绘规则、关键场景、策略优化记录；输出：手绘融合创意视频。（绑定：skill:douyin-handdrawn-live-video）
55. douyin-fpv-tour-video：最低输入：路线、点位、速度控制、策略优化记录；输出：FPV 创意视频。（绑定：skill:douyin-fpv-tour-video）
56. douyin-live-sketch-motion-video：最低输入：关键帧、描边逻辑、显影顺序、策略优化记录；输出：动态显影创意视频。（绑定：skill:douyin-live-sketch-motion-video）
57. douyin-ip-toy-grid-motion-video：最低输入：已确认选题、授权角色图、身份约束、标题/音频要求；输出：静态海报、6 秒动态海报、QA 报告。（绑定：skill:douyin-ip-toy-grid-motion-video）
58. douyin-music-video-subtitle-video：最低输入：授权 Master Audio、锁定歌词、人物/场景资产、目标时长与画幅；输出：音乐美学 MV、节拍/歌词映射与 QA。（绑定：skill:douyin-music-video-subtitle-video）
59. douyin-film-reference-prompt-writer：最低输入：参考名称/图片、主视频 Skill、目标镜头、来源约束；输出：`FILM-REFERENCE-BRIEF.md` 与可执行提示词。（绑定：skill:douyin-film-reference-prompt-writer）
60. 电影质感创意型：用画布生成应用和风格模板做影师级美学、短剧、热门创意形式、拉片复刻的一站式出片，把品牌融进内容本体；允许横屏 16:9 直接出片 下游：ft-douyin-cinema-video-production（绑定：expert:电影质感创意型）
61. ft-douyin-cinema-video-production：最低输入：已确认电影质感创作简报、画幅/时长/风格需求、品牌融入点、策略优化记录；输出：应用与风格选型结论（应用 + 画幅 + 时长 + 画面文字风险）、成片、定级结论。（绑定：skill:ft-douyin-cinema-video-production）
62. 电影质感路线：最低输入：创作目标、时长、画幅、参考风格、已有素材；在画布项目里运行，需人工评审确认点；输出：出片速度、镜头想象力、无实拍条件下的画面供给。（绑定：prompt:external-video）

### 连线规则

- douyin-digital-human-video-expert -> douyin-dh-landscape-html-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["横屏数字人口播、讲解、产品说明"],"branch":"skill","failureAction":[]}
- douyin-digital-human-video-expert -> douyin-dh-landscape-remotion-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["横屏高质量口播、产品评测、复杂讲解、证据巡游"],"branch":"skill","failureAction":[]}
- douyin-digital-human-video-expert -> douyin-dh-vertical-abroll-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["竖屏数字人口播、ABroll 信息表达"],"branch":"skill","failureAction":[]}
- douyin-digital-human-video-expert -> douyin-transcript-broll-planner：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["口播已有、需要镜头和 Broll 规划"],"branch":"skill","failureAction":[]}
- douyin-digital-human-video-expert -> dynamic-video-craft：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["数字人 A-roll + Remotion B-roll 混合成片；也可只做纯 B-roll 动态视频（产品片 / 解说片 / 单镜头复刻）"],"branch":"skill","failureAction":[]}
- douyin-drama-video-expert -> douyin-microdrama-commerce-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["短剧带货"],"branch":"skill","failureAction":[]}
- douyin-drama-video-expert -> douyin-3d-animation-short-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["3D 世界观剧情短片"],"branch":"skill","failureAction":[]}
- douyin-drama-video-expert -> douyin-pov-short-film-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["第一视角、沉浸体验型短片"],"branch":"skill","failureAction":[]}
- douyin-drama-video-expert -> douyin-chinese-style-short-drama-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["国风、古风、东方叙事短片"],"branch":"skill","failureAction":[]}
- douyin-drama-video-expert -> douyin-micro-expression-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["已确认剧情中的单个人物情绪转折镜头；不是完整短剧"],"branch":"skill","failureAction":[]}
- douyin-drama-video-expert -> douyin-suspense-title-sequence-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["悬疑开场、标题序列、氛围钩子"],"branch":"skill","failureAction":[]}
- douyin-brand-promo-video-expert -> douyin-brand-promo-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["品牌主张、品牌认知片"],"branch":"skill","failureAction":[]}
- douyin-brand-promo-video-expert -> douyin-minimalist-product-ad-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["单产品极简广告"],"branch":"skill","failureAction":[]}
- douyin-brand-promo-video-expert -> douyin-silkscreen-illustration-short-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["装饰插画风、海报感视频"],"branch":"skill","failureAction":[]}
- douyin-brand-promo-video-expert -> douyin-digital-product-promo-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["软件、课程、AI 工具、数字产品宣传"],"branch":"skill","failureAction":[]}
- douyin-brand-promo-video-expert -> douyin-promo-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["通用宣传片、活动传播片"],"branch":"skill","failureAction":[]}
- douyin-brand-promo-video-expert -> douyin-surreal-spot-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["以超现实视觉隐喻表达真实产品卖点"],"branch":"skill","failureAction":[]}
- douyin-explainer-video-expert -> douyin-paper-collage-explainer-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["纸拼贴讲解"],"branch":"skill","failureAction":[]}
- douyin-explainer-video-expert -> douyin-papercraft-stop-motion-explainer-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["纸艺定格讲解"],"branch":"skill","failureAction":[]}
- douyin-explainer-video-expert -> douyin-vox-style-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["数据新闻、议题解释、观点拆解"],"branch":"skill","failureAction":[]}
- douyin-explainer-video-expert -> douyin-line-doodle-explainer-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["流程说明、线条图解"],"branch":"skill","failureAction":[]}
- douyin-explainer-video-expert -> douyin-mg-voiceover-animation-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["MG 配音讲解、信息密度高的视频"],"branch":"skill","failureAction":[]}
- douyin-creative-video-expert -> douyin-handdrawn-live-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["手绘与实拍融合"],"branch":"skill","failureAction":[]}
- douyin-creative-video-expert -> douyin-fpv-tour-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["第一视角空间穿越"],"branch":"skill","failureAction":[]}
- douyin-creative-video-expert -> douyin-live-sketch-motion-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["实景动态显影、描边创意"],"branch":"skill","failureAction":[]}
- douyin-creative-video-expert -> douyin-ip-toy-grid-motion-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["已授权 IP/吉祥物的潮玩六宫格动态海报"],"branch":"skill","failureAction":[]}
- douyin-creative-video-expert -> douyin-music-video-subtitle-video：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["由已确认音乐、节拍与歌词驱动的音乐美学 MV"],"branch":"skill","failureAction":[]}
- douyin-creative-video-expert -> douyin-film-reference-prompt-writer：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["把影视/广告参考转译为有证据边界的视觉与运镜提示"],"branch":"skill","failureAction":[]}
- douyin-strategy-expert -> douyin-content-form-mix-planning：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["规划 5 类内容家族的月度/周度占比"],"branch":"skill","failureAction":[]}
- ft-douyin-cinema-video-expert -> ft-douyin-cinema-video-production：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["按品牌制作偏好选生成应用与风格方向（画幅、文字、音色三项先验 + 五条铁律）"],"branch":"skill","failureAction":[]}
- douyin-topic-expert -> douyin-topic-digital-human-planning：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["需要走数字人口播型选题"],"branch":"skill","failureAction":[]}
- douyin-topic-expert -> douyin-topic-microdrama-planning：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["需要走剧情短片型选题"],"branch":"skill","failureAction":[]}
- douyin-copywriting-expert -> ft-douyin-cinema-creative-brief：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["电影质感创意型创作包"],"branch":"skill","failureAction":[]}
- douyin-topic-expert -> douyin-topic-brand-promo-planning：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["需要走品牌广告型选题"],"branch":"skill","failureAction":[]}
- douyin-topic-expert -> douyin-topic-explainer-planning：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["需要走科普讲解型选题"],"branch":"skill","failureAction":[]}
- douyin-topic-expert -> douyin-topic-creative-planning：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["需要走创意吸睛型选题"],"branch":"skill","failureAction":[]}
- douyin-copywriting-expert -> douyin-digital-human-copywriting：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["数字人口播型创作包"],"branch":"skill","failureAction":[]}
- douyin-copywriting-expert -> douyin-microdrama-script-package：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["剧情短片型创作包"],"branch":"skill","failureAction":[]}
- douyin-copywriting-expert -> douyin-brand-promo-creative-brief：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["品牌广告型创作包"],"branch":"skill","failureAction":[]}
- douyin-topic-expert -> ft-douyin-topic-cinema-planning：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["需要走 电影质感创意型选题"],"branch":"skill","failureAction":[]}
- douyin-copywriting-expert -> douyin-explainer-creative-brief：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["科普讲解型创作包"],"branch":"skill","failureAction":[]}
- douyin-copywriting-expert -> douyin-creative-video-creative-brief：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["创意吸睛型创作包"],"branch":"skill","failureAction":[]}
- douyin-data-review-expert -> douyin-weekly-work-data-fetch：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["拉取最近一周品牌作品信息及数据"],"branch":"skill","failureAction":[]}
- douyin-data-review-expert -> douyin-weekly-review-analysis：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["周度多维复盘"],"branch":"skill","failureAction":[]}
- douyin-data-review-expert -> douyin-weekly-optimization-plan：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["把复盘结论转成下周动作单"],"branch":"skill","failureAction":[]}
- douyin-data-review-expert -> douyin-strategy-optimization-record-manager：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["更新“策略优化记录”，并周期压缩"],"branch":"skill","failureAction":[]}
- douyin-data-review-expert -> douyin-growth-memory-update：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["更新品牌增长长期记忆，沉淀少量高价值规律"],"branch":"skill","failureAction":[]}
- douyin-fullflow-ops-team-lead -> douyin-task-records：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["新任务、阶段交接、暂停/恢复与归档补记"],"branch":"skill","failureAction":[]}
- douyin-fullflow-ops-team-lead -> douyin-version-governance：调用 Skill；条件：{"mode":"expert_team_registry_compiler","when":["专家包变更、不可变快照、任务版本使用和备份"],"branch":"skill","failureAction":[]}
- stage_start -> douyin-fullflow-ops-team-lead：进入主理人；条件：{"mode":"expert_team_registry_compiler","when":["读取团队入口与任务上下文"],"branch":"main","failureAction":[]}
- douyin-fullflow-ops-team-lead -> douyin-strategy-expert：标准起跑；条件：{"mode":"expert_team_registry_compiler","when":["需要先做策略规划"],"branch":"main","failureAction":[]}
- douyin-fullflow-ops-team-lead -> douyin-topic-expert：快速起跑；条件：{"mode":"expert_team_registry_compiler","when":["允许跳过策略直接进入选题"],"branch":"main","failureAction":[]}
- douyin-strategy-expert -> douyin-topic-expert：策略交接；条件：{"mode":"expert_team_registry_compiler","when":["策略结论已确认"],"branch":"main","failureAction":[]}
- douyin-topic-expert -> douyin-copywriting-expert：选题交接；条件：{"mode":"expert_team_registry_compiler","when":["主选题、视频专家与 Skill 已确认"],"branch":"main","failureAction":[]}
- douyin-copywriting-expert -> douyin-digital-human-video-expert：创作交接；条件：{"mode":"expert_team_registry_compiler","when":["创作包已完成并进入视频执行"],"branch":"main","failureAction":[]}
- douyin-digital-human-video-expert -> douyin-data-review-expert：进入复盘；条件：{"mode":"expert_team_registry_compiler","when":["视频执行完成并沉淀结果"],"branch":"main","failureAction":[]}
- douyin-copywriting-expert -> douyin-drama-video-expert：创作交接；条件：{"mode":"expert_team_registry_compiler","when":["创作包已完成并进入视频执行"],"branch":"main","failureAction":[]}
- douyin-drama-video-expert -> douyin-data-review-expert：进入复盘；条件：{"mode":"expert_team_registry_compiler","when":["视频执行完成并沉淀结果"],"branch":"main","failureAction":[]}
- douyin-copywriting-expert -> douyin-brand-promo-video-expert：创作交接；条件：{"mode":"expert_team_registry_compiler","when":["创作包已完成并进入视频执行"],"branch":"main","failureAction":[]}
- douyin-brand-promo-video-expert -> douyin-data-review-expert：进入复盘；条件：{"mode":"expert_team_registry_compiler","when":["视频执行完成并沉淀结果"],"branch":"main","failureAction":[]}
- douyin-copywriting-expert -> douyin-explainer-video-expert：创作交接；条件：{"mode":"expert_team_registry_compiler","when":["创作包已完成并进入视频执行"],"branch":"main","failureAction":[]}
- douyin-explainer-video-expert -> douyin-data-review-expert：进入复盘；条件：{"mode":"expert_team_registry_compiler","when":["视频执行完成并沉淀结果"],"branch":"main","failureAction":[]}
- douyin-copywriting-expert -> douyin-creative-video-expert：创作交接；条件：{"mode":"expert_team_registry_compiler","when":["创作包已完成并进入视频执行"],"branch":"main","failureAction":[]}
- douyin-creative-video-expert -> douyin-data-review-expert：进入复盘；条件：{"mode":"expert_team_registry_compiler","when":["视频执行完成并沉淀结果"],"branch":"main","failureAction":[]}
- douyin-data-review-expert -> douyin-strategy-expert：回流策略；条件：{"mode":"expert_team_registry_compiler","when":["周复盘与优化动作已形成"],"branch":"main","failureAction":[]}

### 确认闸与证据

- confirmationGates: [{"gate":"publish_or_generate","mode":"blocked","reason":"素材复用流程只搜索和记账，不生成、不发布。"}]
- evidenceRules: [{"target":"wf_execution_events.evidenceRefsJson","required":["taskId","stageRunId","materialRefs"],"evidenceKind":"ai_control_center_material_reuse"}]

### 边界

- 本段由 AI 智控中心 Ontology published_contract 派生。
- S3-02Z 当前仅生成专家源同步候选 Diff；真实写回必须经过用户确认、Diff SHA 校验、候选 SHA 校验、写前快照与可写挂载总闸。

### Ontology 启动前读取规则

- 当 WorkBuddy 调用本专家团、专家或 Skill 执行业务任务时，必须先读取 AI 智控中心的正式 Ontology 导航图，再开始执行。
- 第一步：通过 MCP 工具 `get_ai_control_center_published_ontology_contract` 读取 latest `published_contract`，参数必须包含当前 `flowKey`。
  - 推荐参数：`{"flowKey":"ontology_expert_team_expert_team_douyin_fullflow_ops_s302z_2026_10_04_muwry6wi"}`
- 第二步：通过 MCP 工具 `get_ai_control_center_ontology_execution_plan` 读取执行前路线图；如已知用户原始意图、taskId，应一并传入。
- 第三步：按 `executionPlan.steps` 的顺序推进；每个步骤只能调用该节点 `references` 已绑定的专家、Skill、MCP 工具、中台功能、数据对象或资料。
- 第四步：遇到 `confirmationGates` 或节点要求人工确认时，必须暂停并向用户确认，禁止自行越过确认闸。
- 第五步：当 WorkBuddy 已有真实 `taskId` 与 `stageRunId` 时，开工前调用 `record_ai_control_center_ontology_execution_plan_evidence`，并设置 `confirmPreflightOnly=true`；没有真实任务上下文时只读计划，不得伪造证据。
- 第六步：每推进一个节点后，如具备真实任务上下文，调用 `record_ai_control_center_ontology_node_execution_evidence` 记录节点状态，并设置 `confirmControlledExecutionOnly=true`。

### Ontology 禁止绕过规则

- 不得读取 draft、publish-preview 或页面截图作为执行依据；只能使用 latest `published_contract` 与其派生的 execution plan。
- 不得在执行过程中修改 published_contract、专家源 Markdown、Skill 文件或 MCP 配置。
- 不得把本段规则视为真实写回已完成；只有写回确认闸全部通过且用户明确授权后，WorkBuddy 真源才允许更新。
- 不得因为 MCP 工具返回成功就声称业务已执行；工具读取、路线留证、节点执行和业务交付必须分开说明。
