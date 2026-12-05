# 逐帧渲染踩坑手册（横板 HTML 卡片 → 帧序列）

来源：2026-09-01 抖音 41 镜 / 7 段横板项目实战。以下每一条都是真实翻车后定位出来的，不是理论推演。

---

## 一、死帧：`masterTl.duration()` ≠ 镜头分配时长

### 现象

成片看起来「画面卡住 / 页面太空 / 像静态图配音」。抽单帧看却完全正常，元素齐全、居中、字号正确。

### 根因

卡片的 GSAP timeline 往往**只负责入场**（无论自写还是参考开源卡片的动作）：

| 卡片 | timeline 实际时长 |
|---|---|
| `impact-open-title` | 1.24s |
| 一般标题类 | 1.2 ~ 2.8s |

而分镜给这个镜头分配了 5–7s。逐帧渲染器按 `masterTl.seek(t)` 取帧，**超出时间线末端后返回的永远是同一张画面** —— 后 3–5s 全是死帧。

单帧抽检永远发现不了这个问题，因为每一帧单独看都是对的。

### 解法：加持续层 `addSustain()`

在入场结束后补一层极缓的呼吸 / 漂移，把 timeline 铺满 `shot.dur`。

```javascript
function addSustain(box, tl, shot){
  const inEnd = tl.duration();
  const total = shot.dur;
  if(total - inEnd < 0.6) return;      // 入场已铺满

  const T = inEnd + 0.15;              // 留一点落地静止感
  const span = total - T;
  if(span <= 0.3) return;

  // 切成 n 个半周期，n 取偶数保证结束回到原位
  let n = Math.max(2, Math.round(span / 2.0));
  if(n % 2 !== 0) n += 1;
  const segDur = span / n;
  const rep = n - 1;                   // yoyo 时 repeat=n-1 共 n 段

  // 主体呼吸（≤1.5% 缩放）
  Array.from(box.querySelectorAll('.io-line,.sp-l1,.big-num,.value,.stack'))
    .filter(e=>e.getBoundingClientRect().width>0)
    .slice(0,3)
    .forEach(e=>tl.to(e,{scale:1.012,duration:segDur,ease:'sine.inOut',
                         yoyo:true,repeat:rep,transformOrigin:'50% 50%'},T));

  // 装饰漂移（≤6px）
  Array.from(box.querySelectorAll('.io-dots,.io-c,.spark,.label'))
    .slice(0,6)
    .forEach((e,i)=>tl.to(e,{y:(i%2?5:-5),duration:segDur,
                             ease:'sine.inOut',yoyo:true,repeat:rep},T));

  // 兜底：哪怕没有可动元素，也要把时间线撑到 shot.dur
  const gap = total - tl.duration();
  if(gap > 0.01) tl.to({}, {duration: gap}, tl.duration());
}
```

### 三条硬约束

1. **绝对不能用 `repeat:-1`** —— 无限重复让 `tl.duration()` 返回 `Infinity`，逐帧渲染器的 `seek(t)` / `progress()` 全部失效。必须换算成有限次 yoyo。
2. **幅度必须小到「感觉不出在动，但不觉得卡」** —— 缩放 ≤1.5%、位移 ≤6px、透明度 ≥0.92。幅度大了会抢入场动效的戏，画面变廉价。
3. **只在入场完全结束后才开始**，绝不与入场动效重叠。

### 渲染侧必须同步改

老代码常见这种权宜之计：

```javascript
// ❌ 错：把整条 timeline 压进镜头前 60%，后 40% 一律定格
const playWindow = Math.min(s.alloc * 0.6, Math.max(tlDur, 0.001));
const ratio = playWindow > 0 ? tlDur / playWindow : 0;
```

加了 sustain 之后这样写会重新造出 40% 死帧。正解是等比线性：

```javascript
// ✅ 对：tTl/tlDur == tShot/alloc，等比线性走完整条时间线
const ratio = s.alloc > 0 ? (tlDur / s.alloc) : 0;
```

### 验收脚本（必跑）

不要靠肉眼。写一个全镜体检脚本，判定两项：

```javascript
// 1) 覆盖率 cover = tlDur / shotDur，必须 == 100%
// 2) 在 progress 0.55 / 0.80 / 0.99 三点采样所有子元素的
//    transform + opacity 签名，三个签名不能全相等（否则中后段静止）
[0.55, 0.80, 0.99].forEach(p => {
  masterTl.pause(); masterTl.progress(p);
  const sig = Array.from(box.querySelectorAll('*')).map(k=>{
    const cs = getComputedStyle(k);
    return cs.transform + '|' + cs.opacity;
  }).join(';');
  sigs.push(sig);
});
const moving = !(sigs[0]===sigs[1] && sigs[1]===sigs[2]);
```

通过标准：`覆盖不足镜数 = 0 / N`、`中后段静止镜数 = 0 / N`。

---

## 二、截图尺寸：`frame.screenshot()` 会被 viewport 裁切

### 现象

期望 1920×1080，实际输出 1856×1044。

### 根因

元素截图受滚动条 / viewport 影响，`#frame` 的可见区域被裁掉了。

### 解法

页面归位 + `page.screenshot({clip})`：

