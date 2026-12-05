# MiniMaxDesign 视频 Skill 迁移注册表

> 覆盖 `minimaxdesign` 内发现的全部 23 个来源 `SKILL.md`。原始资料统一保留在工作区顶层 `minimaxdesign`；目标技能只保留一个可执行 `SKILL.md` 及其真正需要、且已经适配的阶段性 `references`。成片型统一受 `video-skill-production-contract.md` 约束。

| # | 来源 Skill | 目标 Skill | 所属专家 | 适用判断 |
|---:|---|---|---|---|
| 1 | 3d-animation-short-generator | douyin-3d-animation-short-video | 剧情 | 3D 故事、角色与世界观 |
| 2 | brand-promo-video-generator | douyin-brand-promo-video | 品牌广告 | 品牌气质与活动主张 |
| 3 | chinese-style-short-drama-generator | douyin-chinese-style-short-drama-video | 剧情 | 国风人物叙事 |
| 4 | digital-product-promo-generator | douyin-digital-product-promo-video | 品牌广告 | SaaS、应用、课程和数字产品 |
| 5 | film-reference-prompt-writer | douyin-film-reference-prompt-writer | 创意（共享预生产） | 把影片参考拆成可执行视觉 DNA，不单独成片 |
| 6 | fpv-tour-video-generator | douyin-fpv-tour-video | 创意 | 空间穿越、路线展示 |
| 7 | handdrawn-live-video-generator | douyin-handdrawn-live-video | 创意 | 实拍与手绘融合 |
| 8 | ip-toy-grid-motion | douyin-ip-toy-grid-motion-video | 创意 | IP 玩具九宫格/六宫格动态陈列 |
| 9 | line-doodle-explainer-generator | douyin-line-doodle-explainer-video | 科普讲解 | 线条关系、流程或机制解释 |
| 10 | live-sketch-motion | douyin-live-sketch-motion-video | 创意 | 实景手绘显影、涂鸦运动 |
| 11 | mg-voiceover-animation-generator | douyin-mg-voiceover-animation-video | 科普讲解 | 旁白驱动的 MG 信息动画 |
| 12 | micro-expression-video-generator | douyin-micro-expression-video | 剧情 | 特写微表情、人物情绪转折 |
| 13 | minimalist-product-ad-generator | douyin-minimalist-product-ad-video | 品牌广告 | 单产品、单卖点、高级极简广告 |
| 14 | music-video-subtitle-generator | douyin-music-video-subtitle-video | 创意 | 音乐节拍与歌词/字幕动效 |
| 15 | paper-collage-explainer-generator | douyin-paper-collage-explainer-video | 科普讲解 | 纸拼贴知识讲解 |
| 16 | papercraft-stop-motion-explainer | douyin-papercraft-stop-motion-explainer-video | 科普讲解 | 纸艺定格拆解 |
| 17 | pov-short-film-generator | douyin-pov-short-film-video | 剧情 | 第一视角体验与行动线 |
| 18 | promo-video | douyin-promo-video | 品牌广告 | 通用宣传/活动片 |
| 19 | silkscreen-decorative-illustration-short | douyin-silkscreen-illustration-short-video | 品牌广告 | 丝印插画与海报感短片 |
| 20 | surreal-spot | douyin-surreal-spot-video | 品牌广告 | 超现实产品创意广告 |
| 21 | suspense-title-sequence-generator | douyin-suspense-title-sequence-video | 剧情 | 悬疑开场、标题序列、氛围钩子 |
| 22 | transcript-broll-planner | douyin-transcript-broll-planner（2.7.0 并入 douyin-dh-dynamic-video） | 数字人（共享预生产） | 口播分段、证据位和 B-roll 计划，不单独成片 |
| 23 | vox-style-video-generator | douyin-vox-style-video | 科普讲解 | 观点、数据、地图/图表解释 |

## 使用规则

1. 选题阶段确定内容家族、预期产物和能力需求，不从本表提前锁定主成片 Skill。
2. 视频专家在 `production_plan` 阶段依据完整输入和当前可用能力选择一个主 Skill；用户已指定且兼容的方法必须保留。
3. 创作包写出能力需求、用户指定方法（如有）、为何需要这些能力及需生成的图片/视频资产。
4. `film-reference-prompt-writer` 的输出是视觉参考包；`transcript-broll-planner` 的输出是镜头和素材计划。二者均须交回完整视频路线，由负责的视频专家在制作方案中整合；它们本身不选择主 Skill、不生成完整视频三件套，也不越过用户确认闸口。
