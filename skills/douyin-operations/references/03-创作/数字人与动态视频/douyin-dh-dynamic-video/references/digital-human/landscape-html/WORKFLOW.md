> 2.7.0：本文件是「横屏数字人 + HTML 动态画面」的原文，现作为 [数字人+动态视频](../../../正文.md)（`douyin-dh-dynamic-video`）的随包资料保留。执行入口是该工艺正文；本文与正文或 [内容任务成片规格](../../../../../内容任务成片规格.md) 冲突时以它们为准，文中的固定模型、账号、并发和旧工具名只是历史记录。

> 工艺编号：`douyin-dh-landscape-html-video`　来源：原抖音全流程专家团
> 何时用：口播数字人 + 横屏 + HTML 动态视频。基于原始 `shiguang-daily-dh-html` 技能重构而来，用于把已成型口播文案制作成「数字人 A-roll + HTML 动态 B-roll」的横屏视频。适合互联网产品、付费产品、单概念解读、事件解读与速度优先的稳定交付。正式生产前必须先生成并确认 `DESIGN.md`、`STORYBOARD.md`、`demo.html`。
> 以下是原文。文中的 `references/…`、`skills/…`、`agents/…` 是原包内路径，按[旧路径对照](../../../../../../旧路径对照.md)查找；原专家团每个文件都带的同一段执行规程只保留一份，见[原专家团共用规程](../../../../../../00-统筹/原专家团共用规程.md)。现行做法与原文不一致时，以板块 SKILL.md 为准。

---
name: douyin-dh-landscape-html-video
description: 口播数字人 + 横屏 + HTML 动态视频。基于原始 `shiguang-daily-dh-html` 技能重构而来，用于把已成型口播文案制作成「数字人 A-roll + HTML 动态 B-roll」的横屏视频。适合互联网产品、付费产品、单概念解读、事件解读与速度优先的稳定交付。正式生产前必须先生成并确认 `DESIGN.md`、`STORYBOARD.md`、`demo.html`。
---

# 口播数字人 + 横屏 + HTML 动态视频

## 一、定位

这条 Skill 不是重新发明一条横屏数字人口播流程，而是：

1. 以原技能 `references/shiguang-daily-dh-html.source.md` 为业务基线
2. 结合当前专家团的配置确认闸、选题确认闸、团队路由方式重构
3. 把原来散在外部的参考真源转移到本技能目录内，方便单独打包和迁移

它的目标是做一条**快、稳、结构清楚**的横屏数字人视频，而不是为了“高级感”把简单内容硬做成重制作。

---

## 二、这条 Skill 继承了什么

### 1. 原技能完整基线

以下文件已经本地化，后续使用时优先读这些本地文件：

- `references/shiguang-daily-dh-html.source.md`
- `references/base-config/DESIGN.base.md`
- `references/base-config/STORYBOARD.base.md`
- `references/base-config/demo.base.html`

### 2. 继承原则

本 Skill 的规则分两层：

1. **本文档是现行执行版**
   - 负责匹配当前专家团的业务流程、确认闸口、交接方式
2. **原技能本地镜像是保底全量基线**
   - 凡是本文档没有显式改写的原始执行细节，默认以 `references/shiguang-daily-dh-html.source.md` 为准

这意味着：

- 不丢原技能元素
- 但现行主 Skill 不再直接照搬旧单专家时代的外部路径写法

---

## 三、适用场景

优先用于：

1. 互联网产品介绍
2. 付费产品价值解释
3. 单概念科普
4. 事件解读
5. 快节奏日更
6. 需要稳定交付但不需要竖屏重制作的内容

不优先用于：

1. 强案例拆解、强教程、强图表密度内容
2. 需要大量 A/B 交替镜头的精细表达
3. 需要强风格化竖屏版式的内容

这些情况应优先评估是否改走：

- `../douyin-dh-vertical-abroll-video/SKILL.md`

---

## 四、执行铁律

## 五、输入契约

必须具备：

1. `【XX年XX月XX日抖音文案.md】`
2. 选题报告
3. 创作专家交接提示
4. 当天任务目录绝对路径

建议补充：

1. 封面主标题建议
2. 不可省略的产品卖点
3. 真实网页截图 / 界面截图
4. 需要做流程图、对比图还是数据卡
5. 需要强调的核心金句

### 输入结构要求

建议延续原技能的 5 段思维：

1. 开头数字人
2. 第一段 HTML 动态信息展开
3. 中段数字人总结 / 转场
4. 第二段 HTML 动态信息展开
5. 结尾数字人收束

这不是强制必须 5 段，但**至少要先按“数字人段 / HTML 段 / 收束段”拆清职责**。

---

## 六、输出契约

至少产出：

1. `DESIGN.md`
2. `STORYBOARD.md`
3. `demo.html`
4. 封面图
5. TTS 音频
6. 数字人视频段
7. HTML 动态视频段
8. 最终作品 `mp4`

如果当前业务流程已接入平台存档，还应补齐：

1. 交付清单
2. 素材上传记录
3. 作品记录 / 作品入库结果

---

## 七、配置文档要求

### `DESIGN.md`

必须写清：

1. 横屏画幅与安全区
2. 整体视觉主题
3. 标题层级
4. 数字人区域位置
5. HTML 信息区布局
6. 字幕样式
7. 封面关键词与风格
8. 禁止出现的风格问题

### `STORYBOARD.md`

必须写清：

1. 预计总时长
2. 段落划分
3. 数字人段和 HTML 段的职责
4. 每段时长
5. 每段信息重点
6. HTML 段要用到的组件类型
7. 字幕与切镜关系