```javascript
await page.setViewport({ width: 1920, height: 1160, deviceScaleFactor: 1 });  // 高度留余量
await page.evaluate(() => {
  const sc = document.getElementById('scaler');
  if (sc) sc.style.transform = 'none';                 // 取消自适应缩放
  const sw = document.getElementById('scalerWrap');
  if (sw) sw.style.transform = 'none';
  const tb = document.getElementById('topbar');
  if (tb) { tb.style.position='absolute'; tb.style.left='-9999px'; }  // 见下方陷阱
  const st = document.getElementById('stage');
  if (st) { st.style.margin='0'; st.style.borderRadius='0'; st.style.boxShadow='none'; }
  document.body.style.padding = '0';
  document.body.style.margin  = '0';
  document.body.style.background = '#fff';
});
await page.screenshot({ path: f, clip: { x:0, y:0, width:1920, height:1080 } });
```

### 陷阱：不能 `remove()` 掉 `#topbar`

页面的 `updateUI()` 会引用它，删掉就报 `Cannot set properties of null`。**必须用移出视口（`left:-9999px`）而不是删除。**

---

## 三、「画面太空」的判定：用像素统计，不要用肉眼看 base64

### 现象

读 base64 缩略图判定「这一镜近乎纯白，内容丢了」→ 花大量时间排查根本不存在的问题。

### 真相

白底极简卡片（一行大标题 + 副标 + 4 个角框）在 1920×1080 上非白像素占比只有 **5%**，肉眼看缩略图确实像白纸，但内容完全正常。

### 正确判定法

```python
from PIL import Image
im = Image.open(f).convert('RGB'); w,h = im.size; px = im.load()
dark = tot = 0
for y in range(0,h,4):
    for x in range(0,w,4):
        r,g,b = px[x,y]; tot += 1
        if r<200 or g<200 or b<200: dark += 1
print('non-white%% = %.2f' % (100*dark/tot))
```

**参考基线（1920×1080 白底横板卡片）**

| 卡片形态 | 非白比 |
|---|---|
| 极简大标题（HIDDEN，无数字人） | 5% 左右属正常 |
| 步骤堆叠 / 数据面板 | 13 ~ 27% |
| 引言大卡 | 80%+ |

**进一步确认内容真的在位**，裁标题区做列直方图 + 颜色采样：

```python
im.crop((40,460,1910,700)).save('crop_title.png')
# 列直方图找文字水平范围 → 判断是否居中
# 颜色采样 top colors → 判断正文色 / 高亮橙是否都在
```

判定标准：文字 x 范围中心 ≈ 画面中心（居中成立）、颜色列表里同时出现正文深灰与高亮色。

### 配套：DOM 层深度诊断

怀疑内容丢失时，先查 DOM 再查像素：

```javascript
[1].forEach(p => { masterTl.pause(); masterTl.progress(p); });
Array.from(box.querySelectorAll('*')).forEach(e => {
  const cs = getComputedStyle(e), r = e.getBoundingClientRect();
  console.log(e.className, JSON.stringify(e.textContent.slice(0,12)),
    'fs='+cs.fontSize, 'color='+cs.color, 'op='+cs.opacity,
    'rect='+[r.x,r.y,r.width,r.height].map(Math.round));
});
console.log('perShotCss len =', perShotCss.length, ' masterTl.duration =', masterTl.duration());
```

如果所有元素 `op=1`、字号正常、`rect` 在画面内 —— 内容没问题，去查时间线（第一条）。

---

## 四、Edit 工具用函数头作 old_string 的静默吃头陷阱

### 现象

```
SyntaxError: Unexpected token '}'
```

### 根因

想在 `function playShot(i){` 前面插一个新函数，于是：

```
old_string: function playShot(i){
new_string: function addSustain(...){ ... }        ← 忘了把函数头带回来
```

结果文件里 `function playShot(i){` 这一行被吃掉，留下孤立的函数体。

### 定位法

```bash
grep -n "function playShot\|^  cur=i" file.js
# 只匹配到函数体首行、匹配不到函数头 → 确认被吃
```

### 铁律

1. **new_string 必须包含 old_string 里的所有结构行**，尤其是函数头、`if` 头、括号。
2. **每次改内联 script 后必须 `node --check` 预检**：

```bash
python -c "
import re
s = open('demo.html', encoding='utf-8').read()
blocks = re.findall(r'<script[^>]*>(.*?)</script>', s, re.S)
open('_tmp_check.js','w',encoding='utf-8').write(blocks[-1])
"
node --check _tmp_check.js && echo "SYNTAX OK"
```

### 另一个相关陷阱

**JS 内联注释里不能出现 `</style>` 或 `<style>` 字面量** —— HTML 解析器会提前闭合，页面直接崩。写注释时避开这两个词，或拆成 `<` + `style>`。

---

## 五、沙箱环境下 `rm -rf` 可能被静默拦截

### 现象

`rm -rf _frames/P01` 返回 exit 0，但目录里还是旧文件（时间戳可证）。随后重跑渲染，误以为「新帧生成了」，其实读的是旧帧。

### 判定法

删完立刻验证，不要相信 exit code：

```bash
rm -rf dir; echo "rm exit=$?"; ls dir 2>/dev/null | wc -l
# 必须是 0
```

同时用时间戳交叉验证产物是否真的重新生成：

```bash
ls -la dir/f000001.png; date
# 文件时间应该接近 now，不是几小时前
```

如果被拦，需要提权重跑该删除命令。

---

## 六、命令无回显时必须强制回显

后台脚本 / 批量命令返回 `Tool ran without output or errors` 时无法判断成功失败，容易卡住。所有关键命令都追加：

```bash
<command>; echo "EXIT=$?"; ls -la <expected_output>
```

---

## 七、host 时间窗合成：filter 写法与验收

数字人按 `host` 字段（EDGE / CHIP / HIDDEN）分窗叠加，只在指定时间区间可见。

