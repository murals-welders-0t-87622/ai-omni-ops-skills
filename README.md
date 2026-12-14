# 品牌增长统一技能库

配合 **AI全域运营中台** 使用，让Codex从老板的业务委托出发，组织品牌、公域、电商、私域、销售和制作工作，并把任务、产物、版本和经营结果保存回中台。

**交流与中台合作：微信 `hbwangxiaodong`。** 本仓公开的是配套运营技能和方法；品牌数据、账号与中台服务需独立配置。

## 第一步：安装和更新整套系统

**Windows 新电脑：**从 [官网下载页](https://17ai.site/downloads/) 获取原生安装包，无需 Docker。按 [Windows 原生安装与安全更新](skills/00-omni-system-setup/references/windows-native.md) 核对发布渠道、适用范围、文件与首装验收。已有实例或仅安装技能时，先按 [现有中台与 AI 客户端接入](skills/00-omni-system-setup/references/deployment-and-agents.md) 识别目标。

用 Codex 打开本公开技能仓库后可说“请读取 `skills/00-omni-system-setup/SKILL.md`，按它安装整套系统”。已发现该技能时，可直接委托安装或更新。Codex 会检查当前版本、操作范围、客户端技能和品牌 MCP。已有安装的原位升级、跨数据来源迁移及第三方业务授权分开核验。

## 结构化分工

|层次|内容|负责什么|
|---|---|---|
|总统筹|brand-omni-growth-expert|把一句业务话交到正确的技能和环节，安排接力，按交付物回读验收；共用运行规则（品牌 MCP、本地建档、保存回读）|
|一级|brand-omni-growth-strategy、brand-topic-library|增长来自哪里、供需三问、从营收倒推有效客资目标、每周客户需求报告、五章增长报告和各板块任务书；选题库从对得上痛点的爆款里定选题卡，营销日历直接取用|
|12 个经营板块|抖音／视频号、小红书、公众号、GEO、评论获客、平台获客、腾讯广告、巨量广告、达人合作、AI 销售、私域运营、淘宝／天猫|每个板块的主文件是一条完整业务流程，具体工艺在板块 references 里按环节读取|
|公共支撑|00-omni-system-setup、omni-business-context、omni-growth-review、omni-growth-learning、omni-skill-maintenance|安装更新、品牌资料、全局复盘、持续学习、技能维护|

所有获客板块的终点是**有效客资**：带着真实需求来、有可能成交的人。目标从营收倒推，复盘先看目标进度再按链路找卡点。业务主线保持 **生意模式→战略→策略→执行→数据反馈**。

详见 [架构](docs/ARCHITECTURE.md)、[业务路由](skills/brand-omni-growth-expert/references/business-routing.md)、[全部 20 项](registry/skills.json)、[技能节点编号](docs/SKILL-NODES.md)、[来源导航](skills/brand-omni-growth-expert/references/package-index.md)。

## 新电脑安装

准备Codex、Git、Python 3.10+，克隆本公开仓后让Codex执行安装：

```text
git clone https://github.com/murals-welders-0t-87622/ai-omni-ops-skills.git
cd ai-omni-ops-skills
python scripts/validate.py
python scripts/manage.py install --dry-run
python scripts/manage.py install
python scripts/manage.py doctor
```

也可以对Codex说：**“按照这个仓库的AGENTS和README，安装整套品牌增长技能，检查结果；连接器缺什么单独告诉我。”**

Codex 在品牌业务目录使用配套技能时，安装和 doctor 均传入同一个 --workspace "实际品牌工作区"。安装器检查或更新该目录的 AGENTS.md 受管段，保留用户自己的规则。新会话用一句品牌业务委托验证路由。

默认19项安装到用户的 `~/.agents/skills`。旧电脑已在 `~/.codex/skills` 使用同名技能时显式指定 `--target` 选择原目录，避免重复。只装总统筹/资料/复盘/维护可用 `--profile core`；单项 `--skill youzan-private-operations` 会补齐依赖。

已有同名未托管文件会阻止覆盖；审查后才用 `--adopt-existing` 纳管并备份。受管技能按上次发布基准、本地和新版本逐文件比较：仅一方修改或双方相同的内容可安全合并，双方同时修改同一文件则保留本地并停止，让 Codex 比较、人工审读后处理；这不是自动理解语义的行级合并。本地新增技能不受影响。克隆本身不会执行安装。当前会话未发现新技能时开启新对话或重载客户端；安装和原生加载须分别核验。

在用户实际开展品牌业务的工作区，Codex 可执行 `python skills/00-omni-system-setup/scripts/configure-workspace.py <业务工作区>`，仅追加技能路由指引并保留原 AGENTS.md；已有标记时不自动覆盖。工作区不明确时先定位实际项目，不修改无关目录。是否自动选择技能及各阶段结果仍需真实业务验证。

中台MCP与所需有赞、3Chat、千问、豆包、生成或分发服务按本品牌独立连接，凭据不进Git。按 [连接说明](docs/CONNECTIONS.md) 和 [依赖清单](registry/external-dependencies.json) 核实真实工具，缺失能力不能靠技能文字补成已可用。安装位置与发现机制参见 [OpenAI官方技能文档](https://learn.chatgpt.com/docs/build-skills)。

## 怎么使用

每次品牌业务任务先按[品牌业务本地建档标准](skills/brand-omni-growth-expert/references/local-archive-standard.md)确定品牌和板块目录；内容作品按日期与作品分别归档。首次进入已确认的业务工作区时，总统筹先执行 brand_workspace.py ensure，建立「品牌名品牌工作空间」，之后每次复用并补齐。三个内容平台直接放在「公域获客」下。可以逐级上传、从任务留存经验、按原文查证，并由[品牌资料技能](skills/omni-business-context/references/brand-knowledge.md)管理。已有文件保留，具体作品仍按任务建档。

直接说业务需求：“给这个品牌安排本周增长重点”“按今天选题做条视频先给我看”“本周私域先做什么”“复盘为什么转化下降”“继续昨天那项工作”。

总统筹先读有效品牌上下文，按环节调用领域方法；已经确认的专项成果可接着做。用户不用提供工具路径或参数。没有真实外部调用，不声称已调用某个专家；不强制启动多个Agent。

## 从经营反馈主动学习

执行品牌任务时，`omni-growth-learning` 根据实际数据或用户反馈发现问题，查找可用资源并提出多种解释；准备可验证的优化候选，用户选择后才推进实验和实际改变。实验结果先归本品牌，跨场景方法交维护技能整理到相应领域。每周汇报属于技能内的可用工作方式，不代表已设置定时任务或后台监控。

## 持续学习和优化

**WorkBuddy、GitHub、用户反馈及新资料是持续改进来源。** 运行出现缺口先查本库；需要补方法时搜索可用专业技能和官方/原作者项目，核读版本/文档/代码，分类写进对应领域，做必要验证后同步本仓。品牌事实留品牌中台，通用工艺和可靠性留技能库。

主框架、总职责和业务阶段受架构锁约束；需要改变时先向用户展示差异并确认，不能为了吸收新方法自行重构。此机制在执行委托时生效，不创建后台监控或定时任务。详见 [持续学习机制](docs/CONTINUOUS-LEARNING.md) 与 [维护技能](skills/omni-skill-maintenance/SKILL.md)。

本次视频教程补入按用途选视觉/绘制/引擎、Remotion与真实/生成媒体混合、统一声画时钟、稳定随机/投影、字体/解码/短段性能及Windows恢复。现有Remotion方法继续保留；新路线按验证状态使用，未把阅读教程当作全部成片已实测。 后续已真实完成白板、动态数据、3D概念商品和国风水墨四种工艺练习；具体已验/未验及可复用纠错见 [真实出样方法](skills/douyin-operations/references/03-创作/数字人与动态视频/dynamic-video-craft/references/sample-validation.md)，不外推其他路线或经营效果。见 [来源采用记录](registry/learning-sources.json)。

[OpenMotion/Lemo风格与模板使用](skills/douyin-operations/references/03-创作/数字人与动态视频/dynamic-video-craft/references/template-sources.md)：2026-12-05 起外部模板来源改为开源的 OpenMotion。它的 300 多份 Motion.md 大多是第三方品牌宣传片的拆解说明（286 份），真正带源码、可商用的模板 12 个；[中文索引](skills/douyin-operations/references/03-创作/数字人与动态视频/dynamic-video-craft/references/openmotion-template-index.md)按用途、画幅、时长、节奏和许可列出，“仅参考”条目只学结构不拿素材。本库只读了原仓，没有运行或渲染。Lemo风格索引和纸雕科普方法保留，已经真实制作原创纸雕样片。

## 更新、验证与回退

```text
git pull --ff-only
python scripts/validate.py
python scripts/manage.py install --dry-run
python scripts/manage.py install
python scripts/manage.py doctor
python scripts/manage.py rollback --transaction <安装回执中的transaction>
```

回退检查安装后的本地修改，保存旧文件和回退后文件。中断先看目标目录 `.omni-skills-backups/<transaction>/transaction.json`，恢复文件不重放业务动作。贡献/维护先读AGENTS，更新方法版本、来源、CHANGELOG和发布清单再正常提交，不force。

## 公开范围

本版完整提供19项通用技能、自有工程/模板和专业方法；来源目录是导航，**不包含旧版私有原文全集、真实品牌项目、客户资料或凭据；数字人口播工艺按用户指定包含随包的上游资料与代码**。旧完整私有历史另行保留。需要专有资料时从用户已授权WorkBuddy/中台或可访问原项目读取，拿不到就明确缺项，不能声称目录卡就是专家全文。

第三方代码、样片、字体、音乐、人物、数据与云服务各自核使用条件；本仓公开可访问不替代第三方授权，也不承诺经营效果。详见 [公开范围与来源](docs/PUBLIC-DISTRIBUTION.md) 和 [验收边界](docs/VALIDATION.md)。曾克隆旧私有版的电脑应保留旧目录另克隆新版，避免把旧完整历史推到公开仓。

OpenMotion 模板与 Motion.md 索引已更新至视频技能目录；OpenMotion 是可选工具，不默认连接它的云端服务，目录不代表模板已安装或可商用。

2.7.0：抖音／视频号“创作二”的数字人视频与动态视频通用工艺合并为「数字人+动态视频」一类，下设 [数字人+动态视频](skills/douyin-operations/references/03-创作/数字人与动态视频/douyin-dh-dynamic-video/正文.md) 与 [动态视频](skills/douyin-operations/references/03-创作/数字人与动态视频/dynamic-video-craft/正文.md) 两项，补入 video-shotcraft（Apache-2.0）124 张镜头卡的中文菜单、审美准则、节奏与声音、成片终检和导出规格。

2.8.0：抖音／视频号的策略、选题、复盘重排。策略分为目标与排兵布阵、[营销策划方案](skills/douyin-operations/references/01-策略/营销策划方案/douyin-marketing-plan/正文.md)（十四章）、[七日营销日历](skills/douyin-operations/references/01-策略/营销日历/douyin-calendar-7day/正文.md)；选题按五类内容任务 × 呈现形式组织；复盘后跑赢的作品进中台「案例库」（[案例入选与案例写作](skills/douyin-operations/references/05-数据复盘/资产沉淀/douyin-case-library/正文.md)），证据进全品牌共用的「品牌素材库」（[品牌素材库更新](skills/douyin-operations/references/05-数据复盘/资产沉淀/douyin-brand-material-library/正文.md)）。课程原文抽取已删除，只保留本库自己的提炼。

2.9.0：抖音／视频号支持“实拍+AI剪辑”。品牌在中台设置 AI 与实拍的比例、是否用剪辑工作台精剪（默认全部 AI、不精剪），策略和[七日营销日历](skills/douyin-operations/references/01-策略/营销日历/douyin-calendar-7day/正文.md)给每条标制作路线和精剪；选题五类内容下各加「实拍+AI剪辑」；创作二新增[实拍+AI剪辑](skills/douyin-operations/references/03-创作/实拍+AI剪辑/目录.md)（拍摄脚本与手机拍摄指导、素材选段、画布 AI 剪辑）、[剪辑工作台精剪](skills/douyin-operations/references/03-创作/剪辑工作台精剪/目录.md)（可选组件，经品牌 MCP 操作）和[素材采集](skills/douyin-operations/references/03-创作/素材采集/目录.md)（只用有许可、可商用的网络素材）。画布能独立做完每条视频，工作台只做精剪。

2.16.1：配合系统 1.0.98，写明图片五类来源与 upload_image_material、文案查原单、公众号条目发文账号、本期目标分平台、GEO 日历默认排下一期。

2.16.0：全局概览增长公式的五个输入（每月想多赚、平均客单价、咨询成交率、播放转有效客资率、单条播放中位）改由 Agent 按报告和方案给建议值、写依据、对照发布节奏做产能检查，经营者确认后生效；公众号、GEO、小红书按一轮真实推广的反馈补规则（任务书指定的节奏优先于默认比例、陈述式承接、攻坚问题的例外与验证、“可见”只算页面文字、小众赛道的需求信号、素材状态对照、界面截图要打码）。

2.15.0：品牌增长新增“赛道调研与痛点地图”——写增长报告前，先听完经营者对客户和痛点层的判断，按“人群 × 痛点层”定搜索词（不按产品功能定），采集搜索、推荐词、评论和对标作品，交经营者校准痛点地图、爆款证据、替代方案扫描、差异化与证据缺口，再入客户需求库和专业知识库；抖音爆款证据表补采集参数与已知缺口。

2.14.1：配合系统 1.0.96，补“技能以品牌 MCP 为准”和“AI 助手技能同步”。

2.14.0：配合系统 1.0.94。GEO 获客按店主要求重写：新增 GEO 第一性原理（AI 回答问题的五步与七条原理、各 AI 平台差异）、复用品牌增长报告与抖音／视频号方案、竞品信源拆解、问题筛选与 AI 检索词、GEO 知识库（品牌事实、标准问答、问题词库、证据与引用源）、十四章优化方案、GEO 七日营销日历（自媒体＋第三方媒体，报价对照店主设定的每周预算，下单仍由店主逐单确认）和每周循环、效果与 ROI；参考店主提供的 11 篇公开文章，只取方法。抖音／视频号按画布优先路线：日历内容从日历建画布、在画布里出片、按画布节点登记作品，缺封面、标题或正文算没交付。

2.13.0：配合系统 1.0.93。作品页每条作品只有一个“发布到平台”，内置发布器把内容填好、停在每个平台自己的最后一步由人点：视频可发抖音、视频号、小红书、快手、B站、百家号、微博、知乎视频、大鱼号、支付宝生活号、虎扑；图文可发小红书、抖音图文、快手图文；长文章可发知乎文章、大鱼号文章、雪球；公众号仍是推草稿箱，缺的账号、封面和评论设置在同一弹窗里补齐，成功只表示“已存入草稿箱（还未公开）”。发布权限按形式分：视频用抖音权限、图文用小红书权限、长文章用公众号权限。TikTok、YouTube、Facebook、Instagram 仍只能手动发。各平台选择器来自开源的 dreammis/social-auto-upload（MIT），只核对过源码，没有在每个真实站点跑通，第一次发某个平台要请用户核对。

2.12.0：配合系统 1.0.92。小红书只做图文笔记（视频笔记删除），每篇笔记的封面和配图按营销日历里选好的参考图（内置配图模板或对标爆款图）在小红书画布里生成，画布保存即进「作品 · 图文」，内置发布器把图文填好停在“发布”按钮；图片只来自生图和实拍（中台图文卡片模板下线）；营销日历七天一期、一期一份；作品分视频、图文、长文章三种形式，公众号排版文章和 GEO 自媒体文章自动进「作品 · 长文章」；每日热点一次出 AI 热点、全网热点两份榜。

2.11.0：小红书运营按抖音／视频号的结构重排（策略十四章方案、爆款笔记证据表、七日日历，选题五类 × 20 种笔记形式，创作分笔记文案与图片、视频笔记，必读内容自足）；GEO 获客重建为八个环节（统筹、诊断、关键词与问题词库、知识库、优化方案、内容生产、投放与发布、复盘监测），AI 回答必须真实抓取，未测写“未测”。

2.10.0：抖音／视频号策划改为“先看市场投票”。写方案和排日历前先做[爆款证据表](skills/douyin-operations/references/01-策略/营销策划方案/爆款证据表与数据投票.md)：按搜索词算点赞、收藏、转发中位数，找出被数据奖励的机制（低粉爆款最可信）、避开常见陷阱；证据优先级是爆款作品数据 ＞ 品牌增长第一性原理链 ＞ 获客方法论 ＞ 评论原话（只作佐证，过了样本门槛才能单独立题）。日历每一条都写爆款证据、第一性原理连接和证据分，证据不足的题不排；交付前按“脱离实际的十个信号”自查。选题专业型新增[逐镜复刻](skills/douyin-operations/references/02-选题/专业型/逐镜复刻.md)（靠人设火的原作不复刻）；[品牌增长第一性原理](skills/brand-omni-growth-strategy/references/品牌增长第一性原理.md)新增交给各板块的七格“第一性原理链”。
