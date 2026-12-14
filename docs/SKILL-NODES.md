# 技能节点编号说明

给中台“知识库里的技能目录”（Codex 任务 T5）用。节点表由维护方生成，生成脚本不在本公开仓；节点文件改动后重算对应节点的 `sha256`。

## 文件

| 文件 | 内容 |
|---|---|
| `skill-nodes.json` | 全部节点：编号、层级（一级到六级）、上级、标题、类型、路径、版本、摘要、内容摘要值 sha256 |
| `node-mapping-1.13.9.json` | 正式库 1.13.9 的 26 个技能入口各去了哪些新节点 |
| `node-mapping-<版本>.json` | 该版本到下一版本的旧编号 → 新编号对照与新增节点 |

## 编号规则

- 技能：技能文件夹名，例如 `douyin-operations`。
- 环节：`技能/环节文件夹`，例如 `douyin-operations/01-策略`、`douyin-operations/03-创作/数字人与动态视频`。
- 工艺：`技能/工艺编号`，工艺编号取自环节目录表里的“编号”列；没有编号的，用 `技能/相对路径（去掉 .md）`。
- 编号一经发布不再改变。以后改名、移动、合并节点，发布包里带一张新的“旧编号 → 新编号”对照表；找不到去处的品牌改动放进“待归位”，不删除。
- `sha256` 用来判断“官方改了这个节点”：同一编号的摘要值变了，就是官方更新了它，品牌对它有“改写”时提示复核。

## 数量

2.21.0 共 584 个节点（2.20.0 为 582 个），六级 381 个。新增 `brand-topic-library/内容框架与痛点映射`、`brand-topic-library/发布数据预测`（上级 `nav-topic-methods`），对照见 `node-mapping-2.20.0.json`。

2.20.0 共 582 个节点（2.19.0 为 571 个）：三级 17、四级 58、五级 122、六级 379。新增 `brand-omni-growth-strategy/客户需求报告`（上级 `nav-brand-methods`）和选题库技能 `brand-topic-library`（三级，上级 `nav-brand-operations`）及其环节 `brand-topic-library/00-选题库`、分类 `nav-topic-methods`、七个六级方法节点；不删除、不改编号，对照见 `node-mapping-2.19.0.json`。

2.15.0 共 571 个节点（2.14.0 为 570 个），六级 371 个，其余层级不变。2.15.0 只新增 `brand-omni-growth-strategy/赛道调研与痛点地图`（上级 `nav-brand-methods`），不删除、不改编号，对照见 `node-mapping-2.14.1.json`。

2.14.0 共 570 个节点（2.13.0 为 559 个）：

| 层级 | 含义 | 节点数 |
|---|---|---|
| 一级 | 品牌增长（总根） | 1 |
| 二级 | 经营统筹、公域获客、私域复购、电商板块、系统与支持 | 5 |
| 三级 | 各技能（统筹、12 个经营板块、公共支撑） | 16 |
| 四级 | 板块内的环节（统筹、策略、选题、创作、发布承接、复盘等） | 57 |
| 五级 | 环节下的分类或子环节 | 121 |
| 六级 | 工艺、方法资料和原专家规程 | 370 |

2.14.0 GEO 获客只新增、不删除、不改编号（新增清单见 `node-mapping-2.13.0.json`）；环节 `geo-growth-operations/04-优化方案` 改标题为「优化方案与营销日历环节」、`geo-growth-operations/07-复盘与监测` 改为「复盘与每周循环环节」，编号不变：

| 上级 | 新节点 |
|---|---|
| `geo-growth-operations/00-统筹/通用方法` | `…/00-统筹/GEO第一性原理`、`…/00-统筹/复用品牌增长与内容获客` |
| `geo-growth-operations/01-诊断/数字资产诊断` | `…/数字资产诊断/竞品信源拆解` |
| `geo-growth-operations/02-关键词与问题词库/问题词库` | `…/问题词库/问题筛选与AI检索词` |
| `geo-growth-operations/03-知识库搭建/知识库` | `…/知识库/GEO知识库写入与维护` |
| `geo-growth-operations/04-优化方案` | `geo-growth-operations/04-优化方案/营销日历`（五级），其下 `…/营销日历/GEO七日营销日历`、`…/营销日历/第三方媒体预算与下单` |
| `geo-growth-operations/05-内容生产/共用写作规范` | `…/共用写作规范/高引结构拆解与平台适配` |
| `geo-growth-operations/07-复盘与监测/复测与监测` | `…/复测与监测/GEO每周循环`、`…/复测与监测/效果分层与ROI核算` |