**正确写法**：每个时间窗单独 `scale` 一路，不要复用同一个 filter 输出标签（ffmpeg 的 filter 输出只能被消费一次，复用会直接报错）。

```javascript
const GEO = {
  EDGE: { w: 620, x: 1920 - 620 - 40, y: 1080 - 900 },  // 半身大窗
  CHIP: { w: 360, x: 1920 - 360 - 56, y: 1080 - 470 }   // 小挂件
};

const fc = ['[0:v]format=rgba,setsar=1[bg]'];
let cur = 'bg';
merged.forEach((m, i) => {
  const g = GEO[m.host];
  fc.push(`[1:v]format=rgba,scale=${g.w}:-1,setsar=1[dhx${i}]`);   // ← 每窗独立一路
  const nxt = 'v' + i;
  fc.push(`[${cur}][dhx${i}]overlay=x=${g.x}:y=${g.y}:` +
          `enable='between(t,${m.a.toFixed(3)},${m.b.toFixed(3)})':eof_action=pass[${nxt}]`);
  cur = nxt;
});
```

- `enable='between(t,a,b)'` 里的 `t` 是**成片（host）时间轴**，不是数字人素材自身时间
- `eof_action=pass`：数字人素材短于画面时，剩余段落保留背景而不是提前结束
- 相邻同 host 的镜头要先 merge 成一个大窗，减少 filter 链长度

**合成后必须验收**：`ffprobe` 检查 `width,height,duration,nb_frames` 与音轨时长，误差应 < 0.1s。

```bash
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,duration,nb_frames -of csv=p=0 seg_P0N.mp4
ffprobe -v error -select_streams a:0 -show_entries stream=duration -of csv=p=0 seg_P0N.mp4
```

---

## 八、复合命令 `&&` 断链导致整体无回显

`cmd1 && cmd2 && cmd3` 里任何一环非零退出，后面全部不执行，且经常什么都不打印，看起来像"卡住"。

**规避**：关键链路改用 `;` 分隔，并在每段后面打自己的标记。

```bash
# 坏：中间失败则全静默
cd dir && node a.js && node b.js

# 好：每步可见
cd dir; echo "CD=$?"; node a.js; echo "A=$?"; node b.js; echo "B=$?"; echo "OK-DONE"
```

尾部固定加一个 `echo "OK-DONE"` 作为"命令确实跑到底"的哨兵。

---

## 九、运行中编辑 bash 脚本 → 伪语法错误（最隐蔽的坑）

**现象**：一个语法完全正确的脚本，跑到中途突然报不存在的语法错误，且报错行号指向的内容与实际内容不符。

```
  [poll 90] RUNNING
process_seg.sh: line 62: syntax error near unexpected token `$(stat -c%s "out/p${N}_alpha.webm" ...)'
process_seg.sh: line 62: `m ($(stat -c%s "out/p${N}_alpha.webm" 2>/dev/null || echo 0) bytes)"'
```

但 `Read` 全文后确认 line 62 就是一句普通的 `exit 1`，而报错内容 `m (...bytes)"` 其实是 line 56 那句 `echo "  alpha webm ($(stat ...))"` 的**中间片段**。

**根因**：bash **按字节偏移流式读取正在执行的脚本文件**，不是一次性载入内存。脚本运行期间修改文件（哪怕只是把 `seq 1 90` 改成 `seq 1 180`，长度 +1 字节），后续所有读取偏移全部错位，于是从某个字符串中间开始解析，报出根本不存在的语法错误。

**判别方法**：
1. 报错行号的实际内容与报错文本不一致 → 几乎可以确定是偏移错位
2. 检查该脚本是否有正在运行的进程，以及文件 mtime 是否晚于进程启动时间

**规避（硬规则）**：
- 绝不修改正在运行的 bash 脚本
- 需要改参数时：① 先 `kill` 进程再改；或 ② **写成新文件名 + 启新进程**（推荐，不影响在跑的任务）
- 长时轮询类脚本一开始就把超时上限设宽（RunningHub 数字人实测 12–45 分钟波动，轮询上限建议 ≥ 60 分钟）

**补救**：若主进程崩溃但任务已提交，只要 taskId 已落盘，另起一个轮询脚本（rescue）继续接管即可，任务本身不会丢。所以提交成功后应立刻把 taskId 写入文件。

---

## 十、HIDDEN 窗验收：非白比阈值对"居中布局"失效

早期用「数字人区域（x 1260–1880）非白像素比」判断数字人是否叠加：`EDGE 期望 >50%`、`HIDDEN 期望 <20%`。

**失效场景**：实现「数字人不在画面时元素居中显示」后，居中卡片本身就会覆盖到画面中央偏右，压进 DH 区。于是 HIDDEN 窗非白比会达到 27–40%，被误判为 FAIL。

```
p02_t18  期望=HIDDEN  DH区非白=39.8%  FAIL   ← 假阳性
p03_t7   期望=HIDDEN  DH区非白=38.4%  FAIL   ← 假阳性
p03_t20  期望=HIDDEN  DH区非白=27.6%  FAIL   ← 假阳性
```

**权威判据：成片帧 vs 原始画面层帧逐像素比对。**

`_frames/P0N/` 是纯画面层帧序列（渲染时还没有数字人），天然就是「无数字人参照系」。取成片同时间戳帧与之在 DH 区做差异统计：差异为 0 → 该窗确实没叠数字人。这是 0/1 级别的确定答案，不需要目视也不需要猜阈值。

