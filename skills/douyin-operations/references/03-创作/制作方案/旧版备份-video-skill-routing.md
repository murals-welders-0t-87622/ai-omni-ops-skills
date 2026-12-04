# 视频技能路由表（video-skill-routing）

> 本文件是 `ft-douyin-fullflow-ops` 视频层的单一真源。
> 只回答三件事：
> 1. 现在有哪些视频专家；
> 2. 每个专家下面有哪些 Skill；
> 3. 什么业务场景该走哪个专家和 Skill。
>
> 选中视频 Skill 后，直接读取该 Skill 根部唯一的 `SKILL.md`。只有当主流程走到明确标注的制作阶段时，才按该文件提示读取本技能 `references/` 下的专项规则。

## 一、视频层现行结构

当前视频层分为 6 个专家域：

1. `ft-douyin-digital-human-video-expert`
2. `ft-douyin-drama-video-expert`
3. `ft-douyin-brand-promo-video-expert`
4. `ft-douyin-explainer-video-expert`
5. `ft-douyin-creative-video-expert`
6. `ft-douyin-cinema-video-expert`

## 二、专家层职责边界

| 专家 | 负责什么 | 典型业务目标 | 不负责什么 |
|---|---|---|---|
| `ft-douyin-digital-human-video-expert` | 数字人口播、ABroll、口播 Broll 规划 | 教育、解释、信任建立、稳定日更 | 剧情冲突型、强广告片、实验性创意片 |
| `ft-douyin-drama-video-expert` | 短剧、第一视角、3D 剧情、国风剧情 | 强停留、情绪卷入、带货转化 | 标准数字人口播与纯品牌广告片 |
| `ft-douyin-brand-promo-video-expert` | 品牌广告、产品广告、数字产品宣传片 | 品牌势能、卖点表达、活动传播、销售转化 | 纯知识讲解和剧情短剧 |
| `ft-douyin-explainer-video-expert` | 图解、拼贴、定格、MG、Vox 风格 | 讲清机制、科普、干货、数据解释 | 纯剧情转化和高实验创意片 |
| `ft-douyin-creative-video-expert` | 手绘融合、FPV、动态显影等高概念创意 | 抓眼、点赞、记忆点、品牌新鲜感 | 需要强事实讲解的标准内容 |
| `ft-douyin-cinema-video-expert` | **外部视频平台 165 技能**：影师级美学、AI 短剧、热门创意玩法、视频拉片复刻、商业广告短片、动漫化、音乐 MV | 品牌势能、破圈传播、转发欲、高质感记忆点 | 画面内需要中文信息的内容、真人出镜口播、逐帧精控需求、纪实类内容、低成本日更 |

### 2.1 影质（外部视频平台）与其他视频专家的关键差异

| 维度 | 其他 5 位 | 影质 |
|---|---|---|
| 生产方式 | 本地 Skill + Remotion / RunningHub 逐镜控制 | 外部视频平台成品级技能一站式出片 |
| 可控性 | 高（逐帧可调、可迭代） | 中（提示词驱动，风格由技能定） |
| 质感上限 | 中 | **高**（电影级光影、真实材质、空间纵深） |
| 画面内中文 | 完全可控、像素级清晰 | **不可用**（逐帧幻觉成乱码） |
| 画幅 | 默认竖屏优先 | **允许横屏 16:9 直接出片**（全库仅 17 条支持竖屏） |
| 成本 | 无外部额度 | 消耗平台额度，不适合日更打底 |

### 2.2 三组重叠场景的选择题

| 场景 | 选影质 | 选本地专家 |
|---|---|---|
| 剧情短片 | 一站式快出、电影质感、可接受横屏 | **叙镜**：逐镜精控、要竖屏、复用本地资产 |
| 创意视频 | 外部视频平台 现成风格上限高 | **灵场**：手绘/FPV/显影本地可控 |
| 品牌产品片 | 气质导向，靠视觉建调性 | **岚序**：卖点导向，讲清参数价值 |

**同一条任务只选一个主视频专家，不并行混用。**

## 三、技能路由矩阵