### `demo.html`

必须做到：

1. 能看出横屏结构
2. 能看出数字人区域
3. 能看出 HTML 信息区
4. 能看出标题、卡片、流程、数据等至少 2 种信息件的呈现方式
5. 与 `DESIGN.md`、`STORYBOARD.md` 同源，不是占位页

---

## 八、执行流程

### Stage 0：配置文档

先完成：

1. `DESIGN.md`
2. `STORYBOARD.md`
3. `demo.html`

并通过用户确认闸。

### Stage 1：封面

继承原技能的封面纪律，但按当前专家团要求简化为：

1. 主标题必须绑定核心记忆点
2. 禁止真实姓名
3. 封面风格必须与视频主题一致
4. 封面生成与验收规则，要回看原始基线：
   - `references/shiguang-daily-dh-html.source.md`

### Stage 2：TTS

继承原技能要求：

1. 先做文案前置校验
2. TTS 逐段串行，不要并发乱提
3. 保留统一字幕时间轴思维

如果当前项目继续沿用原技能的 TTS 规则、音色参数、预检查逻辑，也应以本地原始镜像为准，不要重新发明一套。

### Stage 3：数字人

必须继承原技能的关键纪律：

1. 数字人用本品牌设置的数字人首选应用，首选不可用再用次选；并发以所选应用实际为准，不清楚时视作 `1`（RunningHub 类应用实测为 1）
2. 一段一段提交
3. 下载后抽帧验人
4. 不能用错误人物顶替

### Stage 4：HTML 动态 B-roll

这是当前 Skill 的核心区。

要求：

1. HTML 段不是静态幻灯片
2. 必须根据 `STORYBOARD.md` 的信息目标生成
3. 信息表达优先于花哨动效
4. 不允许写一套“配置页”，再另写一套“生产简化页”

优先使用的内容形式：

1. 概念示意卡
2. 对比卡
3. 流程卡
4. 数据卡
5. Checklist
6. 时间线

### Stage 5：拼接与字幕

继承原技能的稳定性要求：

1. 统一规格
2. 统一字幕真源
3. 统一音频规格
4. 校验音画同步

### Stage 6：交付

至少完成：

1. 最终成片
2. 交付清单
3. 作品或素材记录

---

## 九、和当前专家团业务流程的匹配方式

### 1. 上游交接

来自：

1. 策略专家的内容形态判断
2. 选题专家的选题结论
3. 创作专家的文案与视频交接

### 2. 视频层判断

当前视频层判断逻辑是：

1. 如果内容更偏**单概念、单机制、单问题解释**
2. 并且目标是**更快、更稳、更易规模化**
3. 则优先走本 Skill

### 3. 复盘层回流

如果后续复盘发现：

1. 横屏 HTML 信息区表达不够
2. 或某类内容在横屏更吃力
3. 或竖屏 ABroll 数据更优

则应把结论回流给：

1. `douyin-data-review-expert`
2. `策略优化记录`

而不是直接把一次性经验塞进本 Skill 正文。

---

## 十、禁止未授权降级

- ❌ 不做 `DESIGN.md / STORYBOARD.md / demo.html`
- ❌ 配置没确认就直接进生产
- ❌ HTML 段失败后改成静态页
- ❌ 数字人失败后改成静态图
- ❌ `demo.html` 与生产页不是同一套结构
- ❌ 继续使用绝对路径或外部旧技能路径作为主引用

---

## 十一、参考资料

### 1. 本技能内真源

- `references/shiguang-daily-dh-html.source.md`
- `references/frame-render-pitfalls.md` —— **逐帧渲染踩坑手册（做 HTML 段之前必读）**
  - 死帧：`masterTl.duration()` 只覆盖入场（常 1.2~2.8s），远短于镜头分配时长（5~7s），必须加 `addSustain()` 持续层铺满
  - `repeat:-1` 会让 `tl.duration()` 返回 `Infinity`，逐帧 `seek()` / `progress()` 全部失效，只能用有限次 yoyo
  - 渲染侧必须等比线性映射 `ratio = tlDur / alloc`，不能沿用「压进前 60%」的老写法
  - 截图必须 `page.screenshot({clip:{0,0,1920,1080}})`；`frame.screenshot()` 会被 viewport 裁成 1856×1044
  - `#topbar` 只能移出视口（`left:-9999px`），不能 `remove()` —— `updateUI` 会引用它
  - 「画面太空」用像素非白比统计判定，不要肉眼看 base64 缩略图（白底极简卡片正常值就只有 5%）
  - Edit 用函数头作 `old_string` 会静默吃掉函数头，改完内联 script 必须 `node --check` 预检
  - 沙箱下 `rm -rf` 可能被静默拦截（exit 0 但文件还在），删完要用 `ls | wc -l` + 时间戳双验
- `references/base-config/DESIGN.base.md`
- `references/base-config/STORYBOARD.base.md`
- `references/base-config/demo.base.html`
- `template.md`

### 2. 专家团通用真源

- `../../references/video-skill-routing.md`
- `../../references/video-production-playbook.md`
- `../../references/digital-human-config-package-spec.md`

---

## 十二、执行备注

如果后续还需要继续增强这条 Skill，应优先补：

1. 本技能内的 `examples/` 或 `references/`，而不是再回外部目录取用
2. 更明确的 HTML 组件清单
3. 更明确的封面与数字人质检清单

后续任何新增参考，也要先落入本技能目录，再在本文档中以相对路径引用。
