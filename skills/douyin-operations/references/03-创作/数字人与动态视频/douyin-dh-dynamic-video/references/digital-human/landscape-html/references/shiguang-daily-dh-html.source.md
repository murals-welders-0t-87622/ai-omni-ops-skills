---
name: shiguang-daily-dh-html
description: 拾光抖音日更数字人+HTML快剪技能。当用户或自动化任务需要把 16:00 生成的口播文案，在 18:30 阶段快速制作成「3 段数字人 + 2 段 HTML 动态 B-roll」拼接的抖音日更视频时触发。HTML 段与 talking-head-broll-video 的 B-roll 同管线同效果。成本低、速度快、质量稳定，适合单概念 AI 事件解读与概念科普。
agent_created: true
---

# 拾光·日更数字人 + HTML 快剪技能

> **Skill ID**: `shiguang-daily-dh-html`  
> **版本**: 1.0.0  
> **归属**: 拾光抖音短视频运营专家  
> **用途**: 把 16:00 生成的口播文案，在 18:30 阶段快速制作成「3 段数字人 + 2 段 HTML 动态 B-roll」拼接的抖音日更视频（HTML 段与 `talking-head-broll-video` 的 B-roll 同管线同效果）。  
> **平均耗时**: 30–90 分钟（视 TTS 与 RunningHub 排队情况而定）  
> **定位**: 默认日更通道。成本低、速度快、质量稳定，适合单概念 AI 事件解读 / 概念科普。

---

## 触发词

当用户或自动化任务出现以下任一意图时触发：

- "日更数字人视频"
- "快剪通道"
- "数字人 + HTML 视频"
- "shiguang-daily-dh-html"
- "18:30 默认视频制作"
- "5 段拼接视频"

---

## 前置依赖

| 依赖 | 说明 |
|------|------|
| `品牌运营助手` Skill / `mcp__ai-omni-ops-示例品牌` | 用于调用 TTS、RunningHub 数字人、设计工作台封面、素材库上传 |
| `拾光形象.png` | 数字人与封面垫图唯一来源，MD5: `a90907e6dd585c03b5d606522c079f60`，5,044,643 字节 |
| FFmpeg | 用于拼接、压制、校验；路径优先使用 `.workbuddy/tools/ffmpeg.exe` |
| Python 3.10+ | 执行脚本 |
| Playwright + Edge（venv python） | HTML B-roll 逐帧渲染（`render-frames-css.py`，与通道B 同一管线） |

---

## 输入契约

调用本技能时，必须提供以下结构化输入：

```json
{
  "date": "20260810",
  "title": "硅谷公司悄悄把 AI 底座换成了中国模型",
  "cover": {
    "main": "账单砍了六成八",
    "sub": "硅谷换底座",
    "tag": "拾光·AI大事件"
  },
  "script": {
    "p1_opening": "<speak>开头人物出镜文案，≤30秒</speak>",
    "p2_html1": "<speak>第一段 HTML 文案</speak>",
    "p3_middle": "<speak>中间人物出镜文案，≤30秒</speak>",
    "p4_html2": "<speak>第二段 HTML 文案</speak>",
    "p5_ending": "<speak>结尾人物出镜文案，≤30秒</speak>"
  },
  "html": {
    "p2": {
      "type": "concept_diagram",
      "slides": [
        {"title": "核心概念", "body": "...", "visual": "长条图"},
        {"title": "类比", "body": "...", "visual": "98号油 vs 92号油"}
      ]
    },
    "p4": {
      "type": "data_cards",
      "slides": [
        {"title": "份额变化", "body": "4.5% → 46%", "visual": "折线图"},
        {"title": "四格自查", "body": "...", "visual": "四格表"}
      ]
    }
  },
  "visual_style": {
    "theme": "dark_tech",
    "primary_color": "#2ed573",
    "accent_color": "#ff6b81",
    "bg_color": "#0a0e1a",
    "font_zh": "simhei.ttf",
    "font_en": "arial.ttf"
  },
  "upload": {
    "to_openclaw": true,
    "feishu_notify": true,
    "chat_id": "oc_[已隐去]"
  }
}
```

### 输入字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| `date` | 是 | 日期，用于创建 `创作文档/抖音/YYYYMMDD/` 目录 |
| `title` | 是 | 视频标题，用于 OpenClaw 视频作品元数据 |
| `cover.main` | 是 | 封面主标题，4–8 字，必须绑定视频核心记忆点 |
| `cover.sub` | 否 | 封面副标题，6–12 字 |
| `cover.tag` | 是 | 顶部胶囊标签，如「拾光·AI大事件」 |
| `script.*` | 是 | 5 段口播文案，每段必须用 `<speak>` 包裹，可含 `<break>` |
| `html.p2/p4` | 是 | 两段 HTML B-roll 规划，每段 1–5 镜，逐镜点名组件 ID |
| `html.*.type` | 是 | 内容类型：`concept_diagram` / `data_cards` / `timeline` / `comparison` / `checklist`（映射到通道B 组件命名空间） |
| `visual_style` | 否 | 默认暗色科技风 |
| `upload` | 否 | 默认上传 OpenClaw 并飞书通知东哥 |