| Skill ID | 归属专家 | 适用场景 | 优先目标 | 主要产物 / 前置要求 |
|---|---|---|---|---|
| `ft-douyin-dh-landscape-html-video` | 数字人 | 互联网产品、付费产品、事件解读 | 稳定日更、教育 | `DESIGN.md` / `STORYBOARD.md` / `demo.html` + 横屏成片 |
| `ft-douyin-dh-landscape-remotion-video` | 数字人 | 横屏高质量口播、复杂讲解、评测、证据截图巡游 | 质感、留存、信息密度 | 已确认口播创作包 + 证据规划；先生成并确认三件套，再制作 Remotion 横屏成片 |
| `ft-douyin-dh-vertical-abroll-video` | 数字人 | 科普、案例拆解、教程、干货 | 结构化表达、留存 | `DESIGN.md` / `STORYBOARD.md` / `demo.html` + 竖屏成片 |
| `ft-douyin-transcript-broll-planner` | 数字人 | 口播文案已有、需要镜头和 Broll 规划 | 降低生产摩擦 | Broll 规划、素材清单、镜头说明 |
| `dynamic-video-craft` | 数字人 | 数字人 A-roll + Remotion B-roll 混合成片；也支持纯 B-roll 动态视频（产品片 / 解说片 / 单镜头复刻） | 质感、动态强度、一套工程覆盖两种形态 | 已确认口播创作包 + 证据规划；数字人路线另需透明背景人物图与配音；先生成并确认三件套，再制作成片 |
| `ft-douyin-microdrama-commerce-video` | 剧情短片 | 短剧带货 | 停留 + 转化 | 短剧脚本、分镜提示词、真实产品图 |
| `ft-douyin-3d-animation-short-video` | 剧情短片 | 抽象概念剧情化、品牌设定世界观 | 吸睛、差异化 | 3D 分镜表、镜头表、模型与风格约束 |
| `ft-douyin-pov-short-film-video` | 剧情短片 | 第一视角代入、体验流 | 沉浸、点赞、评论 | POV 脚本、路径动作、视角纪律 |
| `ft-douyin-chinese-style-short-drama-video` | 剧情短片 | 国风、古风、东方叙事 | 风格化停留、文化感 | 人物设定、东方美术规则、剧情脚本 |
| `ft-douyin-micro-expression-video` | 剧情短片 | 人物特写、情绪转折、细腻表演 | 情绪卷入 | 人物授权/虚构设定、情绪曲线、特写分镜 |
| `ft-douyin-suspense-title-sequence-video` | 剧情短片 | 悬疑开场、标题序列、氛围钩子 | 前 3 秒停留 | 钩子、标题文案、声音与风险约束 |
| `ft-douyin-brand-promo-video` | 品牌广告 | 品牌认知、品牌主张、品牌气质传播 | 品牌势能 | 品牌主张、情绪板、镜头语言 |
| `ft-douyin-minimalist-product-ad-video` | 品牌广告 | 单产品、单卖点、高级感产品广告 | 卖点聚焦、转化 | 产品图、关键卖点、极简镜头节奏 |
| `ft-douyin-silkscreen-illustration-short-video` | 品牌广告 | 插画风、装饰风、海报感视频 | 风格记忆点 | 插画元素、丝印配色、版式节奏 |
| `ft-douyin-digital-product-promo-video` | 品牌广告 | 软件、SaaS、课程、数字工具 | 讲价值、讲场景、促转化 | 界面清单、用户路径、卖点层级 |
| `ft-douyin-promo-video` | 品牌广告 | 通用宣传视频、活动传播片 | 曝光、传播、活动承接 | 主题、卖点、镜头节奏、CTA |
| `ft-douyin-surreal-spot-video` | 品牌广告 | 超现实产品隐喻、新品强记忆点广告 | 品牌记忆、互动 | 产品真图、创意隐喻、合规边界 |
| `ft-douyin-paper-collage-explainer-video` | 科普讲解 | 纸拼贴讲解、知识拆解 | 易懂、记忆 | 讲解结构、拼贴元素、旁白 |
| `ft-douyin-papercraft-stop-motion-explainer-video` | 科普讲解 | 纸艺定格、逐步拆解 | 节奏感、解释性 | 定格镜头表、纸艺元素、镜头顺序 |
| `ft-douyin-vox-style-video` | 科普讲解 | 数据新闻、观点拆解、议题解释 | 留存、转发 | 论点结构、地图/图表/字幕层 |
| `ft-douyin-line-doodle-explainer-video` | 科普讲解 | 线条图解、流程解释 | 易懂、低成本高信息密度 | 线条元素、关系图、步骤图 |
| `ft-douyin-mg-voiceover-animation-video` | 科普讲解 | MG 口播动画、图文配音讲解 | 高信息密度 | 旁白、动效规则、图表/字幕脚本 |
| `ft-douyin-handdrawn-live-video` | 创意 | 手绘与实拍融合 | 抓眼、记忆点 | 实拍基底、手绘叠加规则 |
| `ft-douyin-fpv-tour-video` | 创意 | 第一视角穿越、空间游走 | 新鲜感、停留 | 路线、场景点位、速度控制 |
| `ft-douyin-live-sketch-motion-video` | 创意 | 实景动态手绘显影 | 风格化传播 | 关键帧、描边逻辑、显影顺序 |
| `ft-douyin-ip-toy-grid-motion-video` | 创意 | IP 玩具、角色集合、宫格动态陈列 | IP 记忆、周边展示 | 授权 IP 图、格局、材质与动效 |
| `ft-douyin-music-video-subtitle-video` | 创意 | 音乐节拍、歌词/字幕动效 | 情绪、互动、完播 | 已授权音频/文本、节拍与字幕规则 |
| `ft-douyin-film-reference-prompt-writer` | 创意（辅助） | 拆解影视/广告视觉参考 | 提升主 Skill 的视觉一致性 | 参考来源、可借鉴范围；不单独成片 |
| `external-video` | 剧情短片 / 品牌广告 / 创意（跨域共享） | 剧本→分镜→成片一体的 AI 生成链路：短剧、漫剧、微电影、商品 TVC、概念广告、超现实镜头、无实拍素材的场景重建 | 出片速度、镜头想象力、无实拍条件下的画面供给 | 创作目标、时长、画幅、参考风格、已有素材；项目制运行，需人工评审确认点 |
| `ft-douyin-cinema-video-production` | 外部视频平台（主生产） | 外部视频平台 165 技能选型与 MCP 调用主入口；三层选型（Priority 卡→分类地图→明细矩阵）+ 决策树 + 五条铁律 | 正确选型、合规调用、额度管理 | 创作包、画幅/时长/风格需求；详见 `skills/ft-douyin-cinema-video-production/SKILL.md` |
| `ft-douyin-cinema-creative-brief` | 外部视频平台（预生产辅助） | 外部视频平台 影师级创作简报：视觉方向、品牌融入镜头、画幅时长与音频方案 | 交付给影质执行的标准化输入 | 由创作专家输出，影质签收并确认；不单独成片 |

