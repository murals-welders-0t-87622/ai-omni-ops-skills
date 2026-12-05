# 镜头库：124 张镜头卡怎么挑

本页把开源项目 [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft)（固定版本 `c358f0c`）的镜头库整理成中文菜单。每行给出镜头编号、它做什么、什么时候用、建议时长和能量。挑中以后再打开原卡读参数和“已知坑”，照参考实现改写成本片的画面。

> 来源与许可：卡名、一句话说明、适用场景、时长与能量取自上游画廊元数据 `gallery/api/library.json` 与 `references/shots/` 镜头卡，© 2026 Wei Yihao，Apache-2.0（许可全文见 [licenses/shotcraft-APACHE-2.0.txt](licenses/shotcraft-APACHE-2.0.txt)）。本库做了修改：只保留菜单所需字段、压缩了文字、补了每类的使用说明和挑选规则。上游的演示代码、样片、音乐和截图不随本库分发。上游声明镜头卡记录的是动效手法、实现均为独立重写、不含参考影片的素材；本库同样只引用手法。

## 怎么用这张菜单

1. **先按“这一镜要观众明白什么”定类别**，再在类别里挑卡。关键词命中不等于合适，动作必须能表达这句话的关系（对比、递进、证据、过程）。
2. **按能量排位**：低能量卡做默认，中高能量卡穿插，高能量卡全片只给 2–3 个峰值。同一种手法（飞入、堆叠、翻页）全片只当一次主角。
3. **挑中后三读**：读原卡全文（参数表与“已知坑”）→ 读参考实现源码 → 看动态样片。卡上标为命门的参数只能升不能降；只看卡名重写不算复刻。
4. **重新蒙皮**：只继承镜头结构、运动语法和节奏；字体、配色、材质一律换成本品牌的视觉规范。上游演示里的品牌字、示例文案和截图不能留在成片里。
5. **中文文字要手动分词**：上游按英文空格拆词，中文要按语义切成 3–5 段，不要退化成逐字蹦。
6. **时长按 30fps 写**：表里的时长是上游调校起点。换成 25/60fps 时按秒换算，再看关键帧。竖屏 9:16 时，横向运动幅度和字号要重新核，不能直接等比缩放。

查询命令（可以用中文词，例如“数据”“对比”“开场”“打字”）：

```text
python "<本技能目录>/scripts/recipe_catalog.py" --library shotcraft --query 对比
python "<本技能目录>/scripts/recipe_catalog.py" --id spotlight-hero-card --json
```

在线画廊（可看全部动态样片、复制“卡名 · 样式名”）：<https://vincentwei1021.github.io/video-shotcraft/library.html>。用户从画廊复制的“卡名 · 样式名”，两段分别对应下表的卡名和样式名；一张卡可能有多个样式，不要默认取第一个。

| 类别 | 卡数 | 什么时候翻这一类 |
|---|---|---|
| 开场与品牌 | 11 | 片头 0–3 秒。只给一个主角、一个完整动作；品牌字标落定后至少停 1 秒。 |
| 文字与字卡 | 22 | 标题、章节字卡、金句、关键词。默认用低能量的文字卡，把重手法留给全片一两个高潮句。 |
| 界面登场与陈列 | 21 | 把界面、卡片、列表“请上台”。终点必须落在页面真实位置，不悬空。 |
| 运镜与空间 | 10 | 把平面截图拍出空间感。全片大运镜不超过 2 次；信息密集的列表保持正视。 |
| 数据与指标 | 5 | 数字、趋势、对比、前后效果。数字必须可追溯，图形与数字由同一份数据驱动。 |
| 交互与功能演示 | 11 | 操作演示：打字、筛选、点击、拖拽、AI 回复。按真人操作速度走，观众要能跟着做一遍。 |
| 转场 | 15 | 两镜之间的关系：递进、并列、反转、章节切换。先想清两镜是什么关系再选转场，一支片不要把每种都用一遍。 |
| 节奏与蒙太奇 | 8 | 快切、蒙太奇、节拍冲击。只放在全片能量最高的 2–3 处，整画面级冲击全片不超过 3 次。 |
| 光效与强调 | 15 | 聚光、扫光、描边、粒子等强调手段。一镜最多给主角用一次，光效要裁进圆角里。 |
| 收尾 | 6 | 收尾与行动号召。全片能量最高点之一；字标或行动号召落定后停 1 秒以上。 |

## 开场与品牌

片头 0–3 秒。只给一个主角、一个完整动作；品牌字标落定后至少停 1 秒。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`brand-ink-open`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/brand-ink-open.md) | 墨线十字准星描画→字标逐字压印→打字机副标→满一秒静止再上浮消散 | 品牌开场；任何"先立名号再进产品"的片头 | 约 2.8s | 低 |
| [`crane-rise-reveal`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/crane-rise-reveal.md) | 升降臂拉升揭示——开场怼在一行数据特写，相机沿 Y 轴减速升起后拉，行行涌入直到整面 dashboard 铺满全幅 | "从细节到全局"的开场定场；与 drone-dive-landing（全局→单点俯冲）互为反向 | 5.5s | 中高 |
| [`dataviz-landscape-open`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/dataviz-landscape-open.md) | 暗场支流线束地景开场——多条流线汇入主干、虚构 ID 标签浮在线上、相机重景深低速飞越 | 品牌级抽象开场（"数据宇宙"隐喻），接亮场产品段或字标；与 glow-flyline-moves 分工：那卡是段落内卡片… | 5–8s | 低开缓升 |
| [`fracture`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/fracture.md) | 5×5 瓦片从 3D 碎片态按中心波纹逐圈聚合成整面海报，停一拍亮字，随后全部碎片背离中心加速旋转飞出画面 | 开场第一镜"从混沌到成形"的品牌/海报揭示；倒放或只取后半可作硬转场 | 约 5.2s | 高 |
| [`icon-field-colorize`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/icon-field-colorize.md) | 灰阶小图标点阵错峰浮现铺满全屏，停一拍后多道品牌色横带波纹极快向下扫翻全场——"功能全景先摆满，品牌一瞬间点亮"的开场/收束卡 | 开场铺陈产品能力面（图标=功能宇宙）再一举打上品牌色；功能集合页、生态/集成规模展示、片头 logo 前垫场 | 浮现 ~45f 错峰 + 静置 ~10f +… | 中 |
| [`letterspace-materialize`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/letterspace-materialize.md) | 大字距字标全字符并行连续描画结晶——所有字母同帧起笔、笔画像手写一样连续生长、同帧齐收成词；氛围底景上的品牌字标显影 | 片尾/片头品牌字标登场（大字距细骨架字标；demo 为 video-shotcraft 全小写）；章节题字… | 静置 ~15f + 描画 ~50f + 终态… | 低 |
| [`magician-card-flourish`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/magician-card-flourish.md) | 午夜蓝暗场上蓝色星芒闪现 0.3s（X 形针状光束旋转 90°+中心辉光放射小光芒），卡片从闪光点弹射而出——极速自旋弧线飞向镜头… | 单张卡片/海报/封面的魔术性登场（片头主视觉、产品卡揭晓）；纯黑暗场；需要"变出来"仪式感的爆点 | 156f | 高 |
| [`orbit-ring-title-open`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/orbit-ring-title-open.md) | 石墨暗场上八张 16:9 暗色内容卡按 45° 均布在 720×380 椭圆上匀速公转（卡身永不倾斜… | 开场第一镜 = 「这个产品有一整套东西」；素材库/模板库/功能矩阵/案例集的门面拍… | 150f | 中 |
| [`spotlight-hero-card`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/spotlight-hero-card.md) | 关灯的剧场里一束钨丝聚光（带体积光柱）扫过页面锁定一张卡，斜侧推进后卡片弹起悬浮、香槟色光束沿轮廓两圈、连同 3D 注记一起贴回原位 | "单一主角"式产品开场；把一个核心对象（卡片/条目/模块）立成全片主角 | 172f | 中 |
| [`stroke-segment-build`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/stroke-segment-build.md) | 断笔成字——标题拆成十几段互不相连的笔画乱序逐段点亮，前 70% 不可读，末段落位瞬间语义"啪"地成立 | 开场吊悬念的产品名/大数字揭晓；一支片 ≤1 次；与 type-assembly/draw-svg-trace 分工：那… | 165f | 低起中收 |
| [`text-as-mask`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/opening/text-as-mask.md) | 文字视频遮罩——瓷白舞台上切出超粗大标题字，字内部透出缓慢平移的暗色实时产品面板，结尾吸一口气后字形指数冲入放大 46 倍溢出… | 品牌词/口号与产品画面二合一的开场或章节卡；字是门、产品在门里 | 165f | 中高 |

