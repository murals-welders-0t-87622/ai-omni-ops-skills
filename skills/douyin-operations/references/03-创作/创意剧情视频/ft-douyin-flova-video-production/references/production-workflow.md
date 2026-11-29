# 执行链路：从需求到成片

Flova AI 平台（`mcp__flova__*`）的完整生产流程、工具调用顺序与报错处置。

---

## 1 工具全景

| 阶段 | 工具 | 用途 |
|---|---|---|
| **发现** | `skill_categories` | 拿分类 id 列表 |
| | `skill_feed` | 浏览分类下技能（**`page_size` ≤ 10**） |
| | `skill_get` | 读单个技能**完整定义**（选型定案前必做） |
| **装载** | `skill_install` / `skill_uninstall` | 装载/卸载技能到账号 |
| | `skill_copy` | 复制他人技能到自己名下（便于改提示词） |
| | `skill_create` / `skill_update` / `skill_delete` | 自建技能 |
| **项目** | `project_create` | 建项目 |
| | `project_info` / `project_list` | 查项目 |
| | `project_storyboard` | 读/写分镜 |
| | `project_document` | 项目文档 |
| | `project_resources` | 项目内资源清单 |
| | `project_branch` | 分支（做 A/B 版本） |
| | `project_restore_plan` / `project_restore` | 回滚 |
| **素材** | `upload_ticket` → `upload_complete` | 两步上传（先拿票再确认） |
| | `resource_info` | 查资源元信息 |
| **生成** | `run` | 发起生成 |
| | `run_status` | 轮询状态 |
| | `run_result` | 取结果 |
| | `run_resume` | 中途补输入后续跑（**不要重新 run 浪费额度**） |
| **交付** | `export_readiness` | 导出前检查是否就绪 |
| | `export_video` → `export_status` | 导出 |
| | `download_all` → `download_status` | 批量下载到本地 |
| **辅助** | `chat_history` / `chat_pending_actions` | 会话历史与待处理动作 |
| | `account_user` | 账号信息与额度 |

---

## 2 标准链路

```
Phase 0 选型
  skill_feed（分类浏览，page_size ≤ 10）
  skill_get（候选技能读完整定义 —— 画幅/字幕/素材硬约束只在完整定义里）
       ↓
Phase 1 准备
  project_create
  skill_install（如未装载）
  upload_ticket → upload_complete（图生类必需）
       ↓
Phase 2 生成
  run
  run_status（轮询；失败看错误码分流）
  run_result
       ↓
Phase 3 交付
  export_readiness（先检查，避免白等）
  export_video → export_status
  download_all → download_status
  present_files（附产出等级说明）
```

---

## 3 报错分流

| 症状 | 大概率原因 | 处置 |
|---|---|---|
| `run` 直接失败 | 缺必需素材（图生类未上传图） | 查技能定义的素材要求，补 `upload_ticket` |
| `run_status` 长期 pending | 队列排队 / 额度不足 | `account_user` 查额度；额度够就继续等 |
| 生成中断要求补输入 | 技能设计为多轮交互 | 用 `run_resume`；若 `pending_actions` 为空，则直接 `run`（不带 skill_id，纯文本反馈） |
| 提示词被拒 | 触发内容安全策略 | 检查是否含真人肖像、品牌商标、敏感题材 |
| 导出卡住 | 资源未就绪 | 先 `export_readiness` 确认，未就绪不要反复 `export_video` |
| **成片末句话没讲完** | **平台按画面时长导出，不保证音轨念完** | 比对旁白单轨 vs 成片时长；重建音轨 + `tpad` 尾帧延长（见第 7 节） |
| 下载 403 且返回 HTML | CDN 签名与请求路径绑定 | 用 `export_status`/`project_resources` 返回的 **URL 编码形式**，不要自己拼中文路径 |
| `skill_feed` 返回体报错/被转存 | `page_size` 太大或用了 `catch_all` 大页码 | 降到 ≤ 10 逐页翻；量大时派子代理执行 |

---

## 3.1 本地后期 ffmpeg 踩坑（反复踩，务必先读）