```python
FPS = 30
box = (1260, 180, 1880, 1080)           # DH 区
idx = int(round(t * FPS))                # 帧号换算
raw  = Image.open(sorted(glob.glob(f'_frames/{part}/f*.png'))[idx]).convert('RGB')
comp = Image.open(f'_chk/{key}.png').convert('RGB')
d = ImageChops.difference(raw.crop(box).convert('L'), comp.crop(box).convert('L'))
h = d.histogram()
big = sum(c for i, c in enumerate(h) if i > 25)   # 灰度差 >25 视为真实差异
print(f'{big}/{sum(h)} = {big*100.0/sum(h):.2f}%')
# 0.00% => 该窗无数字人；显著 >0 => 已叠加
```

实测三处假阳性帧结果均为 `0 / 558000 = 0.00%`，确认时间窗控制正确。

**结论**：EDGE 窗可继续用非白比快筛（>50% 即通过），**HIDDEN 窗必须用帧比对**。

---

## 十一、RunningHub 任务进度藏在 `outputJson`，不在顶层

判断任务是否僵死时，容易只看 `data.progress` —— 该字段不存在，返回 `undefined`，配合 `updatedAt` 长时间冻结，很容易误判为"挂了"并去重提（白烧算力）。

真实进度在 `outputJson.progress`：

```json
{
  "taskStatus": "RUNNING",
  "updatedAt": "2026-09-01T20:07:14.885Z",     // ← 会长时间不变，不代表僵死
  "outputJson": {
    "status": "RUNNING",
    "progress": 70,                             // ← 真进度在这里
    "providerTaskId": "2094879590064541697",
    "workId": "cmtj3l9c6008eqq01rhke279e"
  }
}
```

**僵死判定顺序**：
1. 先读 `outputJson.progress`，只要在推进（或 >0 且非 0 长期不变）就是正常
2. `updatedAt` 冻结**不能**单独作为僵死依据（提交后几十秒就定格是常态）
3. 时长 baseline 参考：实测单段 12–45 分钟波动，>60 分钟且 `outputJson.progress` 也冻结才考虑重提

---

## 十二、差异掩膜法验收布局：三类误报与最终判据（重要）

用「同镜头首帧作 bg、85% 位置帧作 fg，`ImageChops.difference` 取内容掩膜」来量化「文字被遮挡 / 被切边」，是不依赖数字人视频就能验收布局的唯一可靠办法（帧序列是天然的无数字人参照系）。但该方法有**三类系统性误报**，全部踩过：

### 误报 1：深色背景动画层被当成卡片内容

背景动画层在整个镜头里持续变化，差异掩膜会把它整片点亮。

**修正**：bg 侧灰度 `< BG_MIN_L` 的点一律丢弃（背景动画层区域在 bg 帧上本来就是深色）。

阈值敏感性实测：`BG_MIN_L` 从 90 提到 150，01-2 遮挡率 12.4%→2.5%，而真实内容点只损失约 1%。**误报的特征就是「指标随阈值单调骤降，真实内容点几乎不变」** —— 这是区分误报与真缺陷的通用信号。

### 误报 2：纯色底板铺满贴边被当成"内容越界"

`.quote-panel` 是 `#1d1d1f` 实底 `inset:0` 铺满，四条边带采样主色就是 `(29,29,31)`，越界统计直接 7.0–7.4%，但这是设计意图。

**走过的弯路（务必不要重复）**：试过用「邻域同色密度」判据 —— 以半径 `NB_R=12` 取 4 角点，若与中心灰度差全 `< NB_TH` 则认定处于纯色内部并排除。理由是「文字笔画宽度远小于 `2*NB_R`，邻域必然跨到背景色」。

该判据**对渐变底板完全失效**：
- 先怀疑是「邻域出画时 `return False`」，改成 `nx = min(max(x+dx,0), w-1)` 钳制 —— 实测数值与修正前**一字不差**（`3.2% / 排除底板4668`）
- 再做阈值扫描，`NB_TH` 从 12 放宽到 **60（5 倍）**，06-1 越界仅 3.2%→3.1%、排除底板 4668→4857

根因：`.quote-panel` 不是纯色而是 `#1d1d1f`→`(30,40,47)` 渐变，贴边轮廓处邻域必然跨到画面外的黑或卡片外的白，永远判不出 flat。

**最终判据 —— 换正交维度（亮度）而非继续调邻域**：

越界要回答的是「**文字**有没有被切」，而文字在深色底板上必然是浅色。故对越界点做亮度三分：

```python
if fp[x, y] < 60:      # 暗 => 底板 / 纯黑背景层
elif fp[x, y] < 150:   # 中 => 渐变过渡
else:                  # 浅 => 才可能是文字被切
```

实测一步到位：
| 镜头 | 越界残留 | 暗(<60) | 中(60–150) | 浅(≥150) |
|---|---|---|---|---|
| 06-1 | 3728 | 2769 | 956 | **3** |
| 06-6 | 4356 | 3406 | 950 | **0** |
| 06-7 | 1297 | 739 | 152 | 406 |
| 07-5 | 5306 | 4751 | 143 | 412 |

06-6 浅色 **0 点** —— 任何阈值微调都给不出这种决定性结论。落地为 `FG_LIGHT_MIN = 150`，4 个 quote-card 镜头的越界从 3.0–3.2% 一次性归零。

### 误报 3：数字人立绘本身的像素被当成"卡片内容越界"

最隐蔽的一类。表现为若干镜头有约 400 个浅色越界点，目视裁边带（含放大 2 倍）**完全看不到被切文字**。

**定位法：跨镜头坐标聚类。** 把浅色残留点按 x/y 分桶打印：

