# 数字人视频配置文档规范索引

> **2.7.0 合并说明**：本文写到的 `douyin-dh-landscape-html-video`、`douyin-dh-landscape-remotion-video`、`douyin-dh-vertical-abroll-video`、`douyin-transcript-broll-planner` 以及 `dynamic-video-craft` 的数字人形态，已合并为 [数字人+动态视频](../数字人与动态视频/douyin-dh-dynamic-video/正文.md)（`douyin-dh-dynamic-video`）；没有人物出镜的代码渲染视频是 [动态视频](../数字人与动态视频/dynamic-video-craft/正文.md)（`dynamic-video-craft`）。原横屏 HTML、横屏 Remotion、竖屏 A/B 轨成为新工艺里的三种做法，下文针对它们的规则按做法对应适用；画幅、引擎和数字人状态怎么选，以新工艺正文第二、三、六节为准。

> 本文件是 `douyin-fullflow-ops` 专家团里所有**数字人类视频配置文档**的统一索引。
> 适用范围：
>
> - `douyin-dh-landscape-html-video`
> - `douyin-dh-landscape-remotion-video`
> - `douyin-dh-vertical-abroll-video`
>
> 这份索引不是替代参考真源，而是把“必须遵照什么格式、必须先做什么、最低交付长什么样”收成一个统一入口。

---

## 一、唯一参考真源

数字人类视频在正式生产前，必须先参考下面 3 份真源文件：

1. `d:\示例品牌\aiproject\AI全域运营\AI全域智能体\技能\workbuddy\参考\DESIGN.md`
2. `d:\示例品牌\aiproject\AI全域运营\AI全域智能体\技能\workbuddy\参考\STORYBOARD.md`
3. `d:\示例品牌\aiproject\AI全域运营\AI全域智能体\技能\workbuddy\参考\demo.html`

同时结合旧能力来源理解执行方式：

1. `专家\shiguang-douyin-ops\skills\shiguang-daily-dh-html\SKILL.md`
2. `专家\shiguang-douyin-ops\skills\talking-head-broll-video\SKILL.md`

**规则**：

- 参考真源决定格式基线
- 旧能力来源决定历史工艺和门禁意识
- 当前专家团内的 Skill 文档决定现行路由和业务边界

---

## 二、配置文档包是什么

每条数字人类视频，在正式进入封面、TTS、数字人、B-roll、拼接之前，都必须先产出一个配置文档包：

1. `DESIGN.md`
2. `STORYBOARD.md`
3. `demo.html`

这 3 份文件必须被视为一个整体：

- `DESIGN.md` 定义视觉系统
- `STORYBOARD.md` 定义镜位和顺序结构
- `demo.html` 定义可预览、可验证的页面骨架

**禁止**只做其中 1 份或 2 份就进入生产。

---

## 三、生成顺序

必须按下面顺序生成：

1. 先读任务输入
2. 判断走哪个数字人 Skill
3. 先写 `DESIGN.md`
4. 再写 `STORYBOARD.md`
5. 再做 `demo.html`
6. 做配置确认闸
7. 闸口通过后，才允许继续做封面、TTS、数字人、B-roll、拼接

不允许：

- 先出视频再反推配置文档
- `demo.html` 只是空壳页面
- `STORYBOARD.md` 和 `demo.html` 说的不是同一套结构

---

## 四、`DESIGN.md` 最低格式要求

必须继承参考文件的表达方式，至少包含下面这些块：

1. 文件标题与版本说明
2. 本版本要点
3. 画布与坐标系
4. 颜色体系
5. 字体规范
6. 分区元素规范
7. 组件规范
8. 禁用项 / 铁律 / 验收约束

### 判断标准

一份合格的 `DESIGN.md`，应该让人一眼看出：

- 画幅是什么
- 安全区是什么
- 主要颜色和高亮色是什么
- 主标题、副标题、正文、字幕分别怎么写
- 卡片、主区、字幕区、下半区怎么排
- 哪些视觉写法是禁止的

如果只写“整体风格偏科技感、简洁高级”，这种不合格。

---

## 五、`STORYBOARD.md` 最低格式要求

必须继承参考文件的表达方式，至少包含下面这些块：

1. 文件标题与版本说明
2. 视频规格
3. 统一版式结构 / 分区规则
4. 单镜时长铁律
5. 模板库或镜型库
6. 真正的成片顺序结构
7. 各段内容、时长、镜位、提示词或组件规划
8. 关键门禁说明

### 判断标准

一份合格的 `STORYBOARD.md`，应该让人一眼看出：

- 整条视频有几段
- 每段做什么
- 每段时长大概多少
- 每段是数字人口播还是 B-roll
- 哪些组件必须出现
- 画面怎么切
- 先后顺序是什么

