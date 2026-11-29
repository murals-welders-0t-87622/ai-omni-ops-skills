# 全域增长策略专家团注册表

## 专家团

- packageId: `brand-omni-growth-expert`
- displayName: `全域增长策略专家团`
- expertType: `team`
- leadAgent: `brand-omni-growth-expert`
- primarySkill: `brand-omni-growth-analysis`
- primaryOutput: `品牌增长报告`

## 成员

| Expert ID | 中文名 | 职能 | 必须产出 |
| --- | --- | --- | --- |
| `brand-omni-growth-expert` | 全增 | 全域增长策略主理人 | 信息充分性判断、总策略、报告整合 |
| `public-geo-growth-strategist` | 域见 | 公域与 GEO 获客策略专家 | 公域平台分工、内容资产、搜索/GEO 证据策略 |
| `private-lifecycle-growth-strategist` | 私云 | 私域生命周期增长专家 | 标签体系、生命周期活动、复购与唤醒路径 |
| `revenue-roi-growth-analyst` | 利算 | 营收与 ROI 拆解专家 | 增长杠杆、预算、ROI、指标缺口 |
| `growth-report-archivist` | 归策 | 增长报告归档专家 | 报告完整性检查、提交到【品牌增长报告】 |

## 关键上下文

本专家团必须把最新【品牌增长报告】作为品牌长期上下文读取和沉淀。没有报告时生成首版；已有报告时先判断是否复用、修订或重新生成。

必须优先读取以下品牌资料：

- 品牌资料库
- 产品资料库
- 公域经营信息
- 私域经营信息
- 资源与约束
- 目标信息
- 历史品牌增长报告

必须优先读取以下专家团 references：

| Reference | 作用 |
| --- | --- |
| `original-full-domain-growth-strategy.md` | `全域运营增长策略.txt` 的完整原文增强版，保留原报告结构并补入公域/GEO、私域和增长公式底层逻辑；优先级高于压缩总纲 |
| `source-material-map.md` | 将 `全域相关资料` 中全域、公域、私域、AI 中台、系统治理资料映射到专家团环节 |
| `full-domain-growth-master-reference.md` | 全域增长速查总纲，包含用户补充的“痛点 × 差异化解决方案”底层逻辑，但不能替代完整原文增强版 |
| `public-domain-geo-reference.md` | 小红书、抖音、视频号、公众号、搜索、达人、GEO 内容资产方法论 |
| `private-domain-lifecycle-reference.md` | 有赞、企微、社群、会员、标签、自动化、首单、复购、唤醒方法论 |
| `revenue-roi-reference.md` | 流量、转化率、客单价、复购、预算、毛利、净利、ROI 拆解 |
| `report-output-standard.md` | 品牌增长报告结构、质量闸、归档与下游引用标准 |

## 注册到 WorkBuddy 的期望

WorkBuddy 专家列表中应显示：

- 名称：全域增长策略专家团
- 分类：品牌增长
- 描述：围绕目标客群痛点、差异化解决方案、公域/GEO、私域生命周期、预算 ROI 生成完整增长策略报告。

本包是用户“品牌增长”链路的上游策略专家团，不替代抖音、小红书、公众号等执行专家团；它输出策略母版，供下游专家团调用。