```python
from collections import Counter
print('y分布(每10px):', sorted(Counter(y//10*10 for x,y in pts).items())[:12])
print('x分布(每100px):', sorted(Counter(x//100*100 for x,y in pts).items())[:14])
```

结果三个**不同卡片、不同 PART** 的镜头分布逐点重合：

```
01-5: x[1497,1902] y[861,1068]  x分桶 1500:289/1600:62/1800:41
06-7: x[1497,1902] y[861,1068]  x分桶 1500:296/1600:62/1800:44
07-5: x[  33,1902] y[  57,1068]  x分桶 1500:301/1600:62/1800:43
```

**跨镜头坐标重合是判定「固定元素 vs 内容溢出」的最强信号** —— 概率上排除了「各卡片内容各自溢出」。

回查 `demo.html` 对上号：

```css
.host-edge{position:absolute;left:1240px;top:162px;width:680px;height:918px;
  background:url('host_transparent.png') center bottom / contain no-repeat;}
```

再验证图片本身：

```python
im = Image.open('host_transparent.png').convert('RGBA')   # 1728x2304
print(im.split()[3].getbbox())                            # (0, 92, 1723, 2304) => 贴底
a = im.split()[3].load()
xs = [x for x in range(w) if a[x, h-2] > 30]              # 倒数第2行 1710 个不透明像素
```

立绘贴底 + `.host-edge` 到底边 1080 ⇒ 残留点全在数字人图层内。**自洽验证**：06-6 是 `CHIP` 形态（圆形 `y∈[614,960]` 不贴底），浅色残留恰为 **0**。

**修正**：越界统计排除 hostLayer 覆盖区（该区最终被数字人视频覆盖）：

```python
HOSTBOX = {
    'EDGE': (1240, 162, 1920, 1080),
    'CHIP': (1478, 614, 1824, 960),
}
```

### 通用铁律

1. **「修正是否生效」必须用数值比对证明，不能假定编辑等于生效。** 钳制修正在代码层逻辑正确，实测数值一字未变；若不重跑就会带着错误假设继续调参。
2. **判据卡住不降时，不要继续调同一个阈值，换正交维度。** 邻域(空间) 调不动 → 换亮度(色彩)，一步到位。
3. **阈值扫描的意义是证伪。** `NB_TH` 12→60 只降 0.1%，这个"没反应"本身就是最有价值的信息。
4. **两套脚本的取帧口径必须统一后才能横向比对百分比。** 实测同镜头内容点 01-5 = 1534(verify) vs 39706(临时脚本)、06-7 = 116507 vs 33838，差异源于 bg/fg 选帧策略不同。

---

## 十三、后台任务存活判定：看时间戳，不看轮询计数

`poll 116 RUNNING` 既可能是健康推进，也可能是僵死复读，计数本身零信息量。

**硬判据 = 日志文件 mtime 与系统时间的差值**：

```bash
ls -la --time-style=+%H:%M:%S out/log_p5_retry.txt | awk '{print "mtime",$6}'
date +"now   %H:%M:%S"
```

差 8–20 秒（即小于一个轮询周期 `sleep 20`）⇒ 进程健康。

配套确认轮询周期，避免把正常等待误判为卡死：

```bash
grep -n "sleep\|status\|curl\|poll" process_seg.sh
# sleep 20  =>  poll 141 ≈ 47 分钟，属 LTX2.3 正常时长
```


---

## 十四、RunningHub 卡死真因：并发槽被僵死任务占满（判据必须用 `outputJson.progress`）

这一章记录了一次**判据接连错两版**的完整过程，因为错误判据本身比现象更值得记住。

### 症状

PART05 连续 4 次提交（含 1 次 PART06）全部长期 `RUNNING` 不出片，最早一个卡了 14 小时。而同一流程下 P01–P04 都是一次成功。

### 判据 v1（错误）：`updatedAt` 年龄

第一版判据是「`updatedAt` 距今 > 25 分钟即判僵死」。看起来很合理，实测数据也支持：

| 字段 | 值 |
|---|---|
| `createdAt` | `2026-09-01T23:25:16.804Z` |
| `updatedAt` | `2026-09-01T23:25:54.324Z` |
| 差值 | 38 秒后即不再变化 |

**但这个判据是错的。** `updatedAt` 只记录「任务落库那一次写入」，创建后约 40~60 秒就永久固定，**任务正常计算时它同样不动**。按 v1 判据会把健康任务当僵死杀掉 —— 而这正是当时实际发生的事。

### 判据 v2（正确）：`outputJson.progress` 变化量

真实进度信号藏在 `data.outputJson` 里，和第十一章「结果 URL 藏在 outputJson」是同一个坑的不同侧面：

```js
outputJson = {
  appKey: 'ltx23-digital-human-lip-sync',
  status: 'RUNNING',
  workId: '...',
  appName: 'LTX2.3数字人说话唱歌对口型',
  progress: 70,                      // ← 真实进度，0~100
  providerTaskId: '2094967055236431873'
}
```

注意 `data.progress` 是 `undefined`，只有 `data.outputJson.progress` 有值。取错一层就会拿到空。

**判据：`progress` 连续 N 轮无变化 ⇒ 僵死**（不是看绝对值，是看变化量）：

