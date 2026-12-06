# 中台生成接口与提示词对照

> 编号 `xiaohongshu-operations/03-创作/prompt-library-index`（编号不变）。2.11.0 改题重写：原“提示词库索引与硬性输出规范”里四类笔记的边界已移到[笔记类型写法](文案/笔记类型写法.md)，出图硬规则已移到[出图规范与生成](封面/出图规范与生成.md)，原文里另一台电脑的本机路径和“必须读某个本机文本文件”的要求不再适用。本页只说明两件事：中台的小红书生成接口各做什么、哪些会触发生成；中台内置提示词原文放在哪里备查。工具名和参数以当时连接实际返回的为准（本页依据 2026-12-06 测试安装的工具定义）。

## 一、接口一览

| 工具 | 做什么 | 会不会触发生成 |
|---|---|---|
| `get_xiaohongshu_marketing_calendar_options` | 读最近一期小红书营销日历的选题，拿到 `calendarItemId` | 否，只读 |
| `get_xiaohongshu_original_reference_templates` | 读原创笔记的参考模板分类和模板项（可按分类筛） | 否，只读 |
| `get_xiaohongshu_material_library_items` | 读素材库里可用于二创的对标作品 | 否，只读 |
| `get_recent_xiaohongshu_original_works` | 查最近生成的原创笔记结果和状态 | 否，只读；**结果不明时先用它查原单** |
| `generate_brand_copy` | 按品牌“AI 文案”偏好生成对外文案；小红书笔记用途选 `xhs_note`，平台写小红书 | **会**（调用文案模型），同一 `requestId` 只提交一次，重试沿用原编号 |
| `create_xiaohongshu_original_note` | 原创图文一体化生成：文案 → 配图规划 → 出图 | **会**，可能计费，要这一次的授权 |
| `create_xiaohongshu_rewrite_note` | 基于素材库对标作品的二创图文一体化生成 | **会**，可能计费，要这一次的授权 |
| `xiaohongshu_workbench_write` 的 `imageStart` | 在小红书画布里单张出图，带一张参考图作图像输入（默认做法） | **会**，见[出图规范与生成](封面/出图规范与生成.md) |
| `create_design_work` | 画布不可用时的单张出图（封面、内页、知识卡） | **会**，同上 |

**三条规矩**：会触发生成的工具，要用户对这一次的授权；不为了归档、“先看看效果”或重复保存而调用（成品在小红书画布 `saveNote`，保存即进「作品 · 图文」）；结果未知先查原单，不重复提交。

## 二、`create_xiaohongshu_original_note` 的参数

| 参数 | 说明 |
|---|---|
| `calendarItemId` | 日历选题编号（从日历选项读）；有就优先用，中台会带上选题上下文 |
| `customTopicName` | 没有日历选题时的自定义选题名（旧写法 `topic` 同义） |
| `productId` | 关联产品 |
| `accountRole` | 账号身份：品牌号、员工号、达人号（BRAND、STAFF、TALENT），影响口吻 |
| `imageCount` | 图片张数，2–10；按[组图与内页规划](封面/组图与内页规划.md)定，小红书默认不少于 3 |
| `includeMarketingPlan` | 是否带上营销策划方案 |
| `additionalInstruction` | 补充要求（旧写法 `styleHint` 同义）：内容任务、笔记形式、笔记类型写法边界、关键词、承接、禁止事项写在这里 |
| `noteTitle` | 直接指定标题 |
| `noteContent` | 直接提供正文；**有值时跳过文案生成，直接进入配图规划和出图**——正文已审定、只要中台配图时用 |

`create_xiaohongshu_rewrite_note` 的参数：`sourceMaterialId`（素材库对标作品编号，先用 `add_xiaohongshu_note_to_material_library` 把对标笔记加入素材库）、`productId`、`accountRole`、`includeMarketingPlan`、`additionalInstruction`。二创的拆解和重写要求按[爆文二创流程](二创/爆文二创流程.md)写进 `additionalInstruction`。

## 三、中台一体化生成的流水线

