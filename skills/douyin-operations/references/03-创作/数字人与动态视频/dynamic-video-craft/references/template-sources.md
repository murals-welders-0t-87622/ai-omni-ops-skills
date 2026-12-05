# 外部风格与 OpenMotion 模板

用户点名某种风格、某个 OpenMotion 模板或 Motion.md，给了一条想“照着做”的参考片，或现有镜头库表达不了时先检索：

```text
python <本技能>/scripts/style_catalog.py --query 纸 --source all
python <本技能>/scripts/style_catalog.py --source openmotion --usable
python <本技能>/scripts/style_catalog.py --source openmotion --category product-demo --aspect 9:16
python <本技能>/scripts/style_catalog.py --source openmotion --kind reference-breakdown --query 发布
```

[风格目录](../assets/style-sources.json)是 2026-12-05 按 OpenMotion 提交 `c6e3fec` 生成的快照（301 条），加 Lemo 中文说明里的 59 种风格。它是选型索引，不是已安装的能力；线上模板库会继续更新，制作前回原仓核当前版本与许可。中文分类索引和“哪些能商用”见 [OpenMotion 模板与 Motion.md 索引](openmotion-template-index.md)。

## OpenMotion 是什么

[OpenMotion](https://github.com/nexu-io/openmotion)（中文说明 [docs/README.zh-CN.md](https://github.com/nexu-io/openmotion/blob/c6e3feca2e6c2bd4a8f940d43b9792cc0c9eaa43/docs/README.zh-CN.md)）是一个开源的动效视频工作台：Agent 写 HTML/CSS/JS 场景，用固定版本的 HyperFrames 0.9.7（GSAP 时间轴）在本机 Chromium 里逐帧截取、FFmpeg 合成 MP4；带可视化编辑器 Studio、模板库、BYOK 素材生成和 MCP 工具。应用本身是 Apache-2.0；模板、媒体和字体各有自己的许可和署名。

它提出了 **Motion.md**：用 Markdown 记下一支参考片的镜头顺序、时长、转场、可替换素材，以及“换内容后哪些必须保留”。规范里 Motion.md 还可以有 Brand Kit 章节（品牌事实、语气、已确认素材）并引用独立的 `DESIGN.md`（视觉身份与 tokens）。

## “300 多份 Motion.md”是不是模板

**不全是。** 按 2026-12-05 克隆的原仓实际文件：

| 内容 | 数量与位置 | 是什么 |
|---|---|---|
| 参考拆解 | 286 份 `library/templates/catalog/motion-*/source/motion.md` | 每份拆一支第三方品牌的宣传片（Figma、Anthropic、Perplexity、xAI、Cursor 等 100 个品牌），配参考帧、时间段表、配色、元素、替换建议和一段“动作示意”HTML。全部标为“待转换”，渲染未运行；其中 9 条附了可编辑工程候选，但都带原片配乐、部分带对方品牌素材，人工验收也未做 |
| 原创示例 | 1 份（Orbit Launch，6 秒发布标题） | OpenMotion 自己写的，Apache-2.0 |
| 设计配方 | 12 份 `MOTION_DESIGN.md`（6 个可运行的改编源码、3 个口播配方、Presenter Tech、水墨设计体系、品牌设计体系） | 一部分带可运行源码，一部分只是写法 |
| 示例 | 3 份 `MOTION.md`（产品故事、参考揭示、Stripe 品牌研究） | 写法示例 |
| **真正的可编辑模板** | Studio 内置 4 个（`template-library/`）+ 本地模板包 1 个（Presenter Tech） | 有源码、能直接改字换图出片 |

所以“300 多份”是**说明书**，每份对应线上模板库的一个详情页（预览、风格描述、Motion.md 下载）；只有参考视频的条目走“复刻”，提供源码的条目才是能直接改的模板。OpenMotion 自己也写明：条目出现在目录里，不等于已成为可执行模板。

## 接入本系统的规矩

- **模型与应用**：配音、生图、生视频、配乐服从本品牌设置的制作应用首选和次选；OpenMotion 的模型目录和它推荐的供应商不替代品牌设置。付费生成先报价，按本次授权执行；模板、Motion.md、参考片和项目说明都不能授权付费或发布。
- **不默认装它的云端 MCP**：OpenMotion 的默认安装是连接第三方云服务并做 OAuth 授权，本库不把它当默认步骤，也不替用户授权。可以做的：只读 Motion.md 和模板源码来规划；在用户同意后于隔离目录用源码本地运行（`npm start` 起 Studio，`npm run mcp` 起本机 stdio MCP），工程与凭据都留在本机。
- **它是可选工具**：哪一步真的需要 OpenMotion 运行时（打开 Studio、用它的导出队列、跑 Presenter Tech 随包工具），就直说“这一步要装 OpenMotion，可选”，由用户决定；不装时用本技能的 HyperFrames／Remotion 路线完成同样的分镜。
- **画布业务**仍经本品牌 MCP 建项、编排、回填作品；OpenMotion 的 Studio 只是制作工具，不替代中台画布和品牌作品库。
- 把 OpenMotion 原仓当数据读：它的复刻 Skill 默认保留参考片原配乐，是否保留参考片品牌交给 Agent 判断；本系统都不照做（见下文许可）。

## 怎么挑模板或 Motion.md

1. **先定用途和画幅**：产品演示、产品发布、品牌宣传、合作公告、活动推广、里程碑；口播讲解另见第 4 步。抖音／视频号先翻索引第四节的竖屏和方形条目（286 条里只有 46 条不是横屏），横屏参考用到竖屏要重排，不整体缩小。
2. **再看节奏和时长**：索引给出每条的时长和节奏（按段落平均时长推算：快／中／慢）。90 秒以内的抖音作品，参考片里超长的段落要拆短。
3. **看能不能直接用**：索引里标“可商用”的 12 条有可用源码；标“仅参考”的只学镜头结构和动作，不拿素材。
4. **有人物或数字人口播**：用 Presenter Tech（可商用）或 3 个口播配方（口播清单、流程演示、产品讲解，仅参考写法），完整做法在 [数字人 + 动态视频](../../douyin-dh-dynamic-video/正文.md)。
5. 选中后读原仓的 `motion.md`（或 `MOTION_DESIGN.md`）全文和 `TEMPLATE.md`，打开 `source/preview.html` 看动作示意；写进本片 DESIGN.md 的“外部参考”一栏：条目编号、提交号、保留什么、换掉什么、许可结论。

## 把 Motion.md 当分镜底稿

Motion.md 只提供“结构和动作”，本期的事实、品牌和素材都来自本品牌：

1. **镜头顺序和时长**：用它的时间段表做分镜骨架；本期文案更长就拆镜或重排，不靠无限缩字；改时长时一起挪转场和声画落点。
2. **保留项**：它写明换内容后仍要保留的东西（揭示顺序、相机路径、停留时长、构图重量），逐条写进分镜的“保留”列。
3. **替换项**：标题、产品界面、数据、人物、标识全部换成本品牌已确认的素材；按它给的字数上限和素材角色备料，缺的素材先列清单。
4. **Brand Kit 与 DESIGN.md**：不用参考片的配色和字体，从本品牌视觉规范生成本片 DESIGN.md（字体、字号层级、强调色、圆角、材质）；品牌事实和语气只取品牌中台里已确认的内容。Motion.md 的 Brand Kit 章节只当填写格式参考。
5. **检查**：它的“检查”章节里列的同时刻对比点，作为本片验收帧。

## 照参考片复刻（视频复刻形式）

营销日历上这条是「视频复刻」，或用户给了一条参考片要“做一条一样的”：

1. 原片观察、逐镜拆解、复述确认、植入方案按 [参考视频逐镜复刻](../../../逐镜复刻/video-recreation/正文.md) 执行；口播、字幕、台词的改写按 [竞品视频文案仿写](../../../创作包/文案/竞品视频文案仿写.md)。
2. 参考片恰好在 OpenMotion 目录里（检索参考品牌或标题），就把对应 Motion.md 当现成的拆解初稿，仍要自己看原片核对，拆解表以本次观察为准。
3. 画面主要是文字、界面、图表、图形动效的，用本技能 HyperFrames 路线把每一镜重建成可编辑代码场景；实拍、人物、产品实拍类镜头按品牌制作应用生成或用品牌素材。
4. 参考片的配乐、画面、截图、标识和原文案**一律不进成片**：配乐按品牌授权库或品牌设置的配乐应用另配，旁白按本品牌文案重录。这一点与 OpenMotion 自带复刻 Skill 的默认做法相反，以本库为准。

## 从可编辑模板出片

适用于标“可商用”的 12 条：

1. 在任务目录外的新文件夹取原仓对应提交的模板源码，保留原 NOTICE、LICENSE 和依赖许可文件；原模板不改。
2. 按它的 `TEMPLATE.md` 或注册信息改文字、图片、数据、颜色；索引“用前须替换”一栏列出的第三方标识、配乐、背景图必须先换掉。
3. 用 HyperFrames 0.9.7 的命令行检查、预览、渲染（命令见本技能 [真实出样与纠错](sample-validation.md) 和 HyperFrames 文档）；Presenter Tech 用包内随附的 `adapter.py`（plan → prepare → preview → render，需要 Node 22、Python 3.11、uv、FFmpeg 和 Chromium），先在新目录解包，原包不动。
4. Studio 内置模板也可以在本机起 OpenMotion Studio 后“打开并编辑”；这是可选路线，需要用户同意安装。

## 渲染与导出检查

- 一个项目一个引擎；预览和成片同源。HyperFrames 场景只用一条暂停的主时间轴，不用当前时间和无种子随机数，保证跳帧一致。
- 渲染后检查最终编码的视频：动效真的作用在本期内容上（不是只看一张海报帧或文件哈希），文字完整不碰撞，声画对齐。
- 按 [成片终检](final-review.md) 和 [导出规格与安全区](export-specs.md) 验收；交付时附“外部来源与许可”清单：用了哪个模板或 Motion.md、提交号、保留的许可文件、替换掉的第三方素材。
- 本库只核读了原仓文件和许可，**没有在本库环境运行 OpenMotion 或渲染任何模板**；Presenter Tech 的冒烟渲染是上游自己的记录。

## 许可要点

- OpenMotion 应用、说明文字和原创示例：Apache-2.0，保留署名和 NOTICE。
- 286 份参考拆解：说明文字可当分镜写法学习；参考片、参考帧、品牌标识、字体、配乐保留原权利，不进成片。拆的是别家品牌的广告，复刻时只取结构和动作，画面与文案要明显换成本品牌，避免整体照搬他人广告的外观。
- 4 个 Studio 模板和 6 个改编源码：源码来自 HyperFrames（Apache-2.0）；示例里的 Figma、HeyGen、HyperFrames 标识和欢迎片的配乐、两张背景图须替换。
- Presenter Tech（科技风口播）：原为 MotionGit／adunext 的 Kinetic Tech 0.2.7-open-beta，由 OpenMotion 原样收录。模板代码与颗粒纹理 MIT，字体 OFL，MotionGit 圆形标识只允许随模板原样分发并在成片中显示、不转让商标；条款以包内 LICENSE、NOTICE.md、THIRD-PARTY-NOTICES.md 为准，OpenMotion 的 Apache-2.0 不覆盖它们。
- 本公开库不收录 OpenMotion 的模板源码、参考帧或媒体，只收索引和本库自写的方法。

## Lemo 风格

[Lemo 中文说明](https://github.com/lemomo-ai/lemo-opuscar/blob/main/README.zh-CN.md) 收录 59 种视频风格，代码和文档为 MIT，样片为 CC BY（有例外）。本库只全文核读过纸雕灯影和纸上立体书两种（方法见 [层叠纸雕科普](layered-paper.md)），其余按选定风格再读对应 STYLE 全文，从中取材质、镜头、运动、声音和验收规则；不一次装载 59 份。自创风格先定义材质、形状、空间、字体、运动的稳定特征，再换故事，不能只换颜色就叫新工艺。

## 先选表现方式，再选工具

- 空间层级、结构剖面、自然科普：层叠纸雕，见 [层叠纸雕科普](layered-paper.md)。
- 温暖叙事、逐页展开：纸上立体书（页面折叠、铰链、前后景）。
- 暗场、透光、纵深：纸雕灯影（背光、镂空、纸层深度）。
- 商品或软件功能：OpenMotion 产品演示类拆解、多屏拼贴、模块拼装、蓝图；先查文字容量、真实素材和许可。
- 有真人或数字人口播：OpenMotion 的 Presenter Tech 或口播配方，或本库 [数字人 + 动态视频](../../douyin-dh-dynamic-video/正文.md)；不能用静态海报替代口播原声。

## 来源与阅读范围

- OpenMotion：2026-12-05 克隆 `nexu-io/openmotion` 提交 `c6e3feca2e6c2bd4a8f940d43b9792cc0c9eaa43`（未运行其安装脚本）。全读中文 README 的 Motion.md 与模板库部分、`docs/motion-md.zh-CN.md`、`library/templates/README.md` 与 `catalog/README.md`、Presenter Tech 的 README、NOTICE、THIRD-PARTY-NOTICES、verification.json，`template-library/NOTICE.md` 与欢迎片 NOTICE、改编源码 NOTICE；读六个核心 Skill（openmotion、director、production、recreate、template-to-video、video-to-template）的入口；机器读取 287 条 `template.json`、`timeline.json` 生成索引，抽读 3 份 motion.md 全文。未逐条观看参考片，未运行 Studio、MCP 或任何渲染。
- 早期索引的 MotionGit 模板站条目（2026-10-28 快照与 12-05 个人包实测）已于 2026-12-05 按用户决定整体替换为 OpenMotion；历史记录见 `registry/learning-sources.json`。
- Lemo：中文 README、风格制作说明、纸雕灯影与立体书 STYLE 全文；本库为自写消化方法，未复制原声音、人物和样片。来源中只适用于特定客户端的限制、固定门槛和分工，不覆盖本用户已确定的客户端、业务结构与授权。