| 坑 | 现象 | 修法 |
|---|---|---|
| `subtitles` 未声明画幅 | 字幕跑到画面**顶部**、字号巨大被截断 | `force_style` 必须含 `PlayResX=<W>,PlayResY=<H>`，否则 libass 按默认 384×288 换算 |
| `drawtext` 字体路径含盘符 | 报 `No option name` | 冒号转义：`C\:/Windows/Fonts/msyh.ttc` |
| 白字叠亮背景（晴空/白云） | 文字被吃掉不可读 | 加 `box=1:boxcolor=black@0.30:boxborderw=26` 半透明底衬 |
| `crop` 用 `t` 做宽高表达式 | `Error when evaluating the expression` | `crop` 的 w/h 在**配置阶段**求值，`t` 不可用 → 改用 `zoompan`（`z` 表达式逐帧求值，但用帧号 `on` 而非 `t`） |
| `tpad` 放在 `subtitles` 之后 | 延长段无字幕/文字层 | `tpad` 必须在文字层**之前**，否则字幕按原时长渲染 |
| `fade` 放在文字层之后 | 画面渐暗时**片尾文字跟着一起黑掉** | `fade` 必须在 `subtitles`/`drawtext` **之前**（详见 3.2 节） |
| 平台混音贴顶 | 抖音二压后削峰爆音 | 平台导出常见 max 仅 -0.5dB → 整体 `volume=-2.5dB` + `alimiter limit=0.9`，留 ≥2dB 余量 |
| bash `&` 与 `cd` 混用 | 并行下载只有第一条进了目标目录 | 用变量存绝对路径，`&&` 串行；不要 `cd X && a & b &` |
| bash brace 展开未生效 | `mkdir -p "a/{b,c}"` 生成字面目录 `a/{b,c` | 引号内 brace 不展开 → 拆成多个 `mkdir -p` 或去掉引号 |
| `cp -r node_modules` 超时 | 上百个包逐文件复制，2 分钟内跑不完 | Windows 用 PowerShell `New-Item -ItemType Junction`；bash 的 `mklink` 转义易失败 |

---

## 3.2 滤镜链顺序 = 图层叠放顺序（决定谁被影响）

**`-vf` 是串行管道，写在后面的滤镜作用在前面的输出上。**
所以「顺序」不是风格问题，而是决定**哪些元素会被后续处理影响**的硬约束。

**标准顺序（片尾渐暗收尾场景）**：

```
tpad（延长）→ zoompan（推近）→ fade（渐暗）→ subtitles（字幕）→ drawtext（片尾文字）
```

| 约束 | 原因 |
|---|---|
| `tpad` 在文字层之前 | 否则字幕按原时长渲染，延长段无文字 |
| `fade` 在文字层之前 | 文字叠在**已暗化**的画面上 → 画面全黑而文字仍亮 |
| `fade` 在 `zoompan` 之后 | 顺序无强制要求，但放后面语义更清晰（先动再暗） |

**典型需求 → 顺序对照**：

| 需求 | fade 位置 |
|---|---|
| 画面渐暗，**片尾文字保持亮**（常见收尾） | `fade` 在文字层**之前** |
| 整体淡出，文字也一起消失 | `fade` 在文字层**之后** |

> Remotion 同理：**滤镜链顺序 = DOM 顺序**。渐暗遮罩组件必须写在文字层组件**之前**。

**验证方法（必做，肉眼看联络表不足以判定）**：

分离测量「背景区亮度」与「文字区峰值亮度」——
背景取避开文字带的区域算均值，文字取文字带内**最亮的 0.3% 像素**均值（即白字笔画）。

```
时间     背景亮度   文字峰值
23.0s     176.1     254.6    ← 渐暗起点
24.4s      53.5     254.3    ← 暗化中
25.0s       0.0     253.9    ← 背景全黑、文字仍亮 ✅
```

判据：**背景单调降至 0，文字峰值恒定不变** → 顺序正确。
若文字峰值同步下降 → `fade` 位置错了。

另需回归检查：`fade` 之前的画面段与原片逐帧比对，中部差异应 <3.5（仅编码噪声），
确认渐暗没有波及正片。

---

## 3.3 平台 TTS 输出源头削峰（必查，不修会爆音）

**现象**：`create_speech_task` 返回的 wav，**32 位原始文件的峰值就已达满幅**。

实测（品牌 IP 克隆音色，speed 0.92）：

```
narration_raw.wav  sampwidth=4 (32bit)  peak=2147483648  clipped=1484 (0.2465%)
转 16bit 后        peak=32768（溢出）    clipped=2293 (0.1905%)
volumedetect       mean=-16.1dB  max=0.0dB   ← max 0.0 就是削峰信号
```

这**不是本地转码造成的**，是服务端行为。直接进成片会在响亮音节上爆音。

### 检测（一行判定）

```bash
ffmpeg -i x.wav -af volumedetect -f null /dev/null 2>&1 | grep max_volume
```

`max_volume: 0.0 dB` → 必然削峰。再用 Python 数削平样本确认严重程度：