问题词库的 P0/P1/P2 改为攻坚／值守／观察／放弃，旧记录里的 P0/P1/P2 继续有效。抖音／视频号按 1.0.94 画布优先路线改正文，不增删节点。

2.13.0 按系统 1.0.93 只改正文和摘要，不新增、不删除、不改编号：内置发布器接上全部推送平台，作品页每条作品只有一个“发布到平台”，都停在平台最后一步由人点；公众号仍推草稿箱；发布权限按形式分（视频抖音、图文小红书、长文章公众号）。15 个节点变更（含 5 个技能入口），sha256 已重算，`node-mapping-2.12.0.json` 的 `added` 和 `mapping` 都为空。

2.12.0 小红书只做图文笔记（用户 12-06 批准，与系统 1.0.92 同步），删除 5 个节点、不新增，对照见 `node-mapping-2.11.0.json`：

| 旧编号 | 新编号 |
|---|---|
| `xiaohongshu-operations/03-创作/视频笔记`（四级） | `xiaohongshu-operations/03-创作`（标题改为「创作：笔记文案与图片」） |
| `xiaohongshu-operations/03-创作/视频笔记/规格与路线`（五级） | `xiaohongshu-operations/03-创作/封面` |
| `…/规格与路线/视频笔记规格`、`…/借用抖音视频工艺`（六级） | `xiaohongshu-operations/03-创作/封面/组图与内页规划` |
| `…/规格与路线/中台视频笔记生成`（六级） | `xiaohongshu-operations/03-创作/封面/出图规范与生成` |

2.10.0 抖音／视频号只新增 2 个六级、不删除、不改编号（没有改名或移动，所以不另出对照表）：

| 环节 | 上级（五级，不变） | 新的六级节点 |
|---|---|---|
| 策略 | `douyin-operations/01-策略/营销策划方案` | `douyin-operations/01-策略/营销策划方案/爆款证据表与数据投票`（方法资料：方案第 4 章和选题的第一步） |
| 选题 | `douyin-operations/02-选题/专业型` | `douyin-operations/02-选题/专业型/逐镜复刻`，选题组合由 21 个变为 22 个；按编号规律对应内容任务“专业” |

2.9.0 抖音／视频号只新增、不删除、不改编号（新增清单见 `node-mapping-2.8.0.json`）：

| 环节 | 五级 | 新的六级节点 |
|---|---|---|
| 选题 | `douyin-operations/02-选题/流量型`、`需求型`、`专业型`、`案例型`、`转化型`（不变） | 各加一个 `douyin-operations/02-选题/<内容任务>/实拍+AI剪辑`，组合由 16 个变为 21 个 |
| 创作二 | `douyin-operations/03-创作/实拍+AI剪辑`（新） | `douyin-operations/douyin-realshoot-script-shotlist`、`douyin-operations/douyin-realshoot-footage-selection`、`douyin-operations/douyin-realshoot-ai-edit`（主工艺） |
| 创作二 | `douyin-operations/03-创作/剪辑工作台精剪`（新） | `douyin-operations/douyin-workbench-fine-edit`（主工艺） |
| 创作二 | `douyin-operations/03-创作/素材采集`（新） | `douyin-operations/douyin-licensed-material-finder`（主工艺） |

2.8.0 抖音／视频号的变化（旧编号去处见 `node-mapping-2.7.0.json`）：