## 文字与字卡

标题、章节字卡、金句、关键词。默认用低能量的文字卡，把重手法留给全片一两个高潮句。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`blur-slide`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/blur-slide.md) | 标题逐词入场，y 0.38em→0 + blur 18→0 + opacity 0→1 三通道走同一条 ease-out 同步收敛… | 几乎所有标题/副标题成对出现的场合；产品页首屏文案、章节小标题；需要"专业但不抢戏"的默认文字 reveal | 约 4.0s | 低 |
| [`brace-expand`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/brace-expand.md) | 一对紧贴的小花括号先在正中出现，随即带一次过冲向左右弹开并放大到标题级，文字 clip 宽度严格绑括号内缘、像被拉开幕布般从中间揭示… | 开发者/技术产品的标题字卡；章节开场；需要"一个符号完成揭示"的极简一拍 | 约 4s | 中 |
| [`countdown-arc-scatter`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/countdown-arc-scatter.md) | 纸面表盘 9 个等大数字沿大弧切向排布，整盘扫过 96° 后减速急停，"5" 停在弧顶随即平移落位成标题首字符… | 倒计时/时长承诺类文案（"5 min to install"）；数据揭晓的一拍；需要"仪表盘"语汇的浅底短镜 | 约 3.3s | 高 |
| [`document-typewriter-reveal`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/document-typewriter-reveal.md) | 悬浮在暗场里的整页真排版文档窗口在光标后自己"写"出来、侧栏跟进、历史条目逐个落入轨道，相机从斜侧标题特写一路后撤到全窗 | 文档/报告/笔记类功能镜头；信息密度最高的一拍 | 150f | 低中 |
| [`flying-words`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/flying-words.md) | 22 个关键词按黄金角铺在扁椭圆截面上，沿 z 轴从远处飞到相机前擦身而过，透明度走 [0,1,0.5,0.2,0] 生命曲线… | 关键词云/能力清单的动态背景；片头片尾的"信息量"垫底层；需要纵深穿越感的转场 | 约 6.0s | 高 |
| [`glitch-cycle`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/glitch-cycle.md) | 同一行等宽槽位循环轮播 4 条状态短语，每条头尾按概率关键帧 [1,0,0,0.1,0,0,1] 全乱码、中段偶发单字抖动… | 加载/构建/部署过程的状态播报；技术型片头的"系统自述"；需要机器口吻推进时间的一段垫底 | 约 5.6s | 中高 |
| [`gradient-word-sweep`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/gradient-word-sweep.md) | 黑底标语里关键词被渐变彩光从左到右快速扫过"充能"——波前字符辉光最强向后衰减，填满后字符间勾连细紫红闪电、整词稳态泛光呼吸 | 标语里给单个动词/卖点词充能（Supercharged/faster/AI…）；能量高潮段的文字戏；黑场品牌片的口号帧 | 扫充 ~15–20f+ 稳态闪电呼吸 1–2… | 高 |
| [`lead-word-zoom-assemble`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/lead-word-zoom-assemble.md) | 首词以 2.3 倍字号占据画面中央、hold 期间继续推近 6%，随后一条曲线同时完成「缩回终字号」与「整行左滑归位」… | 品牌名/产品名的 Introducing 字卡；发布会式开场第二镜；一句话主张需要"先让一个词占满画面… | 约 2.8s | 中高 |
| [`marker-underline-title`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/marker-underline-title.md) | 大标题落定后，关键词下方马克笔下划线从左到右快速描画——变宽笔形、毛糙边缘、微上斜跟随斜体字势，贴着字底 | 标题里强调单个关键词（new/free/AI…）；手写感/人味的品牌调性；正文标注式强调 | 标题落定 +4~8f 后起笔… | 低 |
| [`outline-word-fill`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/outline-word-fill.md) | 空心词（细暖灰描边、500 字重）从 3.2 倍急缓收缩落位，虚线大圆随后从 2.8 倍收到字周围并缓慢自转，左右水平虚线从画框边缘内伸… | 单词式利益点/口号的重锤一拍；节奏卡点上的"钉子"镜；深底品牌片的强调帧 | 约 3.0s | 高 |
| [`paper-title-card`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/paper-title-card.md) | 一句话逐词压印上纸、一个词标强调色斜体、短划线收束 | 章节转场/价值主张字卡；重要功能出场前的引导卡；全片呼吸位 | 1.7–1.8s | 低 |
| [`pill-chip-slot-cycle-handled`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/pill-chip-slot-cycle-handled.md) | 白底句式 "Your `chip` Handled" 里深色胶囊内词竖向滚轮轮换，胶囊宽度按预量文本宽插值平滑伸缩、两侧文字被自然挤开收拢… | "我们替你搞定 ___" 这类句式卖点；SaaS 功能列举的一句话收口；浅底品牌片主视觉一拍 | 约 5.0s→ 尾部静置） | 中 |
| [`pill-slot-cycle`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/pill-slot-cycle.md) | 句中词槽轮换——固定句干钉死不动，句尾 pill 徽章每 ~0.7s 老虎机滚一格（旧的上飞加速淡出、新的从下带模糊滑入）… | "功能列举"类文案的最优雅解法（比逐条列表快、比字符级滚动有语义）；一句话卖点 + 多个动词短语的段落 | 入场 12f + 每拍 21f × 词数 +… | 中 |
| [`text-column-converge`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/text-column-converge.md) | 双词对峙合拢——左"NEW"右特性词钉死在等屏边距两侧硬切轮换、全程零收缩… | 特性清单收束到产品名/口号的段落（"NEW × 一串特性 → NEW <产品名>"式）；发布会式 recap、版本号揭晓 | 轮换 7–16f/词 × 8–9 词 + 合… | 中低 |
| [`title-demote-to-label`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/title-demote-to-label.md) | 大标题降格为节标签两式——A 大标题居中显影站稳一拍后连续缩小 0.3x 平移到左上角落成小节标签、内容区在其下生长… | 章节开场（标题先当主角再让位给内容）；教程/功能演示片的小节交接；B 式给"文字/编辑"类产品加身份暗示 | A ~3.7s/ B ~4.5s… | 低中 |
| [`type-assembly-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/type-assembly-moves.md)<br>样式：`split-text-stagger`、`drift-assembly`、`text-on-path` | 文字集结三式——split-text-stagger 逐字裂升、letterform-drift-assembly 漂移合拢… | 大标题/标语的入场；与 type-entrance-moves… | 单式 4–5.5s | A 中 / B 中高 / C 中 |
| [`type-entrance-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/type-entrance-moves.md) | 标题文字入场一式——letter-drop-physics 字符坠落（重力砸落、弹跳、歪斜站定，最后一拍集体立正归位） | 大标题/章节字卡的入场；与 type-assembly-moves（集结系）… | 单式 5s | 中高 |
| [`type-rhythm-sync`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/type-rhythm-sync.md)<br>样式：`font-weight-pump`、`karaoke-fill-sync` | 文字随声同步两式——font-weight-pump 字重脉冲（笔画随鼓点变粗弹回）与 karaoke-fill-sync 卡拉OK填色（词… | 标题/标语与音轨强绑定的段落；A 绑节拍（鼓点），B 绑语音（旁白逐词） | A FontWeightPump 165f … | A 高 |
| [`typewriter-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/typewriter-moves.md) | 打字机 error-retype——误删重打的"改口"三幕剧：打出平庸词 → 犹豫 → 退格删掉 → 更快打出卖点词 | slogan/卖点字卡、否定式文案；文字自带时间性的入场 | ~5.3s | 中低 |
| [`vertical-word-roll-blur-cycle`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/vertical-word-roll-blur-cycle.md) | 句尾词换成竖向滚轮，3 次换词各 0.55s（outQuint 七成 + outBack 三成，前快后极慢带微过冲）… | "Crafted for ___" / "Built for ___" 这类句干 + 受众/对象列举的一句话卖点… | 约 5.0s | 中 |
| [`word-relay-filmstrip`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/word-relay-filmstrip.md) | 左列黑白相间等高页面卡步进滚动（焦点卡全亮、邻卡离焦压暗）、右侧衬线大词原位接力（名词恒定+动词轮换）——切词瞬间才滚动一格… | "一个主体 × 多种能力"的枚举段（Shotcraft frames/builds/ships…）；作品集/案例流展示… | 每词期 ~1.5–2s × 3–4 词… | 中低 |
| [`word-relay-geometry`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/typography/word-relay-geometry.md) | 三个利益词各带一套专属几何接力——虚线大圆减速自转 + 彗星弧飞跑 → 三实线圆 trim 依次生长后收拢咬紧 → 镀铬金属 sheen 扫… | 三点式利益陈述（更快/更好/更强）；品牌价值观段落；需要"一词一世界"的中段推进 | 约 6.0s | 中高 |

## 界面登场与陈列

把界面、卡片、列表“请上台”。终点必须落在页面真实位置，不悬空。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`avatar-bracket-carousel`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/avatar-bracket-carousel.md) | "Your ___ agent" 填空排版，四角对焦框钉在句中不动，头像队列在框内垂直 spring 轮换三次，入框放大清晰… | "一个位置，多种角色"的能力枚举；团队/身份/预设/人格类产品的核心一句话镜头 | 约 5.2s | 中 |
| [`bezier-source-converge-merge`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/bezier-source-converge-merge.md) | 左侧四个来源节点各有一条细贝塞尔曲线连向右侧同一汇聚点，曲线先错峰由左向右 draw-on… | "多源整合/统一接入/数据汇聚"的核心机制镜头；集成、聚合、单一入口类产品的说明段落 | 约 5.6s | 中 |
| [`card-stack`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/card-stack.md) | 一组模板卡（demo 9 张）从屏幕下方逐张 spring 弹入、越落越快叠成一摞… | 需要交代"我们有一组东西"的产品段落；卡片墙/模板库/方案列表的建立镜头，也能当 logo 前的一拍蓄势 | 约 5.0s | 中高 |
| [`carousel-3d`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/carousel-3d.md) | 8 张卡排成圆环整环自转一圈（匀速底 + 每 45° 一次停靠的分步），每卡只绕 Y 公转、自身 billboard 朝外… | 作品集/模板库/集成清单的循环展示；需要无缝 loop 的背景拍或落地页 hero | 约 5.6s | 中 |
| [`cloner-depth-echo`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/cloner-depth-echo.md) | 克隆纵队——主卡瞬间"复印"出 7 个半透明分身沿斜向纵深排开成队，停一拍后全体加速吸回本体合一+弹跳 | "多副本/多租户/规模感/批量处理"卖点；一镜讲完"一个=很多" | 138f | 中 |
| [`deck-deal-flyin`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/deck-deal-flyin.md) | 暗色石墨桌面上的实体牌堆特写环绕开局，灯从牌堆亮到旁边的页面板，一摞卡像发牌一样硬加速甩进网格，相机追着发牌升起后仰… | 展示"内容量大/源源不断汇入"的列表页与卡片墙；建立信息密度的第一印象 | 150f | 高 |
| [`doc-park-left-pill-deal`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/doc-park-left-pill-deal.md) | 文档不淡出而是向左滑出只露约 35% 宽并微缩到 0.92，右侧按旁白节奏慢速发牌三张白底描边药丸（outBack 弹入）… | 旁白驱动的"分析结论逐条给出"段落；文档理解、推荐理由、审阅意见类产品的核心说明镜头 | 约 5.8s | 低 |
| [`draw-svg-trace`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/draw-svg-trace.md) | 描边生长圈注——一条带笔头的墨线沿元素轮廓跑一圈把它"画"出来，闭合瞬间闪黑交棒、内容淡入；同套路可给标题画下划线 | 单个卡片/图表/标题的被点名入场；元素级手法（整页级蓝图描线归 wall-reveal-moves B 式） | 132f | 中 |
| [`element-body-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/element-body-moves.md) | 元素身体感——contact-shadow-lift 接触阴影离面抬升：卡抬起时桌上的阴影同步放大变淡，纸片离桌被阴影证明 | 给"位置在变"之外补"身体在变"：卡片点名给悬浮证据；配 2.5D 运镜与逐张点名 | A 150f 5s | A 低中 |
| [`integration-hub-map`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/integration-hub-map.md) | 旧页面一次性快翻 180°（侧棱瞬间亮闪）落成新中枢页，五个集成 app 图标同帧弹现、随即五条彩虹光管同帧齐连… | 集成/生态能力段（一个产品连一切）；版本翻新叙事（旧页翻成新页）；暗场霓虹调性的功能高潮 | 前摇 ~0.5s + 快翻 ~1.2s + … | 中高 |
| [`list-reveal`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/list-reveal.md) | 垂直菜单 6 项按 10f 的间隔依次 scale 找位、软 back 轻微过冲落定… | 导航/侧边栏/设置面板的入场；任何"界面自己长出来"的 UI 段落，也适合做旁白铺垫时的低能量底 | 约 4s | 低 |
| [`list-stack-press`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/list-stack-press.md) | 列表卡从画面底部逐张飞上摞起，每张落地压弹整摞、计数器同步跳一格 | feed/雷达/收件箱类"每天有新东西"的镜头；强调持续积累的资产列表 | 约 3s | 中 |
| [`neon-frame-forerun`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/neon-frame-forerun.md) | 强透视直角霓虹框自左缘两头奔画先行成型，页面在框内由暗转亮，同时框内组件/文字从 3D 上空带同形软影错峰贴落、随页面点亮同步完成贴合… | 暗场品牌片里给 UI 面板做"登场仪式"（框先到、内容后落）；功能区首次亮相；霓虹/赛博调性的段落开场 | 框奔画 ~0.7s + 点亮&贴落 ~2.7… | 中高 |
| [`neon-frame-orbit-drop`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/neon-frame-orbit-drop.md) | 霓虹框先行描框后，镜头绕页面左→右弧线旋转，页面全部组件/文字**同帧**从空中往下贴合（同形软影同步收敛）——整体登场式的框内安放 | 单页 UI 的一次性隆重登场（与巡礼/逐区亮相相对）；暗场霓虹调性段落的主视觉揭幕… | 描框 ~0.5s + 旋转&同时贴落 ~2.… | 中高 |
| [`page-waterfall-wall`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/page-waterfall-wall.md) | 页面瀑布墙——真实页面截图切成 3–4 列在 3D 后仰墙面上差速反向无限滚动，视差 + 镜头缓推做"内容多到流不完"的一览 | "多页面/多功能/多模板"体量感段落；montage 中段铺陈或 intro 后的产品广度镜头 | 4–6s | 中 |
| [`product-card-progressive-assemble`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/product-card-progressive-assemble.md) | 详情卡像被逐字段抓取般自建——一枚"填充光标"领先跳格，图→标题→分类 pill 依次 pop→原价出现后被划线降级… | 商品/条目详情页的能力展示；"结构化抽取""自动填充""数据自己长出来"类叙事的主镜头 | 约 5.7s | 中 |
| [`radial-wave`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/radial-wave.md) | 17×9 圆点阵列按到波源的欧氏距离错峰点亮，每点 scale 过冲到 1.5 再落回常亮，第一道波扫完后第二道亮蓝脉冲从外圈反向收拢回中心 | 产品/品牌开场的"系统上电"一拍；也用作数据网格、节点地图、覆盖范围类叙事的建立镜头 | 约 3.8s | 中高 |
| [`research-card-stack-scroll`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/research-card-stack-scroll.md) | 深色论文卡每 12 帧一张沿右下轴线飞入中心叠压，落位带 1 帧压缩，只有最上一张全清晰渲染标题+作者+摘要… | "读了大量资料/处理了海量文档"的量级交代；研究类、检索类、批处理类产品的能力镜头 | 约 4.8s | 中高 |
| [`row-embed`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/row-embed.md) | 内容行像卡片一样从空中降下、rotateX 收平、嵌入瞬间底边亮一道强调色的缝 | "结构化数据长进页面"的详情页/列表镜头；行级内容的批量入场 | 约 2s | 中 |
| [`value-stagger-gradient`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/value-stagger-gradient.md) | 16 根柱入场时 delay 是时间错峰，同时高度/色相/位移/模糊四个属性各自铺成从首到末的数值梯度；第二拍把错峰原点换成中心… | 技法演示与参数化能力的展示镜头；也可直接当数据/频谱/均衡器类界面的入场 | 约 5.0s | 中高 |
| [`wall-reveal-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/ui-entrance/wall-reveal-moves.md)<br>样式：`bento-light-up`、`wireframe-draw-on` | 整墙批量入场两式——bento 逐格点亮、蓝图描线成形，全部原位显形不位移，与 deck-deal-flyin 的飞入位移型互补成品类矩阵 | 功能墙/卡片墙/整页界面的整体亮相；内容已在原位、要"显形"而非"涌入"的段落 | 单式约 5s | 中 |

## 运镜与空间

把平面截图拍出空间感。全片大运镜不超过 2 次；信息密集的列表保持正视。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`basic-3d-scene`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/basic-3d-scene.md) | impress.js 式空间演示：卡片以不同位置/旋转/缩放散布 3D 空间，相机取各步姿态之逆依次飞行对齐… | 概念/路线图/三步法的空间化讲述；替代平面 slides 的"每一步都换个空间视角" | 约 7.5s | 中 |
| [`crash-zoom-punch`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/crash-zoom-punch.md) | 全景一拍急推到目标特写（6f），落位二选一——过冲回弹（弹性）或撞停震屏（重量） | 功能段"点名"镜头——把观众视线一拍按到目标卡/模块上；强调级用撞停 | 约 0.5s 动作 + 前后 hold | 高 |
| [`cursor-flyover`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/cursor-flyover.md) | 整页俯瞰后，相机依次飞到四个功能区 zoom-in 特写，SVG 光标先一步到位指点、点击留下涟漪并触发界面响应，最后拉回俯瞰 | 单页产品的功能巡览：一镜带观众看完四个功能区，光标当"导游手指" | 约 8.0s· 拉回 24f · hold … | 中 |
| [`depth-layer-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/depth-layer-moves.md) | 分层深度运镜——多层视差滑轨：3 层速度梯度横移出纵深，滑轨落定时主角浮起 | 平面截图要"有厚度"的段落：卡组 / 列表 / 整页的横向巡览 | 4–5.5s 持续 | 中 |
| [`graze-face-tour`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/graze-face-tour.md) | 大倾角贴面游走特写——镜头贴着 UI 表面低飞掠过（侧栏树/顶栏/列表当地形），页面文字初始悬浮在界面上空带同形软影… | 功能区巡礼（把 UI 当地景飞掠）；配合暗场+霓虹缘光做产品"内部世界"段落；界面内容逐区登场 | 单段 4–5s；可多段接力延长 | 中高 |
| [`overhead-camera-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/overhead-camera-moves.md)<br>样式：`tilt-reveal`、`overhead-tabletop-drop` | 俯拍揭示两式——tilt-reveal 俯仰抬正揭示、overhead-tabletop-drop 桌面卡阵横滑骤降扎入 | 用"俯仰角"讲故事的开场/转场：单页 establishing 用 A，多页巡视择一扎入用 B | A 120f/ B 140f | A 中 / B 中高 |
| [`space-camera-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/space-camera-moves.md)<br>样式：`exploded-view`、`drone-dive-landing` | 3D 空间化运镜两式——exploded-view 爆炸分解（构件沿 Z 炸开再合体）、drone-dive-landing 无人机俯冲降落 | 把平面页面当 3D 实体拍的高光段落；两式都是"大动作"，一支片合计 ≤2 次 | A 170f；C 105f单向俯冲 | 高 |
| [`steep-tilt-glide`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/steep-tilt-glide.md) | 固定镜头下直立页面以 60° 强透视侧立（右近左远），页面自身沿其 3D 横面方向滑移掠过镜头（物动镜不动），滑移带速度重影… | 长页面/多区块 UI 的炫技巡览（内容依次滑过固定机位）；暗场霓虹调性；与贴面运镜卡互补的"侧掠"机位 | 4s单镜；页面越宽越可拉长 | 中高 |
| [`tension-camera-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/tension-camera-moves.md)<br>样式：`bullet-time-freeze-orbit`、`pull-back-isolation` | 情绪运镜两式——bullet-time 冻结环绕、pull-back 拉远孤立，相机替观众"感受"而非"看" | 情绪节点（震撼/收束）的运镜语言；与 space-camera-moves 的"炫技大动作"互补——这两式动作小、情绪重 | 单式 5–6s；全片合计 ≤2 式 | A 高 / B 低收 |
| [`terminal-3d`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/camera/terminal-3d.md) | 三个终端窗散布 3D 空间，相机窗间飞行、途中正弦拉远，每到一窗打字机敲命令、结果逐行滑出——命令执行的空间叙事流 | 开发者产品的 CLI/工作流演示：把"三步命令"拍成三站空间旅程 | 约 8.2s | 中 |

## 数据与指标

数字、趋势、对比、前后效果。数字必须可追溯，图形与数字由同一份数据驱动。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`before-after-slider-scrub`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/data/before-after-slider-scrub.md) | 前后对比拉杆——"处理前/后"两版叠放，分割杆先猛甩后慢扫，杆过处新版"显影"揭出 | AI 增强/优化/重构类功能的效果对比段落（"用前 vs 用后"一镜讲清） | 4–5s | 中 |
| [`chart-live-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/data/chart-live-moves.md)<br>样式：`oscilloscope-stream`、`unit-dot-swarm-regroup`、`axis-rescale-shock` | 活体图表三式——oscilloscope-stream 示波流线（曲线右端实时写入+突发尖峰）… | 数据叙事段落；分别讲"实时性"、"每个数字是一个人"、"增长装不下" | 各 165–192f | 中高 |
| [`gauge-readout-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/data/gauge-readout-moves.md)<br>样式：`needle-sweep-selftest`、`tape-scroll-fixed-pointer` | 仪表读数两式——needle-sweep-selftest 满弧扫针（点火自检指针甩满全弧再回落真值）与 tape-scroll-fixed… | dashboard 开场仪式/性能指标揭晓；A 多表盘开机感，B 单指标大跳变 | A 140f/ B 150f | 中高 |
| [`scroll-brake-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/data/scroll-brake-moves.md)<br>样式：`changelog-scroll-brake`、`brake-reticle-lock` | 长卷急刹两式——changelog-scroll-brake 基本款（高速长卷指数减速精准停位+目标抬升）与 brake-reticle-l… | changelog/发布史/长列表段落："一直在发货，今天这条最大"；要给停点更强打击感用 B | A 4–5s / B 5s | 高开中收 |
| [`timeline-travel`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/data/timeline-travel.md) | 时间轴横移——镜头沿水平刻度轴加速掠过版本刻度，每过一格卡片弹立短停，末刻度急停推近 | changelog/里程碑/发展史段落（"我们一直在发货"的另一种拍法）… | 4–5s | 中高 |

