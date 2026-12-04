> WorkBuddy 适配说明：本文件仅补充当前 Skill 对应制作阶段的专项规则。所有资产生成必须发生在专属 DESIGN.md、STORYBOARD.md、demo.html 经用户确认之后；工具调用以主 SKILL.md 的中台 MCP 路径为准。

# Generation Failure and Drift Fallback Policy (Audio-Mode Aware)

## Failure taxonomy

A clip may fail to render, drift from spatial anchors, lose character identity, assign speech to the wrong character, or violate a mouth-state constraint. First classify the cause; do not repeatedly submit the same unchanged request.

## Common fallback ladder

1. Retry once with the exact reference-anchor block, shorter wording, and the relevant audio-mode or mouth-state constraint strengthened.
2. If the cause is duration, motion density, or reference overload, shorten the clip to a supported duration, split the row, remove a nonessential prop, or simplify the action; re-run the shot-table self-check.
3. If the failure is app-specific, perform one capability re-check. Then offer the brand's secondary production app (or another configured app) with the reason, and switch only with the user's agreement within this run's authorization; do not keep retrying the failing app.
4. After the second failed attempt for the same cause, pause with a 确认记录: simplify the request, split the shot, supply a reference asset, or skip the shot with a documented placeholder.

The app always comes from the brand's production-app preference (primary, then secondary) or, when none is readable, the tool the user explicitly named for this run. No model is a default or required route. Do not preconfigure a named alternative or add a named alternative to option cards.

## Audio and mouth-state fallback

- Narration row: strengthen the narration lock and list every on-screen character whose mouth must remain closed.
- Dialogue row: keep one speaker per shot, bind the speaker's character reference, and keep every non-speaker mouth closed.
- Mixed row: split narration and dialogue into separate rows when the per-second map is unstable.
- Silent row: keep all mouths closed and simplify only the visual action if drift persists.

If the selected model cannot satisfy the requested audio or face-binding behavior, report the capability gap and offer a compatible model or a post-production audio route. Do not silently change the user's model choice.

## After all clips

Do not pass a clip with identity drift, spatial drift, wrong speaker, or mouth-state failure into assembly. Use the latest approved clip only, record any model switch in the project brief, and re-run the matching QC gate.