---

## 输出契约

本技能执行完成后，在 `创作文档/抖音/YYYYMMDD/` 目录产出：

```
20260810/
├── 口播文案_*.md              # 最终口播文案（5段结构）
├── 每日计划_*.md              # 16:00 每日计划报告（含本技能调用标记）
├── cover.png                  # 1080×1920 竖版封面
├── part1_opening.mp3          # P1 TTS 音频
├── part2_html1.mp3            # P2 TTS 音频
├── part3_middle.mp3           # P3 TTS 音频
├── part4_html2.mp3            # P4 TTS 音频
├── part5_ending.mp3           # P5 TTS 音频
├── part1_opening.srt          # P1 字幕（备用）
├── ...
├── final.srt                  # 全片统一字幕（单一真源）
├── digital_human_1.mp4        # P1 数字人
├── digital_human_3.mp4        # P3 数字人
├── digital_human_5.mp4        # P5 数字人
├── html_video_1.mp4           # P2 HTML 动态 B-roll
├── html_video_2.mp4           # P4 HTML 动态 B-roll
├── final.mp4                  # 最终成片（1920×1080，H.264/AAC）
├── _delivery.json             # 交付清单与校验报告
└── tts_precheck.py            # 本次文案前置校验脚本
```

成功上传后额外返回：

```json
{
  "status": "success",
  "openclaw_video_work_id": "openclaw_video_work_xxx",
  "openclaw_material_ids": ["material_xxx", ...],
  "feishu_message_id": "om_xxx",
  "final_mp4_path": "D:/workbuddyproject/个人自媒体/创作文档/抖音/20260810/final.mp4",
  "duration_seconds": 245.6,
  "gates_passed": 5
}
```

---

## 核心流程

本技能把 18:30 的制作流程固化为 9 个阶段：

```
Stage 0: 前置校验 + 目录创建
Stage 1: 封面图生成
Stage 2: 5 段 TTS 语音合成（串行）
Stage 3: 3 段数字人视频生成（严格串行，并发=1）
Stage 4: 2 段 HTML 动态 B-roll 视频生成（与通道B 同管线）
Stage 5: 5 段视频拼接 + 字幕烧录
Stage 6: 交付前六步硬检查
Stage 7: OpenClaw 素材库 + 视频作品入库
Stage 8: 飞书通知东哥
```

> 🚨 **第零道工序 · 配置文档先于视频（2026-08-21 东哥硬性要求 · 最高优先级硬闸口）**
> 本技能 18:30 阶段**第一道工序必须是配置文档**，任何视频（通道 A 日更 / 通道 B 精品）都**禁止跳过配置文档直接进 Stage 1–8 生产**。固定顺序：
> 1. **分析报告**：参考视频分析 + 模仿思路（当东哥提供 `参考/*.mp4` 时必做）；
> 2. **`STORYBOARD.md`**：逐镜时间码 + 每镜「讲什么事」+ 元素 / B-roll 类型；**默认单镜 ≤5s，字幕字数多可延至 6–10s；同画面内字幕可滚动/逐句切换，不必画面切换才换字幕**；
> 3. **`DESIGN.md`**：像素级视觉真源，逐像素对标 `参考/DESIGN.md`（颜色 / 字号 / 几何 / 阴影 / 动效只读真源，不得自行估算）；
> 4. **`demo.html`**：≥5 个画面预览页（含顶部实色横带、主卡、字幕条、信息图组件等代表性镜）；
> 5. **东哥确认 `demo.html`**（配置确认闸）——确认前**禁止**调用 Stage 1 封面生成 / Stage 4 HTML 渲染 / 任何 compositions 生成与拼接。
> 凡出现「直接出视频、事后补文档」一律视为违规，配置作废重做。

> 📌 **像素级模仿参考视频的正确工作流（详见 agent 文档同节）**：①本环境模型**无法读图**，一律靠 ffmpeg 多帧抽帧 + PIL 客观像素统计（黑框位置 / 三区配色 / TOP5 主色），绝不可脑补颜色或把报错当"看过"；②多提取几帧识别参考里**多套模板**（封面/卡片/双栏/大色块/纯文字），不要只做一套；③`demo.html` 交东哥肉眼验收，模型不自判；④gpt-image-2.0 限流/回退「社媒轮播图」兜底时，绝不用 base64 兜底图、不降级 PIL，用 HTML/CSS 等价插画占位标注"待补"；⑤只套参考"横板框"语言到我们三区顶部，**不改整页画幅**（抖音必须竖版 9:16）。

---

## Stage 0: 前置校验 + 目录创建

### 0.1 创建日期目录

```python
OUT = f"D:/workbuddyproject/个人自媒体/创作文档/抖音/{date}"
os.makedirs(OUT, exist_ok=True)
```