| 环节 | 五级 | 新的六级节点 |
|---|---|---|
| 统筹 | 「接单、路线与工具」（原“通用方法”，编号不变） | `douyin-operations/00-统筹/中台工具现行清单` |
| 策略 | `douyin-operations/01-策略/目标与排兵布阵` | 原 `strategy-goal-backcast`、`content-decomposition` 改挂到这里 |
| 策略 | `douyin-operations/01-策略/营销策划方案` | `douyin-operations/douyin-marketing-plan`（主工艺）；`douyin-operations/01-策略/营销策划方案/` 下的商业诊断与用户洞察、账号定位与人设、内容战略与栏目矩阵、同城与行业适配、发布承接与投放建议、竞品与同城市场扫描 |
| 策略 | `douyin-operations/01-策略/营销日历` | `douyin-operations/douyin-calendar-7day`（主工艺）；`douyin-operations/01-策略/营销日历/案例复用与变体`、`…/素材调用与缺口` |
| 选题 | `douyin-operations/02-选题/流量型`、`需求型`、`专业型`、`案例型`、`转化型` | `douyin-operations/02-选题/<内容任务>/<呈现形式>` 共 16 个 |
| 复盘 | 「周复盘与下周动作」（原“通用方法”，编号不变） | `douyin-operations/05-数据复盘/周复盘表与数据字段` |
| 复盘 | `douyin-operations/05-数据复盘/资产沉淀` | `douyin-operations/douyin-case-library`、`douyin-operations/douyin-brand-material-library`（主工艺）；策略优化记录管理、品牌增长记忆更新改挂到这里 |

## 正式库 1.13.9 → 2.3

| 旧技能入口 | 状态 | 主要去处 | 说明 |
|---|---|---|---|
| `00-omni-system-setup` | 保留 | `00-omni-system-setup` | 系统安装与更新（由中台和技能库维护方负责），2.3 正式版原样保留 |
| `ai-sales-operations` | 已归位 | `ai-sales-operations`、`ai-sales-operations/00-统筹/正式库1.13.9-AI销售原文`、`ai-sales-operations/00-统筹/连接、数据与回写` 等 |  |
| `brand-omni-growth-expert` | 已归位 | `brand-omni-growth-expert` | 同名，重写为四步选路的统筹 |
| `brand-omni-growth-strategy` | 已归位 | `brand-omni-growth-strategy` |  |
| `comment-lead-operations` | 已归位 | `comment-lead-operations` |  |
| `douyin-operations` | 已归位 | `douyin-operations`、`douyin-operations/dynamic-video-craft`、`douyin-operations/00-统筹` 等 |  |
| `geo-growth-operations` | 已归位 | `geo-growth-operations`、`geo-growth-operations/geo-growth-operations`、`geo-growth-operations/00-统筹` |  |
| `influencer-cooperation` | 已归位 | `influencer-cooperation`、`influencer-cooperation/00-统筹/正式库 1.13.9 的达人合作原文`、`influencer-cooperation/00-统筹` |  |
| `ocean-ads-operations` | 已归位 | `ocean-ads-operations`、`ocean-ads-operations/00-统筹/正式库 1.13.9 的巨量广告原文`、`ocean-ads-operations/provider-routing` 等 |  |
| `omni-business-context` | 保留 | `omni-business-context` | 品牌上下文读取的公共支撑技能，2.3 正式版原样保留 |
| `omni-growth-learning` | 保留 | `omni-growth-learning` | 持续学习的公共支撑技能，2.3 正式版原样保留 |
| `omni-growth-review` | 保留 | `omni-growth-review` | 复盘的公共支撑技能，2.3 正式版原样保留 |
| `omni-skill-maintenance` | 保留 | `omni-skill-maintenance` | 技能库维护的公共支撑技能，2.3 正式版原样保留 |
| `platform-lead-operations` | 已归位 | `platform-lead-operations` |  |
| `taobao-tmall-operations` | 已归位 | `taobao-tmall-operations`、`taobao-tmall-operations/00-统筹`、`taobao-tmall-operations/00-统筹/正式库1.13.9-淘宝天猫运营原文` 等 |  |
| `tencent-ads-operations` | 已归位 | `tencent-ads-operations`、`tencent-ads-operations/00-统筹/正式库 1.13.9 的腾讯广告原文`、`tencent-ads-operations/00-统筹` |  |
| `wechat-content-operations` | 已归位 | `wechat-content-operations`、`wechat-content-operations/00-统筹/正式库1.13.9-公众号运营原文`、`wechat-content-operations/00-统筹` 等 |  |
| `xiaohongshu-operations` | 已归位 | `xiaohongshu-operations`、`xiaohongshu-operations/xiaohongshu-operations`、`xiaohongshu-operations/00-统筹/production-and-platform` 等 |  |
| `youzan-private-operations` | 已归位 | `youzan-private-operations`、`youzan-private-operations/00-统筹`、`youzan-private-operations/00-统筹/正式库1.13.9-私域运营原文` 等 |  |