### 备注：外部视频平台 的跨域定位与硬边界

`external-video` 是 Connector 级共享 Skill（`~/.workbuddy/connectors/skills/connector-external-video`），不隶属单一专家，剧情、品牌广告、创意三域均可调用，科普域仅可用于取概念镜头素材。

**它解决的问题**：本地无实拍素材、无演员、无场地时，仍要出剧情片 / TVC / 概念广告。传统链路此时会卡死在素材缺口上。

**它不能碰的三件事**（与 RunningHub H3 同源约束）：

1. **不得承载画面内的精确数值与参数** —— 外部视频平台 是概率生成，同 prompt 两次结果不同，会改写画面里的数字。凡是 ROI 算账、机型参数、价格对照，一律走 Remotion 确定性路线（见 `ft-douyin-line-doodle-explainer-video` 第 7 节 A 路线）。
2. **不得生成数字人对口型** —— 数字人说话唯一通道是 LTX2.3（2026-09-04 东哥定版铁律），外部视频平台 不在授权通道内。
3. **不得虚构真实产品外观** —— 有真机图时必须以真机为准，外部视频平台 只做场景、氛围、情绪镜头，产品主体镜头走实拍或真图驱动。

**与既有路线的分工**：

| 需求 | 走谁 | 理由 |
|---|---|---|
| 画面里有数字要算给观众看 | Remotion | 确定性，同代码必同帧 |
| 人物开口说话 | LTX2.3 | 团队定版唯一通道 |
| 有真机、有场地、能拍 | 实拍 | 可信度不可替代 |
| 无素材要出剧情 / TVC / 概念镜头 | **外部视频平台** | 项目制编排，从剧本到成片一体 |
| 单镜头首帧生视频、空镜补充 | RunningHub | 已有链路，单镜头成本更低 |

**项目纪律**：同一条视频始终复用同一个 外部视频平台 项目，不因生成慢或会话中断而重建；遇到评审点必须停下等东哥确认，不代批；交付时原样输出 外部视频平台 返回的项目链接，不改写 URL。

### 备注：横屏 Remotion 数字人链路的两个 Skill 如何择一

