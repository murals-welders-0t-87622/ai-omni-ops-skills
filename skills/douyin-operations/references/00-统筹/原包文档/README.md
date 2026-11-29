# 抖音全流程运营（douyin-fullflow-ops）

Team 型专家团，运行在 `ai-omni-ops` MCP 与 WorkBuddy 之上，面向更通用的 WorkBuddy 用户交付“从策略到选题到创作到视频生产到周度复盘”的完整抖音业务链路。

当前结构已经升级为：

**专家团 -> 统筹专家 -> 具体业务 Skill -> 外部增长资产**

其中外部增长资产固定为：

1. 选题库
2. 每周复盘
3. 策略优化记录
4. 优化动作账本 / 品牌增长记忆

## 一、使用总原则

1. 先安装 `ai-omni-ops` MCP，再安装 `品牌运营助手` Skill
2. 关键节点必须停下来拿用户确认
3. 专家负责统筹与验收，具体执行流程沉到 Skill
4. 视频生产只走 RunningHub（MCP manage_douyin_video_production），图像生成只走 MCP 多元探索平台的 `gpt-image-2.0`（`create_design_work`），严禁使用其他任何生图/生视频工具
5. 周度复盘不是总结工作，而是持续优化抖音作品创作业务流程

## 二、团队构成

| Agent ID | 角色 | 核心职责 |
|---|---|---|
| `douyin-fullflow-ops-team-lead` | 主理人 | 判断入口、安装引导、任务拆分、流程把关、最终验收 |
| `douyin-strategy-expert` | 策略专家 | 按行业与目标制定内容组合、比例、节奏、营销日历 |
| `douyin-topic-expert` | 选题专家 | 基于策略或直接基于品牌资料/竞品/全网信息产出选题，并写入选题库 |
| `douyin-copywriting-expert` | 创作专家 | 把选题转成适配对应视频专家的创作包、脚本包或视觉简报 |
| `douyin-digital-human-video-expert` | 数字人视频专家 | 负责数字人横屏 HTML、数字人竖屏 ABroll、口播视频 Broll 规划 |
| `douyin-drama-video-expert` | 剧情短片视频专家 | 负责短剧带货、3D 动画短片、第一视角短片、国风短剧 |
| `douyin-brand-promo-video-expert` | 品牌/产品广告宣传片专家 | 负责品牌宣传片、极简产品广告、丝印装饰插画风、数字产品宣传片、宣传视频 |
| `douyin-explainer-video-expert` | 科普/讲解视频专家 | 负责纸拼贴、纸艺定格、Vox 风格、线条图解、MG 口播动画 |
| `douyin-creative-video-expert` | 创意视频专家 | 负责手绘实拍融合、第一视角 FPV 穿越、实景动态手绘显影 |
| `douyin-data-review-expert` | 数据分析与复盘专家 | 负责周度作品数据分析、复盘报告、策略优化记录、持续跟踪与压缩沉淀 |

## 三、视频层技能地图

### 1. 数字人视频专家

- `douyin-dh-landscape-html-video`
- `douyin-dh-landscape-remotion-video`
- `douyin-dh-vertical-abroll-video`
- `douyin-transcript-broll-planner`

### 2. 剧情短片视频专家

- `douyin-microdrama-commerce-video`
- `douyin-3d-animation-short-video`
- `douyin-pov-short-film-video`
- `douyin-chinese-style-short-drama-video`

### 3. 品牌/产品广告宣传片专家

- `douyin-brand-promo-video`
- `douyin-minimalist-product-ad-video`
- `douyin-silkscreen-illustration-short-video`
- `douyin-digital-product-promo-video`
- `douyin-promo-video`

### 4. 科普/讲解视频专家

- `douyin-paper-collage-explainer-video`
- `douyin-papercraft-stop-motion-explainer-video`
- `douyin-vox-style-video`
- `douyin-line-doodle-explainer-video`
- `douyin-mg-voiceover-animation-video`

### 5. 创意视频专家

- `douyin-handdrawn-live-video`
- `douyin-fpv-tour-video`
- `douyin-live-sketch-motion-video`

### 6. 数据分析与复盘专家

- `douyin-weekly-work-data-fetch`
- `douyin-weekly-review-analysis`
- `douyin-weekly-optimization-plan`
- `douyin-strategy-optimization-record-manager`
- `douyin-growth-memory-update`

## 四、完整业务流

### 路径 A：标准全流程

策略专家 -> 选题专家 -> 创作专家 -> 对应视频专家 -> 对应 Skill -> 作品归档 / 发布 -> 数据分析与复盘专家 -> 每周复盘 -> 策略优化记录 -> 下一轮策略 / 选题 / 创作 / 视频执行

