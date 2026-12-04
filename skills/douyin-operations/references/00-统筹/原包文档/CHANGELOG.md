# CHANGELOG

## 3.5.0（2026-10-10）

### Added

- **新增第 6 位视频专家「影质」** `ft-douyin-cinema-video-expert`：调用 外部视频平台 165 个成品级技能，做影师级美学、AI 短剧、热门创意玩法、视频拉片复刻的一站式出片；**允许横屏 16:9 直接发布**
- **内容家族由 5 类扩为 6 类**：新增「电影质感创意型」。`content-form-routing.md` 全面更新（家族清单 / 策略层输出 / 行业基线表 / 选题层题型 / 创作层交付物 / 上游 Skill 清单）
- 新增 Skill：
  - `ft-douyin-cinema-video-production`（视频层主生产，归属影质）
  - `ft-douyin-cinema-creative-brief`（创作层简报，归属 `douyin-copywriting-expert`）
  - `ft-douyin-topic-cinema-planning`（选题层，归属 `douyin-topic-expert`）
- 新增共享真源：`references/cinema-form-catalog.md`（8 簇目录 + 六条命中信号 + 四条排除条件 + 上游三层分工）、`references/external-video-platform-integration.md`（外部平台接入方法论）
- `expert-registry.md` 新增影质行 + 视频专家层差异表 + 三条硬边界
- `skill-registry.md` 新增 外部视频平台 视频层章节（第十节），原第十~十二节顺延为十一~十三节
- `video-skill-production-contract.md` 新增第 7 节「电影质感路线的专门例外」，明确三件套替换口径与 9 条额外硬约束
- 上下游四位专家接入：`douyin-strategy-expert`（6 类配比）、`douyin-topic-expert`（6 类判定 + F1–F8）、`douyin-copywriting-expert`（第 6 类创作包）、`douyin-data-review-expert`（外部视频平台 复盘维度）；主理人团队结构与视频层路由同步

### Fixed

- **修正命名冲突**：先前粘贴进 `video-skill-routing.md` 的路由表来自 `ft-douyin-*` 命名的另一份包，导致约 30 个 Skill / 专家 ID 在本包不存在。现已全部归一为本包实际 ID（`douyin-*`），仅保留影质相关的 3 个 `ft-douyin-*` 新 ID
- 修复两个悬空引用：`ft-douyin-microdrama-screenwriting` → `douyin-microdrama-script-package`；`ft-douyin-line-doodle-explainer-video` → `douyin-line-doodle-explainer-video`
- 修正影质专家 frontmatter 的 `skills` 清单（补 `ft-douyin-cinema-creative-brief`，`ft-douyin-film-reference-prompt-writer` → `douyin-film-reference-prompt-writer`）
- 修正 `external-video` 的定位表述：本机不存在 `~/.workbuddy/connectors/skills/connector-external-video` 目录，实际入口是已连接的 **外部视频平台连接器**

### Compatibility

- 新增专家与 Skill 为**增量注册**，不改变既有 5 位视频专家的路由与确认闸
- 电影质感路线与 RunningHub / LTX2.3 通道互斥，不共用 `manage_douyin_video_production`
- ⚠️ 影质的 Ontology 契约节点尚未在 `published_contract`（versionNo 195）中出现，执行路线与连线规则待下一次 Ontology 发布后绑定，**本次未本地伪造契约块**
- ⚠️ 影质头像 `avatars/ft-douyin-cinema-video-expert.png` **尚未生成**（须走唯一生图通道 `create_design_work` + `gpt-image-2.0`，不使用 ImageGen / PIL）

## 3.4.0

### Changed

- **生图通道规则全面升级为「唯一通道」**：所有图像生成任务只允许使用 MCP 多元探索平台的 `gpt-image-2.0`（`create_design_work` + `provider_runtime_image_duoyuanx_unified::gpt-image-2` + `injectBrandProfile=false`）
- 明确**严禁**使用任何其他生图工具：ImageGen、PIL、seedream、即梦、dall-e、nano_banana、qwen_image、stable diffusion 等
- 涉及更新的核心文件：`douyin-fullflow-ops-team-lead.md`、`README.md`、`video-production-playbook.md`（新增 7.0 节）、`video-skill-production-contract.md`、`video-skill-business-workflow-framework.md`
- 多元探索 gpt-image-2.0 不可用时，必须停止并上报用户，不得静默降级或切换供应商

### Compatibility

- 本次是规则收紧，不新增功能；此前已有的「优先使用 gpt-image-2.0」表述全部升级为「唯一使用 gpt-image-2.0」

## 3.3.0

### Added