```python
import wave, struct
w = wave.open('x.wav','rb'); d = w.readframes(w.getnframes())
sw = w.getsampwidth()
fmt, mx = ('<%di', 2**31-1) if sw == 4 else ('<%dh', 32767)
s = struct.unpack(fmt % (len(d)//sw), d)
print('clipped', sum(1 for v in s if v >= mx-1 or v <= -mx))
```

### 修复链（顺序不可换）

```bash
ffmpeg -i raw.wav -af "
  adeclip=window=55:overlap=75:arorder=8:threshold=10:hsize=1000:method=add,
  volume=-3.0dB,
  highpass=f=70,
  alimiter=limit=0.89:level=disabled
" -ac 1 -ar 48000 -c:a pcm_s16le narration.wav
```

| 步骤 | 作用 |
|---|---|
| `adeclip` | 用自回归模型重建被削平的波形顶部（必须**第一步**，在降增益前做） |
| `volume=-3.0dB` | 拉出净空，避免后续处理再次贴顶 |
| `highpass=f=70` | 去掉 TTS 常见的低频隆隆声 |
| `alimiter=limit=0.89` | 兜底限幅到 −1.0 dB 附近 |

修复效果验收：

| 指标 | 修复前 | 修复后 | 判据 |
|---|---|---|---|
| mean_volume | −16.1 dB | −19.1 dB | −16 ~ −20 dB |
| max_volume | 0.0 dB | −2.1 dB | **≤ −2 dB**（留抖音二压余量） |
| 16bit 削峰样本 | 2293 | **0** | 必须为 0 |

### ⚠️ 不要靠「重跑一次 TTS」解决

实测同一段文本换 speed 重跑，削峰率反而更高（0.2465% → 0.3805%）。
削峰是该音色 + 该文本组合的固有输出特征，**只能靠 declip 修**。

---

## 3.4 ⭐ 人物 IP 视频的面部保护区（版式硬约束）

**铁律：IP 人物视频中，面部不可被文字或压暗层覆盖。**

踩坑实录：竖屏 IP 口播片，主标题按常规排在 `top: safeTop`，
渲染出来正好压在人物面部上，人物辨识度大幅下降 —— IP 内容里这是硬伤，
因为**观众记住的是脸，不是文案**。

### 竖屏 1080×1920 分区表

| 区域 | y 范围 | 用途 | 压暗层 |
|---|---|---|---|
| 顶部安全区 | 0 – 330 | 短标题 / 署名（**单行**） | 窄 scrim，从上往下渐隐 |
| **面部保护区** | **330 – 780** | **禁止放任何文字** | **不覆盖** |
| 下半信息区 | 800 – 1640 | 主文案、数据卡、大数字 | 大 scrim，从下往上渐隐 |
| 字幕区 | 1640 – 1800 | 句级字幕 | 字幕自带底衬 |
| 底部安全区 | 1800 – 1920 | 留平台交互条 | — |

### 实操要点

1. **文字一律排下半部**，用 `bottom` 定位而非 `top`
2. **scrim 分两段**，中间留空：
   - 顶部：`top=0, height=330, dir="down"`
   - 底部：`top=800, height=1120, dir="up"`
3. **信息密度高的镜头**（如双栏数字对比）用「人物让位」：
   标题排顶部窄带，数据卡排下半部，面部区自然留干净
4. 大数字体量要压缩：竖屏 210px 的 hero 字号在下半部放不下双栏 → 降到 168px

### 双层压暗的量化控制

图内预处理 + 渲染期色罩会**叠加**，容易把面部压死。

| 层 | 初版（过暗） | 修正 |
|---|---|---|
| 图内预处理 | `brightness=-0.10:saturation=0.75` | `brightness=-0.06:saturation=0.86` |
| 渲染期 Grade | `multiply` opacity `0.30` | `multiply` opacity **`0.18`** |

**判据**：面部区（取 x 0.30–0.70 / y 0.14–0.34）灰度均值应 ≥ 110。

```bash
ffmpeg -v error -i x.png -vf "crop=iw*0.40:ih*0.20:iw*0.30:ih*0.14,format=gray" \
  -f rawvideo - | python -c "import sys;d=sys.stdin.buffer.read();print(sum(d)/len(d))"
```

低于 110 说明压过头，减 Grade 强度而不是减图内预处理（预处理还要负责背景延展的一致性）。

---

## 3.5 3:4 原图适配 9:16 竖屏（不裁人物）

AI 生成的人像常是 3:4（如 1296×1728），竖屏需要 9:16。
**直接 `crop` 会裁掉头顶或下半身**。用模糊自身延展补足：

