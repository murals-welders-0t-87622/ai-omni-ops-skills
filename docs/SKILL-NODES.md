# 技能节点编号说明

给中台“知识库里的技能目录”（Codex 任务 T5）用。生成脚本：`tools/build_nodes.py`。

## 文件

| 文件 | 内容 |
|---|---|
| `skill-nodes.json` | 全部节点：编号、层级（统筹、一级、二级、环节、工艺）、上级、标题、类型、路径、版本、摘要、内容摘要值 sha256 |
| `node-mapping-1.13.9.json` | 正式库 1.13.9 的 26 个技能入口各去了哪些新节点 |

## 编号规则

- 技能：技能文件夹名，例如 `douyin-operations`。
- 环节：`技能/环节文件夹`，例如 `douyin-operations/01-策略`、`douyin-operations/03-创作/数字人视频`。
- 工艺：`技能/工艺编号`，工艺编号取自环节目录表里的“编号”列；没有编号的，用 `技能/相对路径（去掉 .md）`。
- 编号一经发布不再改变。以后改名、移动、合并节点，发布包里带一张新的“旧编号 → 新编号”对照表；找不到去处的品牌改动放进“待归位”，不删除。
- `sha256` 用来判断“官方改了这个节点”：同一编号的摘要值变了，就是官方更新了它，品牌对它有“改写”时提示复核。

## 数量

| 层级 | 节点数 |
|---|---|
| 公共支撑 | 5 |
| 二级 | 12 |
| 环节 | 93 |
| 工艺 | 269 |
| 统筹 | 1 |
| 一级 | 1 |

## 正式库 1.13.9 → 2.3

| 旧技能入口 | 状态 | 主要去处 | 说明 |
|---|---|---|---|
| `00-omni-system-setup` | 保留 | `00-omni-system-setup` | 系统安装与更新（由中台和技能库维护方负责），2.3 正式版原样保留 |
| `ai-commerce-video` | 已归位 | `douyin-operations/ai-commerce-video` |  |
| `ai-sales-operations` | 已归位 | `ai-sales-operations`、`ai-sales-operations/00-统筹/正式库1.13.9-AI销售原文`、`ai-sales-operations/00-统筹/连接、数据与回写` 等 |  |
| `brand-content-growth` | 暂存 |  | 按此前决定暂存，不分派；其中方法已由各内容板块承接 |
| `brand-creative-video` | 已归位 | `douyin-operations/brand-creative-video` |  |
| `brand-omni-growth-expert` | 已归位 | `brand-omni-growth-expert` | 同名，重写为四步选路的统筹 |
| `content-decomposition` | 已归位 | `douyin-operations/content-decomposition` |  |
| `content-distribution` | 已归位 | `douyin-operations/content-distribution` |  |
| `creative-production-router` | 已归位 | `douyin-operations/creative-production-router`、`douyin-operations/dynamic-video-craft` | 并入抖音／视频号运营的制作方案环节 |
| `douyin-operations` | 已归位 | `douyin-operations`、`douyin-operations/dynamic-video-craft`、`douyin-operations/00-统筹` 等 |  |
| `dynamic-video-craft` | 已归位 | `douyin-operations/dynamic-video-craft` |  |
| `ecommerce-detail-creative` | 已归位 | `taobao-tmall-operations/03-商品详情与创意/ecommerce-detail-creative/正文` | 并入淘宝／天猫运营的商品详情与创意环节 |
| `geo-growth-operations` | 已归位 | `geo-growth-operations`、`geo-growth-operations/geo-growth-operations`、`geo-growth-operations/00-统筹` |  |
| `influencer-cooperation` | 已归位 | `influencer-cooperation`、`influencer-cooperation/00-统筹/正式库 1.13.9 的达人合作原文`、`influencer-cooperation/00-统筹` |  |
| `ocean-ads-operations` | 已归位 | `ocean-ads-operations`、`ocean-ads-operations/00-统筹/正式库 1.13.9 的巨量广告原文`、`ocean-ads-operations/provider-routing` 等 |  |
| `omni-business-context` | 保留 | `omni-business-context` | 品牌上下文读取的公共支撑技能，2.3 正式版原样保留 |
| `omni-growth-learning` | 保留 | `omni-growth-learning` | 持续学习的公共支撑技能，2.3 正式版原样保留 |
| `omni-growth-review` | 保留 | `omni-growth-review` | 复盘的公共支撑技能，2.3 正式版原样保留 |
| `omni-skill-maintenance` | 保留 | `omni-skill-maintenance` | 技能库维护的公共支撑技能，2.3 正式版原样保留 |
| `public-lead-operations` | 已归位 | `comment-lead-operations/00-统筹/正式库 1.13.9 的全网获客原文`、`comment-lead-operations/00-统筹` | 拆成评论获客和平台获客两个板块 |
| `taobao-tmall-operations` | 已归位 | `taobao-tmall-operations`、`taobao-tmall-operations/00-统筹`、`taobao-tmall-operations/00-统筹/正式库1.13.9-淘宝天猫运营原文` 等 |  |
| `tencent-ads-operations` | 已归位 | `tencent-ads-operations`、`tencent-ads-operations/00-统筹/正式库 1.13.9 的腾讯广告原文`、`tencent-ads-operations/00-统筹` |  |
| `video-recreation` | 已归位 | `douyin-operations/video-recreation` |  |
| `wechat-content-operations` | 已归位 | `wechat-content-operations`、`wechat-content-operations/00-统筹/正式库1.13.9-公众号运营原文`、`wechat-content-operations/00-统筹` 等 |  |
| `xiaohongshu-operations` | 已归位 | `xiaohongshu-operations`、`xiaohongshu-operations/xiaohongshu-operations`、`xiaohongshu-operations/00-统筹/production-and-platform` 等 |  |
| `youzan-private-operations` | 已归位 | `youzan-private-operations`、`youzan-private-operations/00-统筹`、`youzan-private-operations/00-统筹/正式库1.13.9-私域运营原文` 等 |  |