如果只有“镜头 1、镜头 2、镜头 3”这种粗列表，但没有顺序架构和约束，也不合格。

---

## 六、`demo.html` 最低格式要求

`demo.html` 必须是**真的可预览页**，不是占位文件。

最低要求：

1. 有完整 HTML 结构
2. 有清晰的样式变量或视觉变量
3. 有能反映画面结构的主区域
4. 有能看出布局关系的组件示意
5. 有能让人肉眼判断风格、信息层级、主次关系的内容

### 判断标准

打开页面后，至少应该能判断：

- 这是横屏还是竖屏
- 数字人在哪个区域
- 主卡 / B-roll / 字幕 / 下半区关系是什么
- 风格是否真的对齐 `DESIGN.md`
- 结构是否真的对齐 `STORYBOARD.md`

如果只是空白页面、几段占位文字、或者跟设计完全脱节，就不合格。

---

## 七、配置确认闸

数字人类视频在进入正式生产前，至少要检查下面 6 件事：

1. `DESIGN.md` 已生成
2. `STORYBOARD.md` 已生成
3. `demo.html` 已生成
4. 三份文件的结构和表达方式对齐参考真源
5. 三份文件彼此一致，没有各说各话
6. 当前 Skill 的适用场景与配置文档所表达的成片形态一致

只要有 1 项不成立，就应停在配置阶段。

### 七点五、用户确认闸（新增硬规则）

上面 6 项通过，只代表“配置文档技术上合格”，不代表可以直接进生产。

默认还必须再过一层用户确认：

1. 用户确认 `DESIGN.md`
2. 用户确认 `STORYBOARD.md`
3. 用户确认 `demo.html`
4. 用户明确允许继续进入封面、TTS、数字人、B-roll、拼接

**没有用户确认，不进入正式视频生产。**

只有两种情况可以跳过：

1. 用户已经明确写了“配置通过，继续”
2. 用户事先给了自动化授权

---

## 八、不同 Skill 的侧重点

### 1. `douyin-dh-landscape-html-video`

重点看：

- 横屏
- 速度优先
- 单概念讲清
- HTML 动态视频承接信息展开

配置文档要更强调：

- 横屏信息编排
- 简洁直接的主卡结构
- HTML 动态区如何承接口播信息

### 2. `douyin-dh-vertical-abroll-video`

重点看：

- 竖屏
- A+B 复合编排
- 更强的镜头组织力
- 更高的信息密度和视觉密度

配置文档要更强调：

- 竖屏节奏
- A-roll 与 B-roll 的关系
- 组件点名
- 预览页与生产页同源

### 3. `douyin-dh-landscape-remotion-video`

该 Skill 的配置包上游输入、确认后的 Remotion 工程、时间戳和验收闭环，以 `remotion-landscape-production-contract.md` 为补充真源。本文件只规定三件套的通用格式；不把三件套误写成创作层的预先输入。

重点看：

- 横屏
- 数字人 A-roll 与 Remotion B-roll 的主次切换
- 主持人透明背景 / 缩位让台 / 纯 B-roll 段的清晰纪律
- 配方卡、相机系统、视差和转场的高动态质量

配置文档要更强调：

- 每一段镜头的 A-roll 存在方式
- 何时主持人贴边、何时缩到角落、何时完全让位
- B-roll 用哪类 Remotion 动效系统或配方卡
- demo 预览必须能看出 A/B 关系，而不是只有静态版式

---

## 九、产物落盘建议

建议每条数字人类视频的任务目录至少包含：

```text
任务目录/
├── DESIGN.md
├── STORYBOARD.md
├── demo.html
├── 封面图
├── TTS/
├── digital-human/
├── broll/
└── final/
```

如果后续要批量生产，建议把这 3 份配置文档长期保留，不要只保留最终成片。

---

## 十、禁止行为

- ❌ 把配置文档当作“补充说明”
- ❌ `demo.html` 做成空壳
- ❌ 预览页和生产页两套逻辑
- ❌ `DESIGN.md`、`STORYBOARD.md`、`demo.html` 互相不一致
- ❌ 没通过配置确认闸就直接生成视频
- ❌ 为了赶时间，直接用历史旧文件硬套，不核对当前任务

---

## 十一、和其他文件的关系

如果要找“数字人视频走哪个 Skill”，看：

- `references/video-skill-routing.md`

如果要找“每个 Skill 的具体业务边界”，看：

- `skills/douyin-dh-landscape-html-video/SKILL.md`
- `skills/douyin-dh-vertical-abroll-video/SKILL.md`

如果要找“后续怎么照着填”，看各 Skill 目录下的模板文件。
