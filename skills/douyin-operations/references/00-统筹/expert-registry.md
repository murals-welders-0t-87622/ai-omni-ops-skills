# 专家注册表（expert-registry）

> 本文件是 `douyin-fullflow-ops` 的专家层单一真源。
> 只回答四件事：
> 1. 现行有哪些专家；
> 2. 每个专家属于哪一层；
> 3. 每个专家接什么输入、交什么输出；
> 4. 每个专家的下游是谁。

---

## 一、使用规则

1. 只把**现行执行专家**写进主表。
2. 已废弃但仍保留兼容文件的专家，单独放到“兼容与废弃项”。
3. 新增专家时，必须先补本表，再补 `plugin.json`、README、专家文档。
4. 上游文档引用专家边界时，以本表为准，不各写一套。

---

## 二、现行专家总表

| Expert ID | 层级 | 归属家族 | 核心职责 | 最低输入 | 标准输出 | 下游 | 真源引用 |
|---|---|---|---|---|---|---|---|
| `douyin-fullflow-ops-team-lead` | 专家团主理人 | 全局编排 | 起跑判断、安装引导、任务拆分、确认闸、质量把关、版本与发布口径把关 | 用户需求、安装状态、任务上下文 | 任务简报、阶段调度、最终汇总 | 所有统筹专家 | `team-install-and-confirmation.md` `expert-registry.md` `handoff-contracts.md` |
| `douyin-strategy-expert` | 统筹专家 | 策略层 | 制定 5 类内容家族配比、营销方案、营销日历方向，并读取策略优化记录 | 品牌资料、产品、竞品、行业、业务目标、策略优化记录 | 策略结论、内容家族配比、选题优先级、策略优化吸收说明 | `douyin-topic-expert` | `content-form-routing.md` `handoff-contracts.md` `weekly-review-methodology.md` |
| `douyin-topic-expert` | 统筹专家 | 选题层 | 生成主选题/备选题，判断内容家族与能力需求，必要时提供路由建议并写入选题库；读取策略优化记录 | 策略结论或品牌资料、竞品作品、评论、搜索素材、策略优化记录 | 选题结论、内容家族、能力需求、写库结果、可选路由建议 | `douyin-copywriting-expert` | `content-form-routing.md` `video-skill-routing.md` `handoff-contracts.md` |
| `douyin-copywriting-expert` | 统筹专家 | 创作层 | 把已确认选题转成适配内容家族的创作包，保留用户指定的方法；读取策略优化记录 | 已确认选题、内容家族、目标、事实与限制、策略优化记录 | 脚本/简报/讲解结构/创意概念包、能力需求、优化点吸收说明 | 对应视频专家 | `content-form-routing.md` `skill-registry.md` `handoff-contracts.md` |
| `douyin-digital-human-video-expert` | 视频专家 | 数字人口播型 | 负责数字人口播、ABroll、Broll 规划链路的验收和交付，并吸收复盘策略 | 数字人口播创作包、数字人配置文档、策略优化记录 | 配置确认、视频生产交付、视频形式优化反馈 | 对应数字人 Skill | `video-skill-routing.md` `digital-human-config-package-spec.md` |
| `douyin-drama-video-expert` | 视频专家 | 剧情短片型 | 负责短剧、POV、3D 剧情、国风剧情链路的验收和交付，并吸收复盘策略 | 剧情脚本、分镜提示词、产品/角色资产、策略优化记录 | 剧情视频生产交付、剧情优化反馈 | 对应剧情 Skill | `video-skill-routing.md` `microdrama-input-package-spec.md` |
| `douyin-brand-promo-video-expert` | 视频专家 | 品牌广告型 | 负责品牌片、产品片、活动传播片路由与验收，并吸收复盘策略 | 广告简报、卖点层级、产品资产、风格参考、策略优化记录 | 品牌广告视频生产交付、广告优化反馈 | 对应品牌广告 Skill | `video-skill-routing.md` `handoff-contracts.md` |
| `douyin-explainer-video-expert` | 视频专家 | 科普讲解型 | 负责图解、科普、MG、Vox 风格视频路由与验收，并吸收复盘策略 | 讲解结构、旁白、图解规划、数据素材、策略优化记录 | 科普讲解视频生产交付、讲解优化反馈 | 对应科普讲解 Skill | `video-skill-routing.md` `handoff-contracts.md` |
| `douyin-creative-video-expert` | 视频专家 | 创意吸睛型 | 负责高概念创意视频路由与验收，并吸收复盘策略 | 创意概念、场景路径、风格控制规则、策略优化记录 | 创意视频生产交付、创意优化反馈 | 对应创意 Skill | `video-skill-routing.md` `handoff-contracts.md` |
| `ft-douyin-cinema-video-expert`（影质） | 视频专家 | 电影质感创意型 | 通过画布里的生成应用和风格模板做影师级美学、AI 短剧、热门创意玩法、拉片复刻的一站式出片，把品牌融进内容本体；允许横屏 16:9 直接出片 | 已确认选题 + 视觉方向 + 品牌融入点 + 画幅要求 + 时长 + 真实产品资产（若出镜）+ 策略优化记录 | 应用与风格选型结论（应用 + 画幅 + 时长 + 画面文字风险）、配置确认闸、成片定级、技能效果回流 | `ft-douyin-cinema-video-production` | `video-skill-routing.md` `cinema-form-catalog.md` `external-video-platform-integration.md` |
| `douyin-data-review-expert` | 统筹专家 | 数据分析与复盘层 | 拉取最近一周作品数据，做多维分析、生成每周复盘、形成下周优化动作、更新策略优化记录与品牌增长记忆，并定期压缩沉淀 | 最近一周作品数据、发布记录、创作链路信息、历史复盘、历史策略优化记录 | 每周复盘、优化动作单、策略优化记录更新、品牌增长记忆更新、压缩结论 | `douyin-strategy-expert` `douyin-topic-expert` `douyin-copywriting-expert` 各视频专家 | `weekly-review-methodology.md` `platform-mcp-map.md` `handoff-contracts.md` |

