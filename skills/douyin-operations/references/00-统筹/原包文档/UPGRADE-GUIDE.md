# UPGRADE-GUIDE

## 从 3.2.x 升级到 3.3.0

这次升级是一次能力接入型升级，重点是把用户级 Skill `dynamic-video-craft` 正式接入数字人视频专家，并为“横屏 Remotion 数字人链路”建立两个 Skill 的择一纪律。

### 一、必须同步的文件

1. `VERSION.md`
2. `CHANGELOG.md`
3. `references/skill-registry.md`
4. `references/video-skill-routing.md`
5. `references/content-form-routing.md`
6. `agents/douyin-digital-human-video-expert.md`
7. `UPGRADE-GUIDE.md`

### 二、关键升级点

1. `dynamic-video-craft` 正式成为数字人视频专家管辖的第 5 个 Skill
2. `dynamic-video-craft` 由“纯 B-roll 动态视频”扩展为“纯 B-roll + 数字人 A-roll+B-roll”双形态，判定依据是 `video.json` 里有没有 `host` 字段
3. 横屏 Remotion 数字人链路出现两个可选 Skill，新增择一纪律与对比表
4. 上游三层（策略 / 选题 / 创作）在 `content-form-routing.md` 里能看到视频层可选项，创作层交棒时必须给出推荐 Skill
5. 每日自动化的横屏数字人默认 Skill 切换为 `dynamic-video-craft`

### 三、兼容说明

1. `douyin-dh-landscape-remotion-video` 不下线，仍是 78 卡片体系、证据滚屏、原卡片复刻场景的唯一选择
2. 已有的 `dynamic-video-craft` 纯 B-roll 工程完全向后兼容，`host` 字段缺省时渲染行为不变
3. `dynamic-video-craft` 安装在用户级 `~/.workbuddy/skills/`，不随专家团插件目录分发，升级时需确认本机已安装

### 四、升级后需要重点验证

1. `dynamic-video-craft` 是否出现在数字人视频专家的 `skills` 列表里
2. `video-skill-routing.md` 的两 Skill 对比表和择一规则是否可执行、无歧义
3. `check_timeline.py --require-host` 是否能拦住缺 `host` 的数字人交付
4. HOST_HIDDEN 场景内容是否居中，而不是留出数字人空位
5. 帧率换算是否正确：`Sequence` 用 Composition fps，`OffthreadVideo.startFrom` 用源视频 fps

---

## 从 3.0.x 升级到 3.1.0

这次升级是一次结构收口型升级，重点是把前几轮已经落地的专家团增强项正式同步进版本体系，并把两个数字人老 Skill 改造成可独立打包、可迁移的专家团执行版。

### 一、必须同步的文件

1. `VERSION.md`
2. `CHANGELOG.md`
3. `.codebuddy-plugin/plugin.json`
4. `AGENT-HANDOFF.md`
5. `专家团业务流程分析报告-第一性原理完整版.html`
6. `数据复盘与版本治理优化报告.html`
7. `skills/douyin-dh-landscape-html-video/`
8. `skills/douyin-dh-vertical-abroll-video/`

### 二、关键升级点

1. 两个数字人 Skill 改为“现行执行版 + 原技能本地镜像基线”结构
2. 所有关键参考模板迁移进 Skill 自身目录
3. 专家团级交接文档正式纳入版本资产
4. 第一性原理完整版业务流程分析报告正式纳入版本资产
5. 所有版本引用统一到 `3.1.0`

### 三、兼容说明

1. `3.0.x` 的复盘专家、每周复盘闭环、策略优化记录和品牌增长记忆机制保持不变
2. 旧流程里如果仍引用外部旧专家路径，应切换到各 Skill 目录内的本地真源
3. WorkBuddy 侧如果按版本记录做增量更新，优先以 `CHANGELOG.md` 和 `VERSION.md` 为准

### 四、升级后需要重点验证

1. `plugin.json` 版本号是否为 `3.1.0`
2. 两个数字人 Skill 是否只使用技能目录内相对路径
3. 报告、交接文档、版本文件的版本号是否一致
4. WorkBuddy 侧更新时能否按版本记录稳定接收

---

## 历史升级说明

### 从 2.x 升级到 3.0.0

这次升级是一次结构增强型升级，重点不是替换现有视频专家，而是在原有链路后面增加正式的复盘与策略沉淀闭环。

#### 必须同步的文件

1. `README.md`
2. `.codebuddy-plugin/plugin.json`
3. `references/expert-registry.md`
4. `references/skill-registry.md`
5. `references/handoff-contracts.md`
6. `references/platform-mcp-map.md`
7. `references/weekly-review-methodology.md`
8. `references/expert-team-governance.md`
9. 新增专家文档与新增 Skill 文档

#### 关键新增能力

1. 新增 `douyin-data-review-expert`
2. 新增每周复盘
3. 新增策略优化记录
4. 新增品牌增长记忆与周期压缩机制
5. 新增版本记录与升级说明体系

#### 兼容说明

1. 现有策略、选题、创作、视频专家仍可继续使用
2. “每日复盘”页面当前继续作为“每周复盘”归档入口
3. 如果 WorkBuddy 侧还没有“策略优化记录”的专用原子工具，必须按意图路由和执行计划走，不得手猜接口

#### 升级后需要重点验证

1. `plugin.json` 中是否注册了 `douyin-data-review-expert`
2. 新增 Skill 是否已在 `skill-registry.md` 中登记
3. 主理人文档是否已把数据分析与复盘专家纳入正式 SOP
4. 策略 / 选题 / 创作 / 视频专家是否都已接入“策略优化记录”输入
5. 版本号是否和 `VERSION.md`、`CHANGELOG.md` 一致