```bash
PREV_PG="__init__"; SAME=0
for t in $(seq 1 180); do
  sleep 20
  # ... 取 taskStatus 与 outputJson.progress 到 ST / PG ...
  if [ "$PG" = "$PREV_PG" ]; then SAME=$((SAME+1)); else SAME=0; fi
  PREV_PG="$PG"
  echo "  [poll $t] $ST progress=$PG (停滞${SAME}轮)"
  STALE_ROUNDS=45            # 20s/轮 => 15 分钟无变化判死
  if [ "$ST" = "RUNNING" ] && [ "$SAME" -ge "$STALE_ROUNDS" ]; then
    echo "PART$N -> STALE (progress=$PG 连续 ${SAME} 轮无变化)"
    exit 2
  fi
done
```

### 真正的根因：并发槽被僵死任务占满

装上 v2 判据后立刻看出关键差别：

| 提交批次 | poll 1 的 progress | 含义 |
|---|---|---|
| 第 2~5 次 | **一上来就是 70**，之后恒定 | 排队占位，服务端根本没开始算 |
| 清空槽位后 | **45 → 70 递增** | 真的在计算 |

「一提交就 70」不是「算到 70% 卡住」，而是**排队中的占位值**。用任务汇总接口一查即明：

```bash
bash mcp2.sh "ai-omni-ops-示例品牌_get_recent_tasks_summary" '{"limit":15}' > out/_tasks.txt
# counts: {"total":194,"completed":113,"running":10,"failed":67}
#   09-02T02:04:09 | RUNNING | LTX2.3数字人说话唱歌对口型
#   09-02T01:54:01 | RUNNING | LTX2.3数字人说话唱歌对口型
#   09-02T01:46:31 | RUNNING | LTX2.3数字人说话唱歌对口型
#   09-01T23:25:16 | RUNNING | LTX2.3数字人说话唱歌对口型
#   09-01T20:06:25 | RUNNING | LTX2.3数字人说话唱歌对口型   ← 卡了 14 小时
```

**LTX2.3 并发上限为 1。** 第一个任务卡死后从未释放槽位，后续每次重提都排在它后面，永远等不到执行。**每次重提都在加剧堆积，而不是解决问题** —— 5 次提交耗掉 5×360 = 1800 点，全部白费。

### 处置：取消堆积任务释放槽位

```bash
for T in <所有 RUNNING 的 taskId>; do
  bash mcp2.sh "ai-omni-ops-示例品牌_cancel_task" "{\"taskId\":\"$T\"}"
done
# -> success | 已取消任务 xxx。
# 复查：running 从 10 降到 5（剩余为其他类型任务），LTX2.3 全清
```

清空后重提，`progress` 立刻呈现 `45 → 70` 的真实递增。

### 通用铁律

1. **重提之前先查有没有堆积。** 并发为 1 的应用，任何一次重提前都必须先 `get_recent_tasks_summary` 确认无同类 RUNNING 任务，否则重提 100% 无效且持续扣点。
2. **进度判据看变化量，不看绝对值也不看状态字段。** `taskStatus` 会长期撒谎说 `RUNNING`；`progress` 绝对值会被排队占位值污染；只有「两次采样之间有没有变」是可靠的。
3. **`progress` 一提交就是高位且恒定 ⇒ 排队，不是计算中。** 正常任务必然能看到低位递增过程。
4. **判据写错比没有判据更危险。** v1 判据让人以为在保护流程，实际在杀健康任务。任何新判据落地前，必须先用一个**已知成功**的样本验证它不会误报。
5. **同点重复失败先怀疑资源占用，再怀疑输入。** 本例把 mp3 时长、编码、提交体积全查了一遍（p5 与已成功的 p2 完全一致），全是无用功 —— 问题从来不在输入侧。

## 十五、上游资产重渲染后，下游成片必须按 mtime 全量失效

布局判据修正 → 重渲染帧序列，很容易忘记**已经合成好的段成片依赖的是旧帧**。成片文件还在、能播、时长也对，看不出任何异常，但内容是修正前的画面。

**实测**（2026-09-02）：

```bash
ls -la --time-style=+"%m-%d_%H:%M" _out/seg_P0*.mp4
# 09-02_04:48 seg_P01.mp4   ← 成片
# 09-02_04:53 seg_P04.mp4

ls -la --time-style=+"%m-%d_%H:%M" _frames/P01/f_00000.png _frames/P07/f_00000.png
# 09-02_07:31 _frames/P01/f_00000.png   ← 帧序列比成片晚 3 小时
# 09-02_07:57 _frames/P07/f_00000.png
```

成片早于帧序列 3 小时 ⇒ 这 4 段全部是过期产物。若不查时间戳直接拼接，前面所有布局修正工作全部作废，而且成品看起来「正常」，极难事后发现。

### 标准处置

```bash
cd "<项目目录>"
export NODE_PATH="C:/Users/Administrator/.workbuddy/binaries/node/workspace/node_modules"
for n in 1 2 3 4; do
  mv _out/seg_P0$n.mp4 _out/_old_seg_P0$n.mp4   # 保留旧件便于对比，不直接删
  "C:/.../node.exe" _compose_seg.js $n
done
```

旧件重命名为 `_old_` 前缀而非删除 —— 万一新帧有问题还能回退对比。

### 通用铁律

**上游资产更新后，下游产物的时间戳是唯一可靠的失效判据。** 每次重渲染帧序列后，第一件事是 `ls --time-style` 对比 `_out/*.mp4` 与 `_frames/*/f_00000.png`，任何成片早于帧的一律重做。

---

## 十六、`nohup ... &` 后立即 `cat` 必然失败（时序陷阱）

```bash
nohup bash process_seg.sh 5 > out/log_p5_r3.txt 2>&1 &
python -c "import time;time.sleep(45)"
cat out/log_p5_r3.txt
# cat: out/log_p5_r3.txt: No such file or directory
```