## 交互与功能演示

操作演示：打字、筛选、点击、拖拽、AI 回复。按真人操作速度走，观众要能跟着做一遍。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`autolayout-gap-dial`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/autolayout-gap-dial.md) | 间距拨盘驱动布局——一排链接块带框选描边+缝隙间距标注，徽章数字逐格跳动、块被参数实时推开再弹簧回弹归位；"参数驱动布局"的可视化 | 设计工具/低代码产品的"改一个数、界面跟着动"卖点镜头；"用设计工具语义做包装"的品类语言 | ~5s | 中 |
| [`canvas-materialize-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/canvas-materialize-moves.md)<br>样式：`panel-to-canvas`、`diagram-cascade` | 内容"物化上画布"两式——panel-to-canvas 行倒卡（面板表格行沿弧线飞出… | AI/协作工具"生成结果落到画布上"的叙事段落；A 式讲"已有内容换了个存在形态"，B 式讲"从一句话长出一棵结构" | A ~5s/ B ~6s | 中 |
| [`chip-grid-single-select-blackout`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/chip-grid-single-select-blackout.md) | 五个选项 chip 以 3+2 居中排布逐个淡入；选中帧先插一帧灰色按压块，紧接数帧内底色变墨黑、文字变白并做 1→1.04→1 极轻回弹… | 单选/套餐/档位选择的交互演示；"选了它之后会怎样"的因果镜头；价格/参数结算类链路 | 约5.5s | 中低 |
| [`collab-cursor-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/collab-cursor-moves.md) | 协作光标当演员——cast-ensemble 五光标群演氛围层（错峰飞入+正弦漂移+打字 cameo+聚拢围观） | 协作/多人主题的画布场景，给画面铺"团队在场"体温 | A ~5.2s | A 低中 |
| [`glass-pill-dictation-typing`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/glass-pill-dictation-typing.md) | 一条定宽玻璃胶囊以约 1.25 倍略大弹出后缓落到位，内部自左淡到右浓铺一层强调色暖光；光标先行、随后匀速打出听写句… | 语音/AI 输入框的登场；"跟它说话"的交互提示镜头；高能段之间的一个安静过渡拍 | 约3.3s | 低 |
| [`hashtag-to-pill-materialize`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/hashtag-to-pill-materialize.md) | 话题词打字实体化——居中打出 "#word"（红实心光标恒亮），1 帧硬切变成宽大胶囊标签，hold 后缩小左移落到页面标签位… | 标签/分类/关键词功能的演示段（笔记 app 打 tag、话题聚合）… | 120f——打字 ~40f + 硬切胶囊 h… | 中 |
| [`picker-carousel-feature-cycle`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/picker-carousel-feature-cycle.md) | 移动端风竖向选择器——焦点药丸不动、内容穿过它，每项带明显 outQuint 减速吸附后完全静止，按到中心距离分层控制透明度/字号/灰度… | 逐个念出功能名/场景名的列表镜头；"选一个"的交互演示；移动端产品的 picker 类控件展示 | 约3.6s | 中 |
| [`segmented-thumb-hero`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/segmented-thumb-hero.md) | 分段控件 thumb 位移当主角特写——超大胶囊 segmented control 弹簧浮入，描边箭头光标画外滑入按下… | "模式切换/二选一"功能的宣告镜头（demo 的 video-shotcraft Prompt→Film… | ~3.5s | 中 |
| [`theme-switch-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/theme-switch-moves.md)<br>样式：`theme-sweep-toggle`、`palette-theme-ripple` | 主题切换两式——theme-sweep 斜向扫场（边界扫过处就地换肤）与 palette-ripple 组合款（⌘K 面板收缩成点… | 深色模式/主题功能的叙事段落；同一 UI "在你眼前变色"而非切到新场景 | A 140f/ B 156f | A 中 / B 中高 |
| [`type-and-filter`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/type-and-filter.md) | 真实 UI 上打字搜索、网格自己收敛成一张卡、点击穿透进详情页 | 功能演示的"操作叙事"段；搜索/筛选/进入详情的任何交互链路 | 约 2.5s | 中 |
| [`voice-waveform-live`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/interaction/voice-waveform-live.md) | 录音胶囊实时声纹——64 根细竖条随"说话"起伏，说话时中部高耸、停顿缩成点线，波形从右往左滚动；说→停→说→提交塌缩的完整表演 | 语音输入/AI 助手"正在听你说"的功能镜头；无 UI 内容可展示但需要持续活性撑画面的段落 | 172f | 中 |

## 转场

两镜之间的关系：递进、并列、反转、章节切换。先想清两镜是什么关系再选转场，一支片不要把每种都用一遍。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`bottom-push-stack-wipe`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/bottom-push-stack-wipe.md) | 底边上推换章——新场景连底色整屏从底边向上推入，把旧场景物理顶出画外，连推数章各配一种饱和底色，内容钉死在各自色底坐标系里随底色走 | 多章节产品片的换章骨架（每章一个卖点一种底色）；需要"翻页节奏感"贯穿全片的段落切换 | demo 三连推 170f… | 中 |
| [`card-flip-reveal`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/card-flip-reveal.md) | 功能卡 3D 翻面揭示——卡片沿 Y 轴翻 180°，正面 UI 翻到侧棱最薄处掠过一道随角度移动的受光，背面揭出大号结论数字… | "功能→成果"的成对叙事：一排功能卡逐张翻出各自的指标/结论；元素级转场卡 | 全程 150f；单卡 4f 预备 + 16f… | 中高 |
| [`card-flock-tumble`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/card-flock-tumble.md) | 三张 UI 页卡从侧棱薄边 3D 翻飞成阶梯站定（全程清晰、样条连续丝滑），站定后保持慢转不停，快速收束吸入中心，炸出单个湍流烟雾环扩散… | 能量高潮段（功能页群→品牌口号的爆点转场）；霓虹/极光暗场调性；"多页面能力"收束成一句话的段落 | 翻飞 ~1.5s + 慢转展示 ~0.3s … | 极高 |
| [`circle-match-iris`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/circle-match-iris.md) | 圆心匹配光圈切——光圈从页面上圆形元素的圆心炸开，圈内新页的圆形图表接在同一个圆上；匹配剪辑给光圈一个语义锚点 | 前景有圆形元素（头像/图标/圆钮）、后景有圆形主体（donut 图/圆环进度）的接缝；转场技法卡 | 5.5s / 165f | 中高 |
| [`gradient-transition`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/gradient-transition.md) | 背景在 linear、radial、conic 三类 CSS 渐变间平滑过渡——角度、色标、中心、半径逐参数插值，段间交叉淡化换类型 | 氛围底/章节底色的连续变奏；给静态排版段落提供"活着"的背景层 | 约 6.7s | 低 |
| [`line-carry-transition`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/line-carry-transition.md) | 线条接力横移转场——场景 A 的进度条延伸出画，镜头跟线横移，线在移动中拐角围出场景 B 的卡框，全程无剪切 | 两个有图形亲缘的场景之间（进度条→卡框、下划线→图表轴）；一支片子的招牌转场位… | ~6.3s / 190f | 中 |
| [`mosaic-reframe`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/mosaic-reframe.md) | 12 张瓦片在规则网格、feature mosaic、对角瀑布串三种排版间连续变形，位置宽高各自插值、逐片微错峰，段间留 hold | "同一批内容多种看法"的陈列转场：作品集/模板库/相册产品的布局能力展示 | 约 7.1s | 中 |
| [`page-turn-transitions`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/page-turn-transitions.md) | 整页体块转场——barn-door-split 对开门裂幕（旧页裂两半滑出、新页迎上） | 章节级换页：新旧交替的两个大段落之间的"翻篇"仪式；与 shot-transitions 系（镜头交棒）分工——那是"航… | 单式 150f，约 5.0s | 中高 |
| [`print-texture-transitions`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/print-texture-transitions.md) | 印刷质感转场——ink-bleed-reveal 墨渗揭示（须状渗边洇开吃掉旧景） | 换景接缝的纸墨审美款；与交棒三式/穿越式并列的第三族——"介质显影"型转场 | 4–4.5s | 中 |
| [`shot-transitions`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/shot-transitions.md)<br>样式：`flash-cut`、`whip-pan`、`mask-wipe` | 镜头交棒三式——推进流白、whip-pan 甩镜（急刹款）、mask-wipe 穿窗（纵深款），按能量落差与接缝语义选型 | 任何两镜衔接处（技法卡，分镜阶段排完镜头后逐个接缝选一式） | n/a | n/a |
| [`tear-streak-transitions`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/tear-streak-transitions.md) | 撕裂转场——glitch-displace 噪声撕裂（16 横条错位抖动中硬切），数字故障语义的条带级撕裂 | 高能换页：数字故障/断裂语义；页面完整性不破、能量拉满的条带级撕裂 | 前态 ≥40f + 撕裂 16–24f + … | 高 |
| [`transition-hidden-cut`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/transition-hidden-cut.md)<br>样式：`invisible-cut`、`versus-slam`、`light-leak-burn` | 藏切点转场三式——前景遮挡隐形切、对撞开屏、暖色漏光，硬切藏进遮挡/撞击/光峰的 1-3 帧里，观众看不见剪刀 | 两镜衔接处需要"无痕换景"或"仪式感开屏"时（技法卡，与 shot-transitions 三式同层选型） | n/a | n/a |
| [`transition-travel`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/transition-travel.md) | 穿越式转场——字腔穿越：巨型章节标题的字形就是一扇窗，镜头钻进字形笔画完成换景 | 前后两镜存在"元素/容器"级空间关系的接缝（技法卡，与 shot-transitions 三式互补选用） | n/a | n/a |
| [`white-flash-logo-simplify-cut`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/white-flash-logo-simplify-cut.md) | 液态金属质感的彩色词标静置流光，蓄力后从字心炸出一记白闪过曝，曝光回落时同一位置已是扁平版字标——一次闪白完成质感降维 | 品牌段落收束（华丽演绎→干净定妆）；情绪从炫技切换到正式宣告的转场拍 | 约 4s | 中高 |
| [`wipe-transitions`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/transition/wipe-transitions.md) | 几何擦除转场——blinds-slice 百叶窗切条（12 根 3D 叶片错峰翻面成波，波扫过后整页由 A 换成 B） | 新旧页都不动、一条几何边界扫过完成交接的通用转场；不依赖构图里有合适元素，哪儿都能用 | 前态 ≥20f + 擦除 ~56f + 收尾… | 中 |

## 节奏与蒙太奇

快切、蒙太奇、节拍冲击。只放在全片能量最高的 2–3 处，整画面级冲击全片不超过 3 次。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`beat-cut-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/rhythm/beat-cut-moves.md) | 硬切当节拍乐器——连闪定格：三次白闪各硬切同一画面的一个裁切（全景→卡片→特写），快门余韵沉降后停在特写收束 | 高光段落把"切"本身打成鼓点；颁奖连拍式的仪式感、关键信息的加冕 | 全程 140f ≈4.7s | 高 |
| [`beat-step-list-theme-cycle`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/rhythm/beat-step-list-theme-cycle.md) | 三通道节拍器——深色场形容词列表逐拍上移一行，视口中央固定胶囊"接住"下一个词并换色，整场底色同拍跟换；行、色、场三通道锁死同一拍点 | "同一产品多种气质/多主题展示"段落（modern/playful/expressive 式形容词连打）… | 铺垫 30f + 每拍 18f × 拍数 +… | 高 |
| [`panel-grid-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/rhythm/panel-grid-moves.md) | 分格节奏——comic-panel-split 漫画斜格劈出同一主体的三个机位，咔咔咔三格定格后末格斜边吃屏成海报 | 把"格子"当节奏器：同主体多机位定格并列，逐格踩拍劈出；吃拍点 | 156f ≈5.2s | 中高 |
| [`quad-split-parallel-scenes`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/rhythm/quad-split-parallel-scenes.md) | 画面硬切 2×2 四宫格，四个象限并行跑各自的微场景（打字、急推、逐词、交互链），关键节拍错开 3–6 帧制造信息轰炸 | 节奏段"功能很多、同时发生"的蒙太奇拍；预告片中段的密度峰值 | 90f | 高 |
| [`rhythm-interrupt-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/rhythm/rhythm-interrupt-moves.md) | 打断节奏——jump-cut-punch-in 三级跳切推近：同构图三次无补间硬跳放大，逐级逼近目标 | 用"打断连续性"本身当节奏器：顿挫推近（A）；与 beat-cut-moves（切点排布）互补 | A 135f ≈4.5s | A 中 |
| [`sakuga-timing-shift`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/rhythm/sakuga-timing-shift.md) | 一拍三转一拍一——元素先以每 3 帧一步的手翻书顿挫移动，高潮瞬间切成逐帧丝滑冲刺，帧率量化的突变本身就是看点 | 单元素的强调性位移（卡片入场、指标冲线）；需要"手工感→高潮爆发"反差的段落 | 150f | 中高 |
| [`speed-ramp-freeze`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/rhythm/speed-ramp-freeze.md) | 帧号非线性 remap 的节奏手法——定格标注（流动→定格圈注→解冻） | 卡片流/长横移中把一个重点"停下给人看"；教学解说、评审语境 | 定格标注全程 158f | 中高 |
| [`trailer-grammar-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/rhythm/trailer-grammar-moves.md) | 预告片语法一式——trailer-bumper 前置速剪钩子：三镜 9f 速剪 + 黑场静默一拍，再开场标题 | 预告片的开场钩子（cold open）：正片前先塞三个最抓眼的镜头，再静默一拍正式开场 | A ~4.7s | A 高 |

## 光效与强调

聚光、扫光、描边、粒子等强调手段。一镜最多给主角用一次，光效要裁进圆角里。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`assemble-then-type-flyin`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/assemble-then-type-flyin.md) | 空的暗底网格上，无文字的组件骨架先从四面八方飞入贴合；随后各处文字逐字从 3D 空间旋转着飞来落位，先大标题后小标注，全部落位后页面成形 | 页面/海报"自己长出来"的开场；排版类产品的能力展示；从骨架到成稿的两段式叙事 | 约5.6s | 中高 |
| [`aurora-bloom-bg-flip`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/aurora-bloom-bg-flip.md) | 浅灰底从底部升起紫橙柔焦 blob，随后整个底色在约 0.36s 内压暗到近黑、blob 压成余晖… | 叙事转折点（"多年以来…→一切都变了"）；品牌片从铺垫拉到重音的那一拍；深浅色系之间的段落切换 | 约5.2s | 由低到高 |
| [`brand-frame-snap`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/brand-frame-snap.md) | 品牌色画框语法——一圈粗纯色画框先于内容长出包住全屏，录屏窗口落进框内；模式切换时整圈画框同帧硬翻色+窗内布局同帧换… | 双模式/双章节产品片的全片包装层（蓝=模式A、绿=模式B 颜色编码）；真实录屏素材的品牌化包裹 | 单次翻色 ~4.7s；画框本身可全片驻场 | 中 |
| [`fui-hud-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/fui-hud-moves.md) | FUI/HUD 准星咬合——reticle-lock-on 四个 L 形角标组成的取景框从画外飞入、超调回弹后咬合锁定目标 | 任何"看这里"的目标点名（替代箭头圈红，画面不冻结） | 2–3s | 中高 |
| [`glow-flyline-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/glow-flyline-moves.md)<br>样式：`glow-orb-ambient`、`flyline-arc`、`orb-flyline-relay` | 暗场光斑与飞线三式——glow-orb-ambient 光斑底噪、flyline-arc 飞线连接… | 全片唯一暗场段落的氛围与数据叙事：铺底噪用 A、讲数据流向用 B、要背景给前景搭腔用 C；Linear 官网味 | A 170f/ B 140f/ C 165f | A 低 |
| [`icon-performance-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/icon-performance-moves.md) | 图标表演——attention-bounce 求关注弹跳（图标连跳递增+落地压扁+镜头被吸引） | 半屏级 icon 特写段落；新功能引出 | 156f | 蓄势引入 |
| [`impact-feedback`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/impact-feedback.md)<br>样式：`hit-counter`、`anime-impact` | 命中反馈两式——hit-counter 连招计数（顿帧+伤害数字+combo 跳字）… | 元素落位/撞击的"命中一瞬"——给砸入、撞停加游戏级手感；按强度阶梯选式 | n/a | 高 |
| [`light-play-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/light-play-moves.md)<br>样式：`spotlight-sweep`、`sheen-sweep` | 光效两式——spotlight-sweep 聚光扫字、sheen 单点扫光 | 把光当另一种笔触（扫/擦）：暗场标题揭示（A）、主角卡加冕（B） | A 170f ~5.7s / B 150f … | A 中 / B 低 |
| [`radial-ripple-phone-chips`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/radial-ripple-phone-chips.md) | 暖沙底四层同心圆错相呼吸如水波，中央手机 mockup 屏内 feed 自动缓滚，两侧白色 chip 先后 spring pop 入场并悬浮 | 移动端产品的"这就是它"定格镜头；功能点分列两侧的介绍段；片头/片尾的产品全景 | 约5.6s | 低 |
| [`riso-print-hits`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/riso-print-hits.md) | 套印错位冲击帧——riso-misregistration-hit 单发：标题撞停瞬间裂成双色 riso 印版，抖两下"啪"地套准 | 标题/卡片的命中强调，纸墨审美版的"故障闪"；全片 1–2 次的单发高潮 | 4s | 高 |
| [`scan-bracket-sweep`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/scan-bracket-sweep.md) | 文档弹到中央，四角落下 L 形取景括号，一条扫描光带拖着渐变尾迹在文档上往复扫 5 趟——文档全程静止，只有光在读它 | "正在解析/校验这份内容"的过程镜头；文档类产品的能力演示；上传→分析链路的中段 | 约5.0s | 中低 |
| [`scanline-annotate-focus`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/scanline-annotate-focus.md) | 一条扫描线自上而下匀速掠过已存在的页面，越过哪块区块的下缘，哪块就被四角取景框从外扩处弹簧收拢对准（一次过冲）… | "AI 正在读你的页面/品牌"的分析镜头；设计系统/品牌规范的拆解介绍；产品能力的自我说明段 | 约5s | 中 |
| [`scanline-assemble-flyin`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/scanline-assemble-flyin.md) | 页面开场是一张只有网格与虚线槽位的蓝图画板，一条亮扫描线自上而下掠过；扫到每个槽位，该处组件就从画外飞入过冲贴合… | "页面自己生成"的开场；AI 建站/自动排版类产品的核心演示；从空白到成品的能力叙事 | 约5.2s | 中高 |
| [`slam-entrance-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/slam-entrance-moves.md)<br>样式：`kanada-perspective-snap`、`score-slam`、`impact-burst-kit` | 高能砸入三式——kanada-perspective-snap 金田透视急停、score-slam 比分砸落… | 主角卡/KPI 卡的重拳入场；impact-feedback 管落位后的反馈，本卡管入场本身就是冲击 | 单式动作段 6–22f + 冲击余波 ~16… | 高 |
| [`spotlight-sweep-moves`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/effects/spotlight-sweep-moves.md)<br>样式：`glow-wake-sleep-panel`、`slide-spotlight-pan`、`corner-spotlight-reveal` | 暗场聚光显影三式——A 醒睡扫过（光到即亮光走即暗）、B 贴边泛光横摇（紫光贴 UI 边缘渗入+聚光匀速右移）… | 暗色调品牌片里逐个介绍 UI 面板/功能区；黑场开场把界面"点亮"登场；段落间光转场 | 单式 3.5–4.5s；A/B 可串联成巡礼… | 中低 |