### 0.2 文案前置校验（`tts_precheck.py`）

对 5 段文案执行以下校验，**任一失败必须回改文案，禁止继续**。

| 校验项 | 通过标准 | 失败处置 |
|--------|----------|----------|
| 字数-时长匹配 | 总中文字数 / 7.5 ≥ 目标时长 × 0.9 | 扩写文案 |
| 单句最大间隔 | 任意两个中文标点间中文字数 ≤ 12 | 拆分长句或加标点 |
| 短语内部切逗号 | 无「AI 大，模型」「训练模型，是一次性，投入」等模式 | 删除短语内逗号 |
| SSML break 数量 | 每段 `<break>` ≤ 8 个 | 删除冗余 break |
| 粘连风险 | `<break>` 前 4 字符内必须有中文标点 | 在 break 前补标点 |
| #47 合规 | 黑名单（关注/点赞/转发/评论/私信/进群/主页领取等）零命中 | 改为开放式收尾 |
| #33 境外限流 | 境外大模型（OpenAI/Claude/Gemini）不作主传播点 | 降级为背景衬底 ≤10% |
| 真实姓名 | 无「示例品牌」「东哥」等真实姓名 | 替换为「拾光」 |

### 0.3 网络代理清理

执行 MCP 调用或 lark-cli 前，必须清空沙箱代理：

```python
import os
for k in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
    os.environ.pop(k, None)
os.environ['NO_PROXY'] = '*'
```

---

## Stage 1: 封面图生成

> **视觉真源**：东哥认可的三张参考封面 ——
> - `cover_ai_20260815_v7.png`（DeepSeek 开源主题：黑底 + 荧光绿花字 + 代码背景 + 拾光右下）
> - `cover-1.png`（企业 AI 项目主题：黑底 + 橙黄渐变花字 + 数据流背景 + 拾光右下）
> - `cover.png`（免费 AI 时代结束主题：黑底 + 绿白渐变花字 + 金融 K 线背景 + 拾光右下）
>
> 所有抖音封面必须遵循这一风格：**暗色调科技/商业场景 + 超大 3D 花字主标题 + 拾光本人黑 T 恤口播形象居右下 + 顶部绿色胶囊标签 + 右下角行动/出品徽章**。

### 1.0 封面最高优先级铁律

| # | 铁律 | 说明 |
|---|---|------|
| 1 | 唯一通道 | `create_design_work(module="image", designType="品牌封面图", modelSelection="provider_runtime_image_duoyuanx_unified::gpt-image-2")` |
| 2 | 禁用字段 | **严禁用** `skillSlug="design-magazine-poster"` 等英文 slug，平台会回退默认 `design-social-carousel` 社媒轮播模板 |
| 3 | 品牌注入 | `injectBrandProfile` 必须显式传 `false`，否则真名会被注入 prompt |
| 4 | 垫图必传 | `referenceImage.dataBase64` 必须传拾光本人图，不能用路径字符串 |
| 5 | 真目视验收 | 下载后必须调用 Read 工具真看图，未看禁止报通过 |

### 1.1 视觉版式（9:16 竖版 1080×1920）

```
┌─────────────────────────┐
│  [绿色胶囊标签]            │  ← 顶部 y≈60-140
│                         │
│  超大 3D 花字主标题        │  ← 主标题区 y≈160-720，占画面上半 35-45%
│  （2-3 行，每行 2-5 字）   │
│                         │
│  副标题/解释语             │  ← y≈740-900，白色/浅灰
│                         │
│   背景元素    ┌───┐       │
│  （代码/K线/ │拾光│       │  ← 人物区 x≈520-1080, y≈950-1700
│   数据/图表）│本人│       │     宽度占画面 45-55%，黑T恤半身
│              └───┘       │
│            [右下角徽章]   │  ← y≈1750-1860
└─────────────────────────┘
```

**各元素规范**：

| 元素 | 规范 |
|------|------|
| **背景** | 纯黑/深灰黑（#050505 / #0a0e1a），带主题相关弱光元素；**严禁浅色学术笔记风** |
| **背景主题绑定** | 商业/定价 → 金融 K 线/账单数字；开源/模型 → 代码流/神经网络；企业落地 → 数据仪表盘/流程图 |
| **主标题** | 超大粗黑 3D 立体花字，2-3 行、每行 2-5 字，带发光描边，占画面上半 35-45% |
| **主标题颜色** | AI大事件/开源用荧光绿；商业/定价用橙黄渐变；企业落地用青蓝；免费/降价用绿白 |
| **副标题** | 主标题下方，白色/浅灰，6-12 字，字号为主标题 1/3-1/4 |
| **顶部标签** | 绿色圆角胶囊，`cover.tag`，如「拾光·AI大事件」「AI 商业·定价权」 |
| **右下角徽章** | 绿色圆角胶囊/矩形，文字如「拾光出品」「看懂一个概念」「免费」「¥0」 |
| **人物** | 拾光本人年轻中国男生、黑色圆领 T 恤、短发，面向镜头口播半身，居画面右下 1/3 |