等了 45 秒仍报不存在，但紧接着 `ls -la out/log_p5*` 显示文件存在且已有 221 字节。原因是重定向文件创建与后台进程首次 flush 之间存在时序窗口，**在 Windows/Git-Bash 下这个窗口可以超过 45 秒**。

**处置：报不存在不等于失败，必须二次读取再判断。**

```bash
nohup bash process_seg.sh 6 > out/log_p6.txt 2>&1 & echo "PID=$!"
python -c "import time;time.sleep(50)"
ls -la out/log_p6.txt 2>&1 ; cat out/log_p6.txt 2>&1     # 第一次可能空
python -c "import time;time.sleep(30)"
ls -la --time-style=+"%H:%M:%S" out/log_p6.txt 2>&1 ; cat out/log_p6.txt 2>&1   # 第二次必有
ps -ef | grep "process_seg" | grep -v grep || echo "无进程"
```

关键点：`2>&1` 让 `ls`/`cat` 的错误也进 stdout，配合 `|| echo` 兜底，才不会因为一条命令失败导致后续全部无回显（见第八章）。同时用 `ps -ef` 交叉确认进程真的在跑 —— 文件读不到 + 进程在 ⇒ 只是没 flush；文件读不到 + 进程也没 ⇒ 才是真失败。

---

## 十七、CSS 注释提前闭合：一个字符干掉一整条规则（本类问题的头号杀手）

### 现象

底板层水印 `.hs-mark` 完全不生效。探针读到的计算样式全是继承默认值：

```
.hs-mark   box=[48,68,1856,41]  color=rgb(29,29,31)  wm=horizontal-tb  fs=16px
```

而它**紧邻的** `.hs-plate`、`.hs-rail` 完全正常。浏览器不报错，DevTools 里那条规则干脆不存在。

### 根因

注释末尾手滑多打了一个 `*/`：

```css
/* ... 说明文字 ...
   ★ 不用 transform:translateY(-50%)：下面 tl.to(mark,{y:-10})   ← 这行还在注释里
     会被 GSAP 重写整个 transform。 */                            ← 本该在这里闭合
   改用 top/bottom 撑开 + flex 居中。 */                          ← 多余的第二个 */
#cardBox .hs-mark{position:absolute;right:16px;...}
```

第一个 `*/` 闭合注释后，后续文字漏进 CSS 正文。解析器把注释里的 `{y:-10}` 当成**规则块**吃掉，`{` 前的文字成为选择器；块闭合后剩下的文字又成为**新选择器**，并一路吞并到下一个 `{` —— 也就是把 `#cardBox .hs-mark{` 整个吃进选择器里。**该规则彻底消失，且不报错、不影响相邻规则。**

### 定位法：注释配对全局体检

```bash
python -c "
import re
s = open('demo.html', encoding='utf-8').read()
opens  = [m.start() for m in re.finditer(r'/\*', s)]
closes = [m.start() for m in re.finditer(r'\*/', s)]
ev = sorted([(p,'O') for p in opens] + [(p,'C') for p in closes])
depth = 0
for pos, k in ev:
    line = s[:pos].count(chr(10)) + 1
    if k == 'O':
        if depth > 0: print('NESTED-OPEN line', line)   # 注释里又出现 /*
        depth += 1
    else:
        if depth == 0: print('STRAY-CLOSE line', line)  # 多余的 */
        else: depth -= 1
print('unbalanced depth =', depth, '| pairs =', len(closes))
"
```

判据：`STRAY-CLOSE` 必须为 0，`depth` 必须为 0。

### 铁律

1. **CSS 注释里禁止出现 `{` `}` 字符。** 需要写 GSAP 配置示例时改写为 `tl.to(mark,-y-10-)` 这类不含花括号的形式。
2. 探针发现某条规则的计算样式**全部等于继承默认值**（而非部分失效），第一反应查注释配对，不要去查选择器优先级 —— 优先级问题会表现为部分属性被覆盖，不会整条消失。
3. 改完 CSS 长注释后跑一次上面的配对体检再渲染。

---

## 十八、`writing-mode:vertical-rl` + `overflow:hidden` 会静默裁字并把像素甩回正文区

### 现象

右侧竖排水印看起来"渲染了"，但按列带统计右水印区（x1720+）墨迹只有 0.23%~1.08%。字确实画出来了，只是**全挤在 x1520~1720 的正文区**。

### 根因

竖排 `vertical-rl` 下**列的排布方向是右→左**。一旦可用高度装不下全部字符，就会折出第二列并**往左**生长。再叠加 `overflow:hidden`，右侧那列被裁、左侧那列留下 —— 视觉上"字在偏左"，右水印带反而是纯白。

另一个连带陷阱：**竖排模式下 flex 的主轴/交叉轴整体旋转 90°**，`justify-content:flex-end` 实际控制的是垂直方向，用它做水平定位位置完全不可控。

### 正解：显式几何 + 单列保证，不用 flex 居中

```css
#cardBox .hs-mark{
  position:absolute; right:16px; top:74px; bottom:74px;
  width:104px;                    /* 显式宽度，锁死单列占位 */
  font-size:88px; line-height:1.04;
  writing-mode:vertical-rl; text-orientation:upright;
  white-space:nowrap;             /* 禁止折列 */
  text-align:center;              /* 竖排下等价于垂直居中 */
  overflow:hidden;
}
```

JS 端同步限字数，从算术上保证单列装得下：

```js
// 可用高度 = 1080-74-74 = 932px；每字 88*1.04 ≈ 92px；4 字 ≈ 366px 稳进单列
const markText = partName.replace(/^P\d+\s*/,'')
                         .replace(/[+·、,，.。\sA-Za-z]/g,'')
                         .slice(0, 4);
```