### 路径 B：跳过策略，直接选题

当用户不先走策略专家时，允许直接从选题专家起跑：

1. 读取品牌档案、产品、竞品、素材、行业信息
2. 补看竞品作品与全网搜索结果
3. 生成适配品牌的选题候选
4. 写入 `品牌增长策略 -> 品牌增长报告 -> 选题库`
5. 用户确认选题后，交给创作专家继续
6. 创作专家必须显式匹配视频专家与 Skill
7. 作品发布后，周度复盘仍然要回流到策略优化记录

## 五、复盘闭环为什么是正式模块

周度复盘不是为了写报告，而是为了让系统持续优化：

1. 策略制定
2. 选题策略
3. 文案优化
4. 视频呈现形式
5. 脚本策划
6. 素材优化
7. 剪辑优化
8. 转化动作优化

而且必须让用户看到：

- 上周做了什么调整
- 这周数据有没有改善
- 没改善的原因是什么
- 下周继续怎么调

## 六、策略优化记录的定位

`内容获客 -> 某音/某号 -> 策略优化记录`

这里不是周报堆积区，而是**压缩后的品牌增长知识库**。

只保留：

1. 已经被验证有效的优化策略
2. 值得持续复用的品牌内容规律
3. 影响策略、选题、创作、视频形式的长期规则

不保留：

- 一次性的偶然结论
- 未验证的猜测
- 每周完整原始分析文本

## 七、如何避免文档越来越臃肿

采用四层分离：

1. 专家文档：固定方法论与职责，不沉淀品牌历史细节
2. Skill 文档：固定执行流程，不沉淀每周复盘内容
3. 周复盘：完整记录每周发生了什么
4. 策略优化记录 / 品牌增长记忆：压缩后的长期有效策略

另外固定每 4 周或每 8 周进行一次策略压缩，把零散结论合并为少量高密度规则。

## 八、版本记录与发布稳定性

本专家团现在包含正式版本体系：

- `VERSION.md`
- `CHANGELOG.md`
- `UPGRADE-GUIDE.md`

作用：

1. 明确当前版本号
2. 记录每次更新内容
3. 让 WorkBuddy 侧按版本记录稳定更新
4. 减少更新错误和兼容问题

## 九、文档治理规范

后续用户反馈、优化建议、新增专家文档或 Skill 文档，统一遵循：

- `references/expert-team-governance.md`

重点约束：

1. 专家文档标准结构
2. Skill 文档标准结构
3. 变更分类与版本号升级规则
4. 用户反馈如何进入周复盘、策略优化记录和长期记忆

## 十、参考真源

- `references/content-form-routing.md`
- `references/video-skill-routing.md`
- `references/expert-registry.md`
- `references/skill-registry.md`
- `references/handoff-contracts.md`
- `references/team-install-and-confirmation.md`
- `references/platform-mcp-map.md`
- `references/video-production-playbook.md`
- `references/digital-human-config-package-spec.md`
- `references/microdrama-input-package-spec.md`
- `references/weekly-review-methodology.md`
- `references/expert-team-governance.md`

## 十一、当前结构的核心收益

1. 视频专家不再被一个大文档撑爆
2. 上游能更早判断不同视频能力如何服务不同业务目标
3. 允许从选题层直接起跑，并沉淀到品牌增长选题库
4. 周度复盘正式进入业务闭环，不再只是附加动作
5. 策略优化记录让品牌内容策略越做越准，但不会把专家文档塞满
6. 版本记录和升级说明让 WorkBuddy 同步更新更稳

## 十二、隔离治理开发状态（非正式发布）

当前目录是专家团优化的隔离开发副本，不是已发布或已安装版本。A0-A5 的阶段状态、测试证据与外部阻塞见 [DEVELOPMENT-STATUS.md](DEVELOPMENT-STATUS.md)；Schema 差异见 [shared-contract-compatibility.md](shared-contract-compatibility.md)；任务/版本服务与本地工作台的运行说明见 [tooling/README.md](tooling/README.md)。

本地工作台只绑定 `127.0.0.1`，数据使用本机 SQLite。候选快照不等于正式发布，文件存在或哈希一致也不代表 WorkBuddy 已加载 Skill。当前 A/B 契约仍为本地草案，Ontology 接管、真实专家调用、安装和加载状态均不得宣称已验收。

运行本地自动化测试：

```text
python -m unittest discover -s tooling/tests -v
node --check tooling/workbench/app.js
python -m compileall -q tooling
```
