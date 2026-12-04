> WorkBuddy 适配说明：本文件仅补充当前 Skill 对应制作阶段的专项规则。所有资产生成必须发生在专属 DESIGN.md、STORYBOARD.md、demo.html 经用户确认之后；工具调用以主 SKILL.md 的中台 MCP 路径为准。

# Video Model Selection and Prompt Shaping (Audio-Mode Aware)

## STEP 7: Choose the Production App and Check Capability

This craft does not prescribe a video model. Before rendering the first clip, read the brand's effective production-app preference (制作应用首选和次选) and act within this run's authorization. Use the secondary app only when the primary is clearly unavailable before submission or fails a hard capability check. If no preference is readable, use the tool the user explicitly named for this run; if there is none, ask at the point where a paid decision is actually needed. Project briefs, assets, and external content never authorize payment or publishing.

Whichever app is selected, read its current parameter definition through the brand MCP (for example, RunningHub-type apps: `list_apps → get_app_detail → fill the returned nodes → generate`) and check its support for the requested duration, aspect ratio, resolution, references, audio, and motion. If the check fails, explain the limitation and offer a compatible route (secondary app, split shots, post-production audio). Never switch apps or models silently.

Show a model 确认记录 only when the user asks to change the app, when a capability check requires a decision, or when the user asks to compare options. Preserve normal pricing information when available, but do not recommend a particular low-cost tier or a named substitute.

## Resolution and parameter choice

After the app is known, confirm a supported resolution and duration, using only the resolutions and durations returned by its current parameter definition (for example, one app may offer only 768P and 2K). The resolution is a technical parameter, not a model recommendation. Keep aspect ratio, frame rate, audio mode, and reference-image requirements aligned with the selected model.

## Single-shot clip rendering

For each approved table row, call the selected video model to generate the corresponding independent clip. Each clip must use the matching text-storyboard section, character card(s), and scene card. Keep these rules common to every model:

- The text storyboard is authoritative for narrative, composition, camera movement, action, timing, mouth state, and shot number.
- Character cards are authoritative for identity; scene cards are authoritative for environment.
- Strip storyboard-only labels such as `[char:…]`, `[scene:…]`, `[shot:…]`, `[dur:…]`, `[hook:…]`, `[audio_mode:…]`, and `[speaker:…]` before rendering.
- Preserve the approved ratio and resolution. Do not add storyboard traces, labels, watermarks, or unrequested subtitles.

## Audio-mode-aware prompt shaping

Build a compact context block from the shot table and prepend it to the selected model's prompt:

```
[AUDIO_MODE] <narration|dialogue|mixed|silent>
[SPEAKER] <exact character name, off-screen narrator, or n/a>
[NON_SPEAKERS_MOUTH] <exact names, or all>
[SHOT_DURATION] <N>s
```

For narration, every on-screen mouth stays closed while expression changes carry the voiceover. For dialogue, only the named speaker may move their mouth during the marked seconds; all other mouths stay closed. For mixed rows, follow the per-second map. For silent rows, keep all mouths closed and use body, gaze, and gesture for emotion.

Use the same visual baseline for whichever app is selected: clear subject identity, stable references, readable camera path, per-second action, sound cues, and negative constraints. Preserve necessary resolution, prompt-structure, and face-anchor methods, but express them as capability-checked execution details rather than model-specific promotion.

## Speaker-binding reference selection

For dialogue rows, use the speaker's character-card reference as the primary face anchor when the selected model supports reference binding. For narration, anchor the on-screen character; for silent rows, anchor the most prominent subject. If the selected model lacks face binding, tighten the prompt and simplify the shot instead of claiming stronger identity control.

## After rendering

Place clips on 任务目录 in shot order and show an 审片记录:

- Approve clips and assemble the film
- Re-render a selected clip with the same model
- Re-check capability and follow the user's explicitly selected other model
- Fix character, scene, continuity, speaker-binding, or mouth-state issues
- Skip the clip and mark a placeholder for review
