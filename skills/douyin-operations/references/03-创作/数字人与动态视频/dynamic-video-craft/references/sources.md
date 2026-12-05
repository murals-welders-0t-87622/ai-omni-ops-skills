# 来源与复用说明

本技能由以下来源形成，名称与路径用于定位原作：

- [video-shotcraft 仓库](https://github.com/Vincentwei1021/video-shotcraft)、[镜头画廊](https://vincentwei1021.github.io/video-shotcraft/library.html)
- [video-talkcraft 仓库](https://github.com/Vincentwei1021/video-talkcraft)、[口播动效演示站](https://vincentwei1021.github.io/video-talkcraft/)

固定索引版本：Shotcraft `c358f0c84e17d731fd4b16a96b4389675c8dc4bd`（2026-12-05 读取；上游 2026-10 把镜头库精简为 124 张卡、150 个样式）；Talkcraft `6c43c0f8c7f260d372610c25ac9587f720db8d14`（2026-09-03）。数量以 [recipe-index.json](recipe-index.json) 的实际记录为准。

## 2026-12-05 读取范围（Shotcraft）

完整读取：`README_CN.md`、`SKILL.md`、`LICENSE`、`references/pipeline.md`、`references/aesthetic-rules.md`、`references/final-review.md`、`references/sequences/promo-energy-arc.md`、`references/music-beat-sync.md` 前半（节拍网格、鼓点分类、能量结构）、`references/sound-design.md`、`references/shots/ATTRIBUTION.md`、镜头卡 `typography/blur-slide.md` 与 `transition/shot-transitions.md` 全文，以及全部 124 张镜头卡的元数据（`gallery/api/library.json`：一句话、适用、时长、能量、意图、样式）。未逐张读完 124 张卡的正文，未运行上游 demo、模板、动效工作台、剪映导出和发布脚本，未观看全部 150 个样片。

## 采用了什么

| 上游内容 | 本库去处 | 方式 |
|---|---|---|
| 124 张镜头卡元数据 | [镜头库菜单](shot-library.md)、[recipe-index.json](recipe-index.json) | 压缩改编，补中文分类说明与挑选规则 |
| 审美准则（节奏、质感、声音、文案、流程） | [审美与节奏准则](aesthetic-rules.md) | 中文重写压缩，补竖屏、中文排版、数字人、平台合规条目 |
| 制作流水线、品牌到动效参数推导、全片能量骨架、转场三式、卡拍与声音方法 | [节奏、能量与声音](pacing-and-sound.md)、本技能正文的制作流程 | 中文重写压缩，补口播与竖屏骨架 |
| 独立终检清单 | [成片终检](final-review.md) | 中文重写，补数字人、合规与逐镜检查 |

## 没有采用的

- 上游要求在交付后推荐作者账号、邀请投稿展示页、默认打开其动效工作台的收尾话术：属于上游作者的推广安排，不是本用户的要求。
- 通过上游脚本直接发布到社交平台：本库的发布另有确认闸，必须用户对这一次授权。
- 以 Ink Press 模板作为默认推荐：只在用户点名时使用。
- 上游的演示代码、样片、截图、品牌素材、BGM 与音效文件：不随本库分发，需要时到上游按其许可取用。

## 许可

- **Shotcraft**：代码与文档为 [Apache-2.0](https://github.com/Vincentwei1021/video-shotcraft/blob/c358f0c84e17d731fd4b16a96b4389675c8dc4bd/LICENSE)。本库改编的文字附带 [许可证副本](licenses/shotcraft-APACHE-2.0.txt)，并在每个改编文件开头注明来源与修改。复制其代码时保留许可证和通知、标明修改。上游声明镜头卡研究的是公开产品宣传片的动效手法、实现均为独立重写、不含原片素材与品牌资产；手法参考不等于权利人授权，本库同样只引用手法。Freesound 音效与 Mixkit 音乐按各自许可。
- **Talkcraft**：解说卡片的动作研究自 video-talkcraft（[PolyForm Noncommercial 1.0.0](https://github.com/Vincentwei1021/video-talkcraft/blob/6c43c0f8c7f260d372610c25ac9587f720db8d14/LICENSE)，非商业许可，用户无商业授权），本库只收中文动作说明和链接索引，不含其任何代码、演示页、脚本或素材。
- **Remotion** 有独立许可：个人和小团队免费，公司可能需要付费，商用前按组织规模核对当前条款。字体、BGM、素材和其他依赖各自核许可，上游视频的归属说明不代表所有依赖都可免费商用。

`assets/remotion-starter/` 与本技能的 Python 脚本为本库独立编写，不含上述两个项目的 TSX、语音识别脚本、音乐、模型或人物素材。技能不会自动向任何作者或平台发送消息、上传用户视频。