## 收尾

收尾与行动号召。全片能量最高点之一；字标或行动号召落定后停 1 秒以上。

| 卡名（样式） | 它做什么 | 什么时候用 | 时长 | 能量 |
|---|---|---|---|---|
| [`grain-dissolve`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/outro/grain-dissolve.md) | 整行字爆裂成沸腾颗粒噪点并浮现斜纹选区框，噪点云急速凝聚成更大号发光短字标，位移衰减归零定格 | 收尾"XX. Now Live"式上线宣告；长句信息压缩成品牌短标的能量聚合拍 | 约 2.0s | 中高 |
| [`logo-shrink-wordmark-lockup`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/outro/logo-shrink-wordmark-lockup.md) | 霓虹切口大环快速收束成中央实心小白 O、过冲刹车时换成 video-shotcraft 标志，图标左移让位… | 片尾品牌定妆：从满屏图形能量收束到"图标+字标+标语"的标准 lockup | 约 4.4s | 中 |
| [`neon-triple-marquee`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/outro/neon-triple-marquee.md) | 三行对向霓虹跑马灯 recap——三连词空心霓虹灯管巨字上中下排满一面斜拍的砖墙，奇偶行反向匀速无限横滚，三行按 1/3 相位轮流点亮… | 片尾主题词复读机段落；三连词口号的"余韵"拍法；音乐段无旁白铺陈 | 4–5s | 中高 |
| [`outro-group-photo-launch`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/outro/outro-group-photo-launch.md) | 全片元素从四面八方飞来围住字标合影，crane 落机位+舞台光+金尘做成发布会收场 | outro/品牌收尾；多功能产品的"全家福"式终镜 | 约 4.8s | 峰值 |
| [`ui-strip-away-outro`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/outro/ui-strip-away-outro.md) | 减法式收尾——点击 Publish 后整个编辑器 UI 从外围到中心层层错峰蒸发，黑场上只剩那颗按钮滑到屏心放大，按钮再淡出交棒字标定版 | "发布/完成"语义的 outro；想讲"一键之后一切复杂性消失"的产品收尾 | ~4.8s | 中 |
| [`ui-to-brand-morph`](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/references/shots/outro/ui-to-brand-morph.md)<br>样式：`icon-flip-bloom`、`input-morph-assemble` | UI 变品牌两式——icon-flip-bloom 图标 Y 轴翻扁成竖线… | 品牌收尾/outro 前最后一拍；"你每天用的那个 UI 就是这个品牌"的视觉论证 | A ~4.3s/ B ~5.6s | 中高 |

## 上游有、本库不带的东西

- Ink Press 完整宣传片模板、动效工作台、剪映工程导出和社交平台发布脚本：需要时到上游仓库按其文档使用；对外发布仍须用户对这一次的授权，不经上游脚本直接发布。
- Freesound 音效与 Mixkit 背景音乐：逐个核许可，CC BY 署名随成片交付；许可不明的不用。
- Remotion 本身有独立许可：个人和小团队免费，公司可能需要付费，商用前按组织规模核对其当前条款。