### 1.2 调用路径

必须通过 `品牌运营助手` Skill → MCP `create_design_work`：

```json
{
  "module": "image",
  "designType": "品牌封面图",
  "modelSelection": "provider_runtime_image_duoyuanx_unified::gpt-image-2",
  "injectBrandProfile": false,
  "imageSize": "1080x1920",
  "referenceImage": {
    "fileName": "shiguang.png",
    "contentType": "image/png",
    "dataBase64": "<拾光形象.png 或 20260815/dh_P1_f0.jpg 原始字节 base64>"
  },
  "spec": "9:16 竖版抖音短视频封面 1080x1920。暗色调科技/商业场景，纯黑或深灰黑背景，背景含与主题相关的弱光元素。画面顶部绿色胶囊标签写\"{cover.tag}\"；画面上半 40% 用超大粗黑 3D 立体花字展示主标题\"{cover.main}\"，带发光描边和颜色渐变；主标题下方用白色副标题写\"{cover.sub}\"；画面右下角是拾光本人年轻男生黑T恤口播半身像，人物宽度占画面 45-55%；左下角或右下角加绿色圆角徽章写\"拾光出品\"或\"看懂一个概念\"。",
  "additionalInstruction": "【人物铁律】必须严格基于 referenceImage 中的拾光本人形象生成，保持完全一致的面部特征、黑色T恤、年轻中国男生口播姿态。严禁戴眼镜、严禁变发型、严禁话筒/录音设备/手持物入镜。\n【文字白名单】画面上只允许出现这4组文字：1)顶部绿色胶囊标签\"{cover.tag}\"；2)主标题\"{cover.main}\"；3)副标题\"{cover.sub}\"；4)右下角绿色徽章\"拾光出品\"或\"看懂一个概念\"。\n【文字黑名单】绝对禁止出现：示例品牌、东哥、WangXiaoDong、Xiaodong Wang、任何签名、任何水印、AI生成标识、任何与主题无关的文字。\n【构图铁律】主标题必须超大且占画面上半 35-45%，人物必须在右下 1/3，背景不能亮过主体。"
}
```

### 1.3 504 超时恢复

若 `create_design_work` 返回 504，**禁止切换工具**。立即调用 `get_recent_design_works` 找回 taskId，2–5 分钟后用 `get_task_detail` 重查，直到 `SUCCESS` 后从 `data.assetUrl` 下载。

### 1.4 封面校验（必须 Read 真目视）

下载后必须逐条确认，**任一不通过立即重跑**：

| # | 检查项 | 通过标准 |
|---|---|------|
| 1 | 人物身份 | 是拾光本人年轻男生、黑 T 恤、面部与参考图一致 |
| 2 | 人物完整性 | 无眼镜/变发型/话筒/录音设备/手持物 |
| 3 | 主标题 | 超大 3D 花字、占画面上半 35-45%、颜色符合主题、无乱码 |
| 4 | 副标题 | 在主标题下方、白色/浅灰 |
| 5 | 顶部标签 | 绿色胶囊、文字与 `cover.tag` 一致 |
| 6 | 右下角徽章 | 绿色圆角、文字在白名单内 |
| 7 | 背景 | 深色、主题相关、不亮过主体 |
| 8 | 文字黑名单 | 无真实姓名/水印/AI 生成标识/无关文字 |
| 9 | 主题绑定 | 主标题是视频核心记忆点，非技术代号 |
| 10 | 分辨率 | 1080×1920 竖版 |

### 1.5 输出

- 保存为 `创作文档/抖音/YYYYMMDD/cover.png`
- 同步到 OpenClaw 素材库：`create_openclaw_creative_material`（`workspaceScope="douyin"`）

---

## Stage 2: 5 段 TTS 语音合成

### 2.1 音色与参数

- 音色：带货阿豪
- `voiceId`: `4dce9769e3804e53aab4fc98eb138459`
- 语速：1.1
- **禁止传 `textType=ssml`**

### 2.2 提交方式

通过 MCP `manage_douyin_video_production`：

```json
{
  "section": "digital_human",
  "action": "create_speech_task",
  "voiceId": "4dce9769e3804e53aab4fc98eb138459",
  "payload": {
    "text": "<speak>...</speak>",
    "speed": 1.1
  }
}
```

### 2.3 串行提交

5 段 TTS 必须**一段一段顺序提交**，禁止并发。每段提交后拿到 taskId 再提交下一段。

### 2.4 结果下载

轮询 `get_speech_task(taskId)` 直到完成，从 `item.full.url` 下载 MP3，从 `item.subtitles` 提取 SRT 时间戳（后续合并统一字幕用）。

### 2.5 音频质量处理

TTS 默认输出为 `mp3 / 24000Hz / mono / 32kbps`，直接合并会卡顿。**合并到 HTML 视频时必须上采样**：