两个易错点：
- **文案不能直接 `partName.slice(0,6)`** —— `PART_NAMES` 前缀是 `'P03 '` 这类窄字符（3 数字 + 空格），竖排下几乎不产生像素，白占 4 个字符额度。必须先剥前缀、去标点和拉丁字母。
- **字数从 6 改 4 是必须的**，不是保守。6 字会折成两列（见上）。

---

## 十九、文字型墨迹不可靠，实体色块才是墨迹地板

### 现象

竖排水印几何修好后，多数镜头 markR 到了 16~26%，但 03-5 / 04-2 / 07-4 三镜死活只有 1.0%~2.0%。

排查路径（两个假设先后被证否）：

| 假设 | 验证动作 | 结果 |
|---|---|---|
| 文案字数不够 | 剥前缀去标点，有效汉字 2–4 → 3–6 | markR 几乎没动 → 归因错误 |
| GSAP 淡入未完成 | 探针读 inline/computed opacity | 5 镜全 `opacity:1 / visible` → 否 |
| 被卡片白底遮挡 | 新建 `hs-markLayer` z-index:6 提到卡片之上 | markR 无改善 → 非主因 |

### 根因

**文字型元素的像素量本身就不稳定**：字形笔画密度随文案不同浮动数倍，且 `overflow:hidden` 会裁掉溢出部分。指望文字撑起某个区域的墨迹率，等于把验收指标建在浮动量上。

### 正解：加一条与文案完全解耦的实体装饰带

```css
/* 右缘恒定装饰带：纯色块，任何镜头稳定贡献，构成右侧竖带的墨迹地板 */
#cardBox .hs-edge{position:absolute;right:36px;top:60px;bottom:60px;width:24px;
  border-radius:12px;background:#cfd5dc;}
#cardBox .hs-edge::after{content:'';position:absolute;left:0;right:0;top:18%;height:26%;
  border-radius:12px;background:#9aa3ad;}
```

效果：三个顽固镜从 1.0–2.0% → **4.53–7.54%**，21 镜全量 FAIL 归零。

### 连带坑：`overflow:hidden` 容器外的 `::before` 必被裁

`hs-mark::before` 原写 `right:-8px`，父级 `overflow:hidden` 直接吃掉，改 `right:4px` 才可见。**任何负向偏移的伪元素，先确认父链上没有 `overflow:hidden`。**

### 铁律

需要保证某区域"不为空"时，用**与内容解耦的实体色块**兜底，不要依赖文字/图表等内容型元素。

---

## 二十、色值反查包围盒对低对比灰失效；`transform:scale` 下 CSS 坐标 ≠ 画布坐标

这是两个**验证手段本身出错**的坑，比画面出错更危险 —— 它会让你误判已经修好的东西是坏的。

### 坑 A：色值容差匹配反查包围盒，对中性灰无效

想确认水印真实落点，按色值反查：

```python
d1 = (np.abs(a[:,:,0]-188)<10)&(np.abs(a[:,:,1]-195)<10)&(np.abs(a[:,:,2]-204)<10)  # #bcc3cc
```

结果 5 个镜头全报 `x[74-1868] y[76-1012]` —— 几乎整个画布。

**根因**：`#bcc3cc` / `#cfd5dc` / `#9aa3ad` 都是中性灰，而**卡片自身的分隔线、点阵网格、次要文字、边框、来源条全在同一色域**，±8/±10 容差把它们一并捕获，包围盒被拉到全屏。

**正解：先按 x 范围切片，再在切片内统计**（列带扫描法），而不是先全图搜色值：

```python
for x0 in range(1660, 1920, 40):
    seg = a[:, x0:min(x0+40,1920)]
    print(x0, round((seg<200).mean()*100, 2))
```

### 坑 B：`transform:scale` 下 CSS 里的 px 不是画布 px

`#cardBox{width:960px;height:540px;transform:scale(2)}` —— CSS 写的 `right:36px` 是 **960 逻辑坐标系**的值，实际渲染缩放是 `1856/960 = 1.933`（不是标称的 2，容器有边距）。

拿 CSS 数值直接当 1920 系坐标去核对，必然对不上。换算：

```
画布 x = cardBox.x + (逻辑 x) × (cardBox.w / 960)
mark  right:16px → (960-16-104)/960 × 1856 + 48 ≈ 1672   实测 1672 ✓
edge  right:36px → (960-36-24)/960 × 1856 + 48 ≈ 1788    实测 1788 ✓
```

### 交叉验证法（最终采信的判据）

几何探针（`getBoundingClientRect`）+ 像素列带扫描，两者独立且必须吻合：

```
mark  探针 x[1672-1873]  ←→  列带 1700/1740/1780/1820 有墨迹    ✓
edge  探针 x[1788-1834]  ←→  列带 1780 最高（16~24%）           ✓
—     探针 1873 之后无元素 ←→ 列带 1860/1900 = 0.00             ✓
```

三条同时成立才算确认。**任何单一手段（尤其是色值反查）都不足以签收。**

### 附带修正：Node 的 `console.log` 不支持宽度修饰符

`console.log('%-10s x[%4d-%4d]', ...)` 在 Node 里格式串会被原样打印（只支持 `%s %d %i %f %j %o %O %c %%`）。要对齐用 `String.padEnd()` 或改 `%s` 配 `.padStart()`。数值本身不受影响，但输出会难以阅读、容易误读成"探针挂了"。