数字人家族里 `ft-douyin-dh-landscape-remotion-video` 与 `dynamic-video-craft` 都做「数字人 A-roll + Remotion B-roll」横屏成片。**同一条任务只能选一个，不并行。**

| 维度 | `ft-douyin-dh-landscape-remotion-video` | `dynamic-video-craft` |
|---|---|---|
| 位置 | 本插件 `skills/` 内 | 用户级 `~/.workbuddy/skills/dynamic-video-craft/` |
| B-roll 实现 | 78 张 talkcraft 卡片源码，逐镜标注卡片动效 ID，必须照抄 `template/cards/<slug>.tsx` | 原创 Remotion 工程骨架 + shotcraft/talkcraft 镜头词汇索引，按镜头语义自写场景组件 |
| 适合 | 需要卡片级精确复刻、证据截图巡游、高信息密度评测 | 需要一套工程同时覆盖数字人片与纯 B-roll 片、镜头结构较自由、产品页面 2.5D 运镜 |
| 额外能力 | 卡片索引与校验脚本 | 同一技能可退化为纯 B-roll 动态视频，`video.json` 去掉 `host` 即可 |

选型口径：

1. 上游选题层或创作层已点名某一个，就按点名执行，不擅自换。
2. 自动化流程或用户未点名时，抖音日更数字人横屏链路默认走 `dynamic-video-craft`。
3. 明确要求「按卡名复刻」「证据长页巡游」「78 卡体系」时走 `ft-douyin-dh-landscape-remotion-video`。
4. 两者的三件套确认闸、图像与视频接口约束完全一致，不因换 Skill 而放松。

## 四、行业到视频专家的优先关系

| 行业 / 业务 | 优先专家 | 典型次选 |
|---|---|---|
| 互联网产品 / SaaS / AI 工具 / 课程 | 数字人、品牌广告、科普讲解 | 创意 |
| 实体商家 / 家居日用 / 家清 / 快消 | 剧情短片、品牌广告 | 创意 |
| 本地生活 / 门店活动 | 剧情短片、品牌广告、创意 | 数字人 |
| 强监管行业 | 数字人、科普讲解 | 品牌广告（需更克制） |
| 品牌升级 / 新品发布 | 品牌广告、创意 | 数字人 |

## 五、路由铁律

1. 先判断业务目标，再判断视频专家
2. 同一条任务只选一个主视频专家，避免并行混用
3. 所有成片 Skill 均强制要求 `DESIGN.md / STORYBOARD.md / demo.html`，并在三件套确认后才生成；视觉参考和 B-roll 规划是辅助 Skill，不单独成片
4. `ft-douyin-dh-landscape-remotion-video` 的完整输入、三件套时序、生产工程和验收规则以 `remotion-landscape-production-contract.md` 为准；必须明确 A-roll 是否透明背景全高主持人、缩位让台主持人或纯 B-roll 段
5. `dynamic-video-craft` 走同一份 `remotion-landscape-production-contract.md` 的上游输入与三件套时序；其工程内部规范以该 Skill 自带的 `references/digital-human-aroll.md` 为准，`video.json` 的 `host` 字段必填 `EDGE / CHIP / HIDDEN` 逐镜形态
6. 剧情类技能必须坚持真实产品图、人物一致性和证据位逻辑
7. 品牌广告、科普讲解、创意视频默认优先走 RunningHub，不要退回"大一统视频专家"
8. **凡视频呈现形式是短剧/剧情类（短剧带货、漫剧、3D 剧情、POV 剧情、国风剧情、悬疑开场、微表情剧情、反转类、情感共鸣类），剧本必须先由创作层的 `ft-douyin-microdrama-screenwriting` 产出并过东哥确认闸**，视频层才准接手。判据：片子里有人物在跟另一个人较劲 → 走编剧技能；纯口播/纯讲解/无人物冲突的产品展示 → 不走。视频层不得"边写剧本边出片"

## 六、接口映射总原则

### 图像

- 优先先检查多元探索平台运行时是否可用
- 需要插画、概念图、辅助画面时，优先 `gpt-image-2.0`

### 视频

- 默认通过 `manage_douyin_video_production`
- `section=runninghub`
- 重点使用：
  - `MiniMax H3`
  - `Seedance 2.0`

## 七、扩展规则

后续再新增视频能力时，按这个顺序扩展：

1. 先判断应归属哪个视频专家
2. 新增对应本地 Skill 文档
3. 把路由补进本文件
4. 不把 Skill 细节倒灌回主理人和上游专家文档