```bash
ffmpeg -i tts.mp3 -ar 44100 -ac 2 -c:a pcm_s16le tts_44k.wav
```

---

## Stage 3: 数字人视频生成（并发=1）

### 3.1 最高优先级铁律

> **RunningHub 数字人 API 并发数 = 1。**  
> 必须严格串行：提交第 1 段 → 轮询 SUCCESS → 下载 → 提交第 2 段。  
> 任何并发提交 = 全部报废，必须丢弃重来。

### 3.2 人物图上传金标准

IMAGE 节点（nodeId 444）**必须用 `upload` 对象传 base64 原始字节**：

```json
{
  "nodeId": "444",
  "fieldName": "image",
  "fieldType": "IMAGE",
  "upload": {
    "fileName": "shiguang.png",
    "contentType": "image/png",
    "dataBase64": "<原始字节 base64>"
  }
}
```

**禁止**：
- 保留旧 `fieldValue`（含 example.png / 旧 hash）
- 用 `localFilePath`
- 用 127.0.0.1:3011 鉴权 URL 直接当 fieldValue
- 用 DeferExecuteTool 手动粘贴大 base64

### 3.3 关键节点覆盖

- `nodeId 1583`（生成秒数）：必须显式设为 `"0"`（字符串零，代表整段音频）
- `nodeId 1606`（最大分辨率）：固定 1280
- `nodeId 1586`（帧率）：固定 30

### 3.4 状态查询

```
get_recent_tasks_summary → 找到最新 DOUYIN_RUNNINGHUB_APP 任务 id → get_task_detail(taskId)
```

读取 `data.taskStatus` 与 `data.outputJson.primaryResultUrl`。MCP 缓存批量刷新，耐心等待 2–3 分钟轮询。

### 3.5 下载后强制验证

每段 DH 视频下载后必须抽帧验证人物：

```bash
ffmpeg -i dh_X.mp4 -ss 00:00:01 -frames:v 1 dh_X_frame.jpg
```

确认帧中人物是拾光本人。任何陌生人/模板人物 → 作废重跑。

### 3.6 首尾卡顿修复

若 DH 段开头静音 / 结尾截断，按「数字人首尾卡顿修复 SOP」处理：

1. 检测前导静音：`ffmpeg -af silencedetect=noise=-30dB:d=0.15`
2. 裁头：删除前导静音（留 0.3s 呼吸缓冲）
3. 补尾：tpad 冻结末帧 + 从原 TTS 尾部补音频
4. 重算 SRT 前置延迟

---

## Stage 4: HTML 动态 B-roll 视频生成（2026-08-12 重构：与通道B B-roll 同管线同效果）

> **东哥 08-12 硬指令**：本技能的 HTML 段必须与 `talking-head-broll-video` 的 B-roll
> **做出来的效果一样**——同一套组件库、同一套设计令牌、同一种渲染管线。
> ❌ 旧的「PIL 静态幻灯片 + Ken Burns」方案**已作废**，禁止回退、禁止降级使用。

### 4.1 共用资产（与通道B 物理同源，禁止复制后改旧版）

HTML 段直接使用通道B 的 B-roll 资产（当日工作目录下的同名文件为准）：

| 资产 | 作用 |
|---|---|
| `design-tokens.css` | 暖纸底、墨色、品牌强调色、字号、画框令牌 |
| `_components.css` | 全部组件样式 + @keyframes（卡片网格/大数字/图表/流程/对照等） |
| `_shell.css` | 1920×1080 舞台 + 画框系统 |
| `binding.py` | 组件名 → 渲染函数注册表（缺项硬失败，禁兜底吞并） |
| `render-frames-css.py` | Playwright+Edge 逐帧渲染（纯 CSS 动画可被 PIN 捕获） |
| 六道门禁 + `_measure_dyn2.py` | 富度/组件/图表/遮挡/文字/scrim + 动态度量化 |

通道A 与通道B 的唯一区别是**结构与规模**，不是画质：

- 通道A：HTML 段为 FULL 全幅（数字人独立成段，B-roll 无小窗），每段 1–5 镜，
  组件数量可按文案规模精简；
- 通道B：A-roll 小窗 + B-roll 同屏混剪，59+ 镜完整分镜表。
- 背景、组件、动效、字体、卡片质感、门禁判据——**完全一致**。

### 4.2 生成流程

1. 按 16:00 计划的「HTML 内容规划」为每段写迷你分镜表（1–5 镜/段），
   逐镜点名组件 ID（与通道B 同一命名空间，如 `broll-hero.big-number`、
   `broll-charts.area-chart`），禁止只写"形式关键词"走通用模板。
2. 生成 `compositions/scene-XX.html`，`@import` 同一份 `design-tokens.css` /
   `_components.css` / `_shell.css`；**组件样式禁写在页内 `<style>`**。