- 数字人视频专家 `douyin-digital-human-video-expert` 新增第 5 个 Skill：`dynamic-video-craft`（安装于用户级 `~/.workbuddy/skills/dynamic-video-craft/`，不在本插件 `skills/` 内）
- `skill-registry.md` 第五节新增 `dynamic-video-craft` 条目，含外部安装位置说明与双 Skill 择一提示
- `video-skill-routing.md` 第三节新增技能路由行与「横屏 Remotion 数字人链路的两个 Skill 如何择一」对比表（位置 / B-roll 实现 / 适合场景 / 额外能力四维）
- `content-form-routing.md` 第八节新增「视频层（上游三层需知道的可选项）」，让策略、选题、创作三层在填写「推荐 Skill」时知道两个候选及默认口径
- 数字人专家文档新增「两个横屏 Remotion Skill 的择一纪律」与「`dynamic-video-craft` 的两种形态」两节

### Changed

- `video-skill-routing.md` 路由铁律从 6 条扩到 7 条，新增第 5 条：`dynamic-video-craft` 走同一份 `remotion-landscape-production-contract.md` 上游输入与三件套时序，其工程内部规范以该 Skill 自带 `references/digital-human-aroll.md` 为准
- 数字人专家路由表由 4 行扩到 5 行；横屏高质量口播的**默认选择**改为 `dynamic-video-craft`，`douyin-dh-landscape-remotion-video` 收窄为「按 78 卡体系精确复刻 / 证据长页巡游」场景
- 数字人专家职责边界第 5 条明确两个横屏 Remotion Skill 同属三件套确认闸管辖

### Compatibility

- `douyin-dh-landscape-remotion-video` 保持可用，未废弃；仅默认优先级让位
- 三件套确认闸、图像通道（`gpt-image-2.0`）、视频通道（RunningHub `MiniMax H3` / `Seedance 2.0`）约束不变，换 Skill 不放松任何约束
- 同一条任务只能选一个横屏 Remotion Skill，禁止并行混用

## 3.2.0

### Added

- Skill `douyin-dh-landscape-remotion-video` 新增铁律「卡片实现必须照抄真实源码，禁止凭一句话脑补」（第四章第 6 条），含源码路径表、照抄纪律 7 条、自检问句
- 专家 `douyin-digital-human-video-expert` 新增「五之二、数字人形态与画面构图」：三形态内容区规则、HOST_HIDDEN 居中硬要求、数字人必须用透明背景 PNG、语音复用原则

### Changed

- 主理人 `douyin-fullflow-ops-team-lead` 视频专项检查从 4 条扩到 8 条，新增：卡片源码照抄核对、HOST_HIDDEN 居中核对、数字人透明图核对、语音复用核对

### Compatibility

- 3.1.x 的路由关系、复盘闭环与版本治理规则保持兼容
- 本版为规范补强，不改变既有专家标识与 Skill 目录结构

## 3.1.0

### Added

- 新增 `AGENT-HANDOFF.md` 专家团级任务交接文档，明确接手顺序、已完成结构和未完成事项
- 新增 `专家团业务流程分析报告-第一性原理完整版.html`，用于同时展示全局链路与细节执行逻辑

### Changed

- 重构 `skills/douyin-dh-landscape-html-video/`，改为基于原始 `shiguang-daily-dh-html` 的现行执行版 + 本地镜像基线结构
- 重构 `skills/douyin-dh-vertical-abroll-video/`，改为基于原始 `talking-head-broll-video` 的现行执行版 + 本地镜像基线结构
- 将两个数字人 Skill 所需的参考模板、示例和基线配置迁移到各自技能目录内部，统一改为相对路径引用
- 同步 `VERSION.md`、`UPGRADE-GUIDE.md`、`.codebuddy-plugin/plugin.json` 与 HTML 报告中的版本号

### Compatibility

- `3.0.x` 的复盘闭环、策略优化记录与数据治理规则保持兼容
- 现有专家路由关系不变，重点是把数字人视频制作 Skill 收口为更适合专家团的执行版结构

## 3.0.0

### Added

- 新增 `douyin-data-review-expert`
- 新增 5 个复盘与策略沉淀相关 Skill：
  - `douyin-weekly-work-data-fetch`
  - `douyin-weekly-review-analysis`
  - `douyin-weekly-optimization-plan`
  - `douyin-strategy-optimization-record-manager`
  - `douyin-growth-memory-update`
- 新增 `references/weekly-review-methodology.md`
- 新增 `references/expert-team-governance.md`
- 新增版本文件：
  - `VERSION.md`
  - `CHANGELOG.md`
  - `UPGRADE-GUIDE.md`

### Changed

- README 增加“每周复盘 -> 策略优化记录 -> 下一轮执行”正式闭环
- 主理人文档接入数据分析与复盘专家
- `expert-registry.md` 新增数据分析与复盘专家
- `skill-registry.md` 新增复盘与策略沉淀 Skill
- `handoff-contracts.md` 增加复盘层输入输出与回流规则
- `platform-mcp-map.md` 增加：
  - 每周复盘归档说明
  - 策略优化记录路由说明
  - 周期压缩规则

### Compatibility

- “每日复盘”页面当前继续作为“每周复盘”归档入口使用
- 旧 `douyin-video-expert` 仍保留兼容提醒，但不是现行执行专家