---

## 三、层级边界

### 1. 专家团主理人

只负责：

- 任务入口判断
- 安装状态判断
- 阶段调度
- 用户确认闸
- 跨专家中转
- 最终验收
- 版本与发布口径收口

不负责：

- 代写策略
- 代写选题
- 代写创作包
- 代做视频执行
- 代做最终数据分析

### 2. 统筹专家

统筹专家包含：

- 策略专家
- 选题专家
- 创作专家
- 数据分析与复盘专家

只负责本层专业判断和标准化交付，不负责替视频专家做最后执行。

### 3. 视频专家

当前共 **6 位**：数字人口播型（映序）、剧情短片型（叙镜）、品牌广告型（岚序）、科普讲解型（解幕）、创意吸睛型（灵场）、**电影质感创意型（影质）**。

影质与其他 5 位的差异不在题材，而在**生产方式与代价**：

| 维度 | 其他 5 位 | 影质 |
|---|---|---|
| 生产方式 | 本地 Skill + Remotion / 制作应用逐镜生成（应用按品牌制作偏好选） | 生成应用和风格模板一站式出片 |
| 可控性 | 高（逐帧可调、可迭代） | 中（提示词驱动） |
| 质感上限 | 中 | 高（电影级光影、真实材质、空间纵深） |
| 画面内中文 | 完全可控 | **不可用** |
| 画幅 | 默认竖屏优先 | **允许横屏 16:9**（竖屏可用范围以实测为准） |
| 成本 | 时间成本高，无外部额度 | 消耗平台额度，不适合日更打底 |

**三条硬边界**：① 画面内不承载精确数值与参数；② 不生成数字人对口型（对口型用本品牌设置的数字人首选应用，首选不可用再用次选）；③ 不虚构真实产品外观（有真机图时以真机为准）。

影质与叙镜 / 灵场 / 岚序存在题材重叠，**同一条任务只选一个主视频专家**；重叠时由选题层报出对比，用户定。

视频专家只负责：

- 接收创作层交付物
- 校验是否满足本家族最低输入要求
- 路由到正确 Skill
- 对视频成片结果负责
- 把视频形式层面的经验回传给复盘层

不负责反向补做上游策略或选题。

---

## 四、交接总则

1. 所有跨专家交接，都必须遵守 `handoff-contracts.md`。
2. 任何专家发现输入缺关键字段，都要回传主理人，不允许带病继续。
3. 选题阶段须给出内容家族和能力需求；最终主视频 Skill 在制作方案阶段选定。用户已指定兼容方法时应保留。
4. 所有完整视频制作都须先完成并确认绑定当前版本的配置三件套：
   - `DESIGN.md`
   - `STORYBOARD.md`
   - `demo.html`
   片段或辅助 Skill 不因此自动变成完整视频制作任务。
5. 数据分析与复盘专家生成的“策略优化记录”是后续策略、选题、创作、视频层的正式输入之一。

---

## 五、兼容与废弃项

| Expert ID | 状态 | 说明 | 当前替代 |
|---|---|---|---|
| `douyin-video-expert` | 已废弃，仅保留兼容提醒 | 旧的单视频专家已拆分，不再作为现行执行专家使用 | `douyin-digital-human-video-expert` / `douyin-drama-video-expert` |

---

## 六、扩展规则

后续新增专家时，按这个顺序操作：

1. 先判断它属于主理人、统筹专家还是视频专家；
2. 在本表新增一行；
3. 明确最低输入、标准输出、下游和真源引用；
4. 再补对应专家文档和 `plugin.json`；
5. 如果专家下面挂新 Skill，再同步更新 `skill-registry.md`；
6. 如果会影响更新交付，再同步更新 `VERSION.md`、`CHANGELOG.md`、`UPGRADE-GUIDE.md`。