3. `render-frames-css.py --force` 逐帧渲染（15fps 抽帧 → 30fps 输出）。
4. 过门禁：富度（B框 DOM ≥12 / `getAnimations()` ≥3 / `@keyframes` ≥2 / ratio ≥ 0.8）、
   组件覆盖 100%、动态度（lively ≥ 0.6 且 frozen ≤ 0.2）。任一不过禁止进拼接。

### 4.3 动效三条红线（与通道B 铁律 23–25 相同）

- **卡片/文字本身禁止位移/缩放/飘动**（08-11 东哥指令）；画面"活"靠卡片内
  功能性微动元素：图表线条流动、数据滚动、图标呼吸、进度条、扫描线、箭头等。
- **禁止全屏「背景忽明忽暗」类动效**（vignette 暗角呼吸 / 透明度脉冲 / 明度循环，
  08-12 东哥一票否决，属"为了动态而动态"）。
- 保底动效必须**真实 DOM 元素 + 纯 CSS @keyframes**；`feTurbulence` 噪声在
  headless Edge 不渲染，`::before/::after` 伪元素动画在 5fps 采样下易 aliasing。

### 4.4 时长精确匹配

HTML 视频总时长必须 ≥ TTS 音频时长。渲染输出略长时用 `-t {audio_duration}` 硬切到精确时长后进入拼接管线。

### 4.5 字幕安全区

HTML 场景文字最低 y 坐标 ≥ 200px，底部 100px 留给字幕（字幕在 Stage 5 统一烧录）。

### 4.6 同画面字幕滚动/切换（2026-08-22 东哥新增）

当单镜字幕字数 ≥40 字、念完需 5 秒以上时：
- **优先在同一视觉画面内滚动/切换字幕**，而不是把画面切分成多个 scene。
- 实现方式：在 `compositions/scene-XX.html` 的 `.subtitle-bar` 内用 CSS `@keyframes` 或 GSAP 时间线，按 TTS 句读节奏逐条淡入/淡出/上移替换；画面主体（主卡、信息图、数字人框）**保持静止不动**。
- 节奏：每句字幕出现 2.5–4 秒后换下一句；关键词显色下划线跟随当前句同步出现。
- 上限：单镜总时长仍 ≤10 秒；若 10 秒内仍念不完，则**必须拆镜**或精简文案。

### 4.6 两段画面互异

渲染完成后抽帧校验两段 HTML 画面差异 >2（PIL 96×54 diff），禁止两段同版式复用。

### 4.7 竖版 composition 页面硬规范（2026-08-21 新增）

> 适用于 `gen_comps_*.py` 直接生成 `compositions/scene-XX.html` 的日更管线（当前 08-21 实测方案）。

#### 背景色轮换