```text
选题上下文（日历条目或自定义）＋产品＋账号身份＋营销策划方案＋补充要求
→ 文案（按笔记类型：通用、科普、测评、避坑；二创走二创文案）
→ 配图规划（张数、每张的字、版式与视觉）
→ 出图（竖版 1242×1660，按品牌“AI 图片”偏好的应用）
```

**怎么用才稳**：

1. 默认“分步”：先用 `generate_brand_copy` 生成正文，Agent 按文案方法审读改稿、过违禁词检查；定稿后在小红书画布里照日历条目的参考图逐张出图，再 `saveNote`。这样文案和图片的质量由我们把关，参考图也用得上；一体化生成不读日历里的参考图，只在用户点名要一键生成时用。
2. 中台生成的文案和图片都不能原样交付：逐句审读、核对事实，图片逐张按出图规范检查。
3. 在 `additionalInstruction` 里写清本条的内容任务、笔记形式、目标关键词、承接方式和禁止事项（零联系方式、零“私信我”、不编体验）；中台内置提示词不知道本品牌这一期的日历规则。

## 四、中台内置提示词原文（附件，备查）

下面六份是中台发行源码里内置提示词的原文，作为附件保留，不再各占一个节点。Agent 写笔记时以本技能的方法为准；想知道中台一体化生成时模型拿到了什么要求，再来翻原文。

| 附件 | 中台内部名 | 用在中台哪一步 | 有效做法并入了 |
|---|---|---|---|
| [原创笔记-通用](中台内置提示词/原创笔记-通用.md) | `xhs-original-copywriter` | 原创文案：共鸣、经验、种草等通用笔记 | [笔记类型写法](文案/笔记类型写法.md) |
| [原创笔记-科普](中台内置提示词/原创笔记-科普.md) | `xhs-original-copy-science` | 原创文案：科普类 | [笔记类型写法](文案/笔记类型写法.md) |
| [原创笔记-测评](中台内置提示词/原创笔记-测评.md) | `xhs-original-copy-review` | 原创文案：测评类 | [笔记类型写法](文案/笔记类型写法.md) |
| [原创笔记-避坑](中台内置提示词/原创笔记-避坑.md) | `xhs-original-copy-avoid-pitfall` | 原创文案：避坑类 | [笔记类型写法](文案/笔记类型写法.md) |
| [原创配图出图](中台内置提示词/原创配图出图.md) | `xhs-original-image-generation` | 原创配图的最终出图 | [出图规范与生成](封面/出图规范与生成.md) |
| [二创配图出图](中台内置提示词/二创配图出图.md) | `rewrite_image_generation` | 二创配图的最终出图 | [出图规范与生成](封面/出图规范与生成.md) |

原专家团还引用过另外三份提示词（原创配图规划、二创笔记文案、二创配图规划），原文从未找到，中台里对应的提示词只有一句话；2026-11-28 曾按索引摘要补写过三份补写稿（未经实际生成验证）。2.11.0 起补写稿删除，其中仍有用的方法以本库的话并入：原创配图规划 → [组图与内页规划](封面/组图与内页规划.md)；二创笔记文案、二创配图规划 → [爆文二创流程](二创/爆文二创流程.md)。

## 五、旧编号去处

| 旧编号 | 现在 |
|---|---|
| `xiaohongshu-operations/original_copy/original_copy`、`…/science`、`…/review`、`…/avoid_pitfall` | `xiaohongshu-operations/03-创作/文案/笔记类型写法` |
| `xiaohongshu-operations/original_image_generation`、`xiaohongshu-operations/rewrite_image_generation` | `xiaohongshu-operations/03-创作/封面/出图规范与生成` |
| `xiaohongshu-operations/xhs-original-image-prompt` | `xiaohongshu-operations/03-创作/封面/组图与内页规划` |
| `xiaohongshu-operations/rewrite_copy`、`xiaohongshu-operations/rewrite_image` | `xiaohongshu-operations/03-创作/二创/爆文二创流程` |

已排的营销日历条目如果还引用旧编号（例如在 `creativeBrief.skillNodeIds` 里写了 `original_copy/science`），按上表读新编号；改写日历时顺手换成新编号。完整对照见技能库 `registry/node-mapping-2.10.0.json`。