```bash
ffmpeg -i src.png -filter_complex "
  [0:v]scale=1080:-1[fg];
  [0:v]scale=1080:1920:force_original_aspect_ratio=increase,
       crop=1080:1920,boxblur=40:2,
       eq=brightness=-0.06:saturation=0.86[bg];
  [bg][fg]overlay=(W-w)/2:(H-h)/2
" -frames:v 1 out_916.png
```

原理：同一张图放大填满 9:16 → 重模糊 → 作背景；原图等宽居中叠上去。
上下补的是自身色调的虚化延展，观感自然，且**不引入任何新内容**（无 AI 幻觉风险）。

---

## 4 素材上传两步式

Flova 上传不是单次调用：

```
1. upload_ticket   → 拿到上传凭证（含目标地址与 resource 占位）
2. （实际传输二进制）
3. upload_complete → 确认完成，拿到可用的 resource id
```

**注意**：本地文件路径不能直接当参数塞给 `run`，必须先走完上传拿到 resource id。

---

## 5 分镜与分支

- **`project_storyboard`**：多镜头项目可以先读出分镜，改单镜提示词再重跑，比整片重生成省额度
- **`project_branch`**：要做 A/B 两版风格时开分支，不要在同一项目上反复覆盖
- **`project_restore_plan` → `project_restore`**：改坏了先看恢复计划再执行回滚

---

## 6 额度纪律

- 生成前用 `account_user` 确认额度，长任务跑一半没额度最亏
- 单镜重跑优先于整片重跑（走 `project_storyboard`）
- 中断续跑用 `run_resume` 而非重新 `run`
- 探索期用短时长/低分辨率试风格，定稿再跑完整版

---

## 7 产出定级（交付必做）

| 等级 | 判据 | 后续 |
|---|---|---|
| **A 可直接发布** | 画幅对、无中文乱码、时长匹配投放位、**旁白末句完整** | 直接发 |
| **B 需轻加工** | 画面可用，缺字幕或需裁画幅 | 交后期 |
| **C 仅作素材** | 横屏需竖屏用 / 含乱码 / 时长不匹配 | 当背景层或 B-roll 进剪辑工程 |

定级要在交付时明说，不要让用户自己发现产出用不了。

---

## 8 外部音轨重建（保留原音但需要更长/更完整时）

外部平台把旁白和 BGM 混在一条轨里，无法直接分离。
但只要能拿到**旁白单轨**和 **BGM 单轨**（`project_resources` 通常都给），
就能逆推出平台的混音参数，从而重建一条更长、更完整的音轨。

**适用场景**：
- 末句被导出时长截断，需要把话讲完
- 需要延长片尾，BGM 要自然续下去而不是硬切
- 想微调 BGM 音量但保持整体听感

**不适用**：音色本身要换（那是重铺，不是重建）。

### 逆推步骤

```
1. 找旁白静音间隙（BGM only 区）
   在旁白单轨上跑 RMS，取能量极低的若干区间
   ⚠️ silencedetect 在已混 BGM 的轨上完全失效（无静音段），必须用旁白单轨

2. 在这些区间比对：成片 RMS − BGM单轨 RMS = BGM 增益
   多取几段求均值；若某段 std 异常大说明该段其实含人声，剔除

3. 扫描验证：用 旁白 + BGM×g 重建，g 从 -6dB 到 0dB 步进
   取「包络相关」峰值对应的 g

4. 用同一套参数重混，旁白用完整长度，BGM 按目标长度取并在尾部淡出
   amix=inputs=2:duration=longest:normalize=0   ← normalize=0 很关键，
   否则 amix 会自动衰减各路（默认按输入数平均），与平台的 sum 行为不一致
```

### 验收：只看包络相关

| 指标 | 阈值 | 说明 |
|---|---|---|
| **包络相关** | **> 0.95** | 唯一可信的听感度量 |
| 样本级相关 | **忽略** | AAC 有损重编码 + 独立源相加 → 相位必然不同，为负是正常的 |

> 本片实测：逆推得 BGM `-4.0dB`，重建后包络相关 **+0.9682**，听感与原混音一致。
> 若只看样本级相关（-0.145）会误判"重建失败"，退回去打补丁——那是错的。

### 配套的画面延长

```
tpad=stop_mode=clone:stop_duration=N     冻结尾帧补足时长
zoompan z='1+0.015*clip((on-起始帧)/延长帧数,0,1)'   极缓推近，避免"播放器卡住"观感
```

推近幅度守铁律上限（scale ≤ 1.08）；本片只用 1.5%，静谧感不破。
`zoompan` 前先 `scale` 超采样一次，避免推近时出现锯齿。
做完务必验证**前段画面未被误缩放**（与原片逐帧比中部区域，差异应 < 1）。