- **每次生成必须不同**：`gen_comps_*.py` 维护 `BG_THEMES` 色板，使用 `_theme_idx.txt` 计数器或时间哈希取模，禁止把 `#E9EDF3` 写死。
- 浅色学术笔记风可用背景色板（body 背景，白卡不变）：
  - 雾蓝灰 `#E9EDF3` / 暖灰米 `#F0EDE8` / 薄荷灰 `#E8F1EC` / 淡紫灰 `#EDEAF3` / 燕麦灰 `#F2EEE8` / 青灰 `#E7EFF3`
  - 🚨 **东哥指定参考模仿的视频（如 20260821 参考/*.mp4）背景统一为暖米底 `#f6f5ec`，不轮换、不写死上述色板**；其余普通视频才走轮换。该风格主语言为「黑粗边框圆角横板 + 荧光跳色 #c7ff2f/#76d5fe/#fe6449/#a588fd」，详见 agent 文档「参考视频设计模板（20260821）」。
- 日志必须输出本次主题名与色值。

#### 文字禁止溢出外框

- **subtitle-bar**：固定 `width:960px;height:150px;overflow:hidden`；`.sub` 必须 `word-break:break-all;overflow-wrap:break-word;` + `-webkit-line-clamp:2;max-height:130px;`。超长 TTS 字幕截断为 2 行，**禁止溢出白底圆角条**。
- **note-area**：固定 `width:560px;max-height:440px;overflow:hidden`；`.note-line` 必须 `word-break:break-all;overflow-wrap:break-word;` + `-webkit-line-clamp:2;max-height:134px;`。防止随手记与右下数字人框重叠。
- **mc-title**：必须 `word-break:break-all;overflow-wrap:break-word;` + `-webkit-line-clamp:3;`，防止顶破主图卡。
- **验收**：渲染后必须对 scene-24、scene-37 等长字幕典型镜抽帧目视；任何文字超出外框 = 不通过，回改 CSS 后重渲染。

---

## Stage 5: 5 段视频拼接 + 字幕烧录

### 5.1 拼接顺序（硬约束）

1. `digital_human_1.mp4`（P1 开头数字人）
2. `html_video_1.mp4`（P2 动态 HTML）
3. `digital_human_3.mp4`（P3 中间数字人）
4. `html_video_2.mp4`（P4 动态 HTML）
5. `digital_human_5.mp4`（P5 结尾数字人）

### 5.2 统一规格

所有段在 concat 前必须统一为：

- 分辨率：1920×1080
- 帧率：30 fps（与 DH 段一致，禁止混 25fps）
- 视频编码：H.264 / yuv420p
- 音频编码：AAC / 44100Hz / stereo / 192kbps

```bash
ffmpeg -i seg.mp4 -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p" -r 30 -fps_mode cfr -c:v libx264 -preset veryfast -crf 22 -c:a aac -b:a 192k -ar 44100 -ac 2 -pix_fmt yuv420p seg_normalized.mp4
```

### 5.3 中间数字人段左上角花字

仅 P3 中间数字人段叠加左上角花字：

```bash
drawtext=fontfile='C\:/Windows/Fonts/msyh.ttc':text='核心观点':x=90:y=95:fontsize=24:fontcolor=#2ed573:box=1:boxcolor=#0a0e1aCC:boxborderw=6,
drawtext=fontfile='C\:/Windows/Fonts/msyhbd.ttc':text='够用线':x=90:y=155:fontsize=46:fontcolor=white:box=1:boxcolor=#0a0e1aCC:boxborderw=10,
drawtext=fontfile='C\:/Windows/Fonts/msyh.ttc':text='企业AI新及格线':x=90:y=225:fontsize=26:fontcolor=#a0a8c0:box=1:boxcolor=#0a0e1aCC:boxborderw=6
```

### 5.4 统一字幕 SRT

- 必须用 TTS API 返回的 `item.subtitles[].startTime/endTime`，禁止均分
- 时间轴 offset 必须用 ffprobe 实测每段 mp4 真实时长累加，**绝不可用 TTS 音频时长**
- 字幕单行 ≤12 字，超过截断并加 `…`
- 任意时间点激活字幕条数 ≤1
- 全片使用**同一份 SRT**，DH 段与 HTML 段禁止各自生成字幕

### 5.5 字幕样式（金标准）

```
FontName=SimHei,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,
BackColour=&H66000000,BorderStyle=4,Outline=1,Shadow=0,
MarginV=8,MarginL=40,MarginR=40,Alignment=2
```

### 5.6 音频拼接断言

多路音频合并前必须先归一化到统一格式（pcm_s16le / 48000Hz / mono），合并后硬断言总时长：

```python
assert abs(output_dur - (a_dur + b_dur)) < 0.15
```

---

## Stage 6: 交付前六步硬检查

| # | 检查项 | 方法 | 通过标准 |
|---|--------|------|----------|
| 1 | 素材时序 | `ls -la --time-style=+%m-%d_%H:%M` | `final.mp4` mtime 晚于所有素材 |
| 2 | 画面冻结 | `ffmpeg -vf freezedetect=n=0.003:d=2.0 -f null -` | 0 处 ≥2s 冻结 |
| 3 | 字幕层 | 解析 SRT，逐时间点数激活条数 | ≤1 条；max_chars ≤12；无 `\n` |
| 4 | 画面差异 | PIL diff 96×54 缩略图 | 两段 HTML 画面差异 >2；DH 与 HTML 不同 |
| 5 | 段边界 | ffprobe 实测每段 mp4 时长累加 | 与 SRT offset 完全一致 |
| 6 | 音字同步 | 15 点 RMS+字幕双向核验 | 全部命中 |

**任一检查失败，禁止上传、禁止通知东哥。**

---

## Stage 7: OpenClaw 入库

### 7.1 上传素材

调用 `create_openclaw_creative_material`（`workspaceScope=douyin`）：

- 封面图（materialType=image）
- 音频（materialType=audio，5 段）
- 视频（materialType=video，`upload.dataBase64`）

### 7.2 创建视频作品

调用 `create_openclaw_video_work`（`workspaceScope=douyin`）：

```json
{
  "title": "...",
  "description": "...",
  "scriptContent": "完整口播文案",
  "coverImageUrl": "http://127.0.0.1:3011/...",
  "videoUrl": "http://127.0.0.1:3011/..."
}
```

### 7.3 发布会话（可选）

如需直接发布到抖音桌面端草稿，调用 `create_douyin_desktop_publish_session`：

```json
{
  "workspaceScope": "douyin",
  "workId": "openclaw_video_work_xxx"
}
```

---

## Stage 8: 飞书通知东哥

通过飞书固定会话发送：

- 视频标题与时长
- 核心概念一句话
- 封面/成片缩略图
- OpenClaw 作品链接
- 校验通过项
- 待东哥确认事项（如发布断链积压）

---

## 与精品通道 `talking-head-broll-video` 的关系（2026-08-12 重构）

| | 本技能（快剪通道） | `talking-head-broll-video`（精品通道） |
|---|---|---|
| 触发条件 | **文案简单**：单概念、AI 事件解读、概念科普（≤2 个核心点） | **文案复杂**：多概念并列、案例连连看、数据对比、深度专题、系列课 |
| 制作时长 | 30–90 分钟 | 2–5 小时 |
| 视觉形式 | **HTML 动态 B-roll（与右栏同一组件库/同一渲染管线）** | HTML 动态 B-roll、完整分镜表、预览页 |
| 画面结构 | 3 段数字人独立成段 + 2 段 FULL 全幅 HTML | 数字人 A-roll 小窗 + B-roll 同屏混剪 |
| 门禁数量 | 6 道 + 动态度门禁 | 6 道机械门禁 + 动态度门禁 + 预览确认 |
| 共享素材 | TTS、SRT、DH 段、封面、**B-roll 组件库** | TTS、SRT、DH 段、封面、**B-roll 组件库** |
| 决策入口 | 16:00 每日计划「视频制作通道选择」 | 16:00 每日计划「视频制作通道选择」 |

**切换规则（2026-08-12 东哥指令）**：
1. **按文案复杂程度二选一**：简单内容（单概念、事件解读、≤2 个核心点）走本技能；
   复杂内容（多概念并列/案例连连看/数据对比/深度专题）走 `talking-head-broll-video`。
2. **两通道产量比例目标 1:1**（按周统计）；当周偏向某通道时，后续选题优先补另一通道。
3. **HTML 段效果与通道B B-roll 完全一致**（见 Stage 4）；两通道的差异只在
   结构（分段式 vs 同屏混剪）与镜数规模，不在视觉质感。
4. 选择理由必须写进 16:00 计划报告，18:30 禁止临时切换。

---

## 错误处置与降级规则

### 严重错误（必须飞书报告东哥，等待决策）

| 错误 | 处置 |
|------|------|
| MCP 服务不可用（504/超时） | 飞书报告 → `get_recent_design_works` 回查 → 等待东哥 |
| RunningHub 超时/失败 | 飞书报告 → 等待东哥决策，**禁止**切换 Ken Burns/PIL 静态图/纯字幕（PIL 方案已作废） |
| 封面生成人物不一致 | 飞书报告 → 重跑或等待东哥决策 |
| 数字人段人物非拾光 | 该段作废重跑；连续失败则飞书报告 |

### 可自动重试的错误

| 错误 | 自动重试策略 |
|------|--------------|
| TTS 单段失败 | 重试 1 次，仍失败则飞书报告 |
| HTML 渲染单张失败 | 跳过该张，记录到 `_delivery.json` |
| OpenClaw 上传超时 | 重试 1 次，间隔 30 秒 |

### 严禁的未经授权行为

- 切换 TTS 引擎（如 Edge TTS / StepFun）
- 用静态图 / 纯字幕替代数字人
- 用 ImageGen / APIZ 替代 `create_design_work`
- 跳过 Stage 6 任意检查直接交付
- 18:30 阶段临时切换视频制作通道
- 🚨 跳过第零道工序配置文档（STORYBOARD.md / DESIGN.md / demo.html）直接进 Stage 1–8 生产，或东哥未确认 demo.html 就渲染

---

## 更新历史

- **1.0.0 (2026-08-10)**: 初始版本。固化 08-04 至 08-09 期间的 ffmpeg 管线、字幕铁律、Ken Burns 化、数字人首尾修复、素材上传流程。
- **1.1.0 (2026-08-12)**: 东哥指令重构——①Stage 4 弃用「PIL 静态幻灯片 + Ken Burns」，改为与 `talking-head-broll-video` B-roll 完全一致的 HTML 动态组件管线（共用 design-tokens/_components/_shell/render-frames-css/门禁）；②新增动效三红线（卡片文字静止、禁全屏背景忽明忽暗、保底动效必须真实 DOM 纯 CSS）；③通道选择改为按文案复杂度路由，两通道产量比例目标 1:1。
- **1.2.0 (2026-08-21)**: 东哥硬性新增「第零道工序 · 配置文档先于视频」硬闸口——任何视频第一道工序必须是「分析报告 → STORYBOARD.md → DESIGN.md → demo.html → 东哥确认」，禁止跳过配置文档直接进 Stage 1–8；东哥未确认 demo.html 前禁止渲染。新增「严禁跳过配置文档」红线。
- **1.3.0 (2026-08-23)**: 同步 56 镜成片东哥 10 轮反馈复盘（全文见专家主文档 `agents/shiguang-douyin-ops.md` 末尾「2026-08-23 关键经验沉淀」）——①配图比例必须贴容器（#81，cover 偏差 >40% 必切割）；②横版画图只用 `.mc-h-board` 横板卡（#84）；③嵌套 flex 必须显式 `flex-direction`（#85）；④**东哥最终决策 = 全部零动效**（画面级+元素级全静态，#86 最终版；语境为当批成片，恢复动效需先确认）；⑤动效清零只改源头函数不动调用点（#87）；⑥gpt-image-2 每张预扣 $0.10，开工前查余额（#82）。
