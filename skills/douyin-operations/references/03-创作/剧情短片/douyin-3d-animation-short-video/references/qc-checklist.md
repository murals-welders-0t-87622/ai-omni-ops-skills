> WorkBuddy 适配说明：本文件仅补充当前 Skill 对应制作阶段的专项规则。所有资产生成必须发生在专属 DESIGN.md、STORYBOARD.md、demo.html 经用户确认之后；工具调用以主 SKILL.md 的中台 MCP 路径为准。

# Assembly, Final Review, and Asset Discipline (v1.1 — Audio-Mode Aware)

## STEP 8: Full Film Assembly, BGM Match, and Final Output

After all single-shot clips are approved, concatenate them in table order into the complete main video. Then generate one continuous BGM track that matches the story mood and embed it into the assembled video.

Assembly and BGM rules:

- Preserve the exact shot order from the approved table.
- Match BGM to the assembled video's actual pacing, emotional arc, comedy beats, chase rhythm, and ending tone.
- Duck BGM under dialogue, non-language reactions, narration, and important SFX.
- Preserve existing clip audio and SFX unless the user asks to replace them.
- Do not generate BGM per shot.
- Do not add subtitles or text unless the user explicitly asks.
- Output the final video with clean animation visuals and no storyboard traces, including no `[char:…] [scene:…] [shot:…] [audio_mode:…] [speaker:…]` labels.


- For `silent` projects (the most common 3D animation mode), no voice bus is needed; the final mix is BGM + SFX only. Lip-sync risk is zero by construction.
- For `dialogue-led` projects, verify the dialogue bus is consistent and the speaker is identifiable per shot. The QC hard gate below will catch mis-binding. This is the most common lip-sync-risk case in 3D animation.

Then show a user 确认记录:

- Approve final film (recommended)
- Regenerate BGM
- Adjust BGM mix
- Re-render selected clip

## STEP 9: Final Review (v1.1 = 12 hard checks, was 10)

Create a short final review text 文件 if the user asks for diagnosis or if there are visible risks.

**v1.1 change**: the QC checklist expands from 10 checks to 12. The two new checks (`Speaker identity correctness` and `Mouth-state consistency`) are the lip-sync safety net. Both are hard gates — failing either blocks final delivery.

**v1.1 hard-gate checks (NEW — any failure blocks delivery)**:

- **Check 11: Speaker identity correctness** — for every `dialogue` and `mixed` row in the assembled film, the character whose mouth is moving during the dialogue second must be the named `SPEAKER` from the storyboard. A wrong-character mouth is an instant fail. To verify: for each dialogue row, sample 2-3 dialogue seconds; check the moving mouth belongs to the speaker. If any row fails, send it back to Step 7 with the v1.1 character-confusion ladder. **This is the single most important QC check in v1.1.**

- **Check 12: Mouth-state consistency** — for every second of every row, the on-screen mouth state matches the row's `Mouth State` from the storyboard:
  - `narration` rows: every on-screen character's mouth is closed for every second.
  - `dialogue` and `mixed` rows: only the named speaker's mouth is open during their dialogue seconds; every other on-screen character's mouth is closed for every second.
  - `silent` rows: every on-screen character's mouth is closed for every second.
  If any row fails, send it back to Step 7 with the v1.1 mouth-state violation ladder.

**Standard v1.0 checks (kept, reordered)**:

1. Character consistency — face, hair, costume, body proportions match the character cards.
2. Scene continuity (verify against the `Reference Anchors` column — did every landmark land where the table said it would?).
3. Emotional anchor payoff — the ending reuses an earlier emotional anchor.
4. Shot purpose clarity — every shot has a clear narrative job.
5. Dialogue intelligibility — when audio is present, the dialogue is audible and the speaker is identifiable (now supplemented by Check 11).
6. Foley/SFX sync (against the `Audio & Dialogue Track` column).
7. BGM balance — BGM ducks under dialogue, narration, and SFX.
8. No storyboard artifacts in final video: no panel borders, sketch lines, arrows, labels, handwritten notes, timing marks, pose ghosts, storyboard text, AND no double-binding labels (`[char:…]`, `[scene:…]`, `[shot:…]`, `[dur:…]`, `[hook:…]`, `[audio_mode:…]`, `[speaker:…]`).
9. Missing or weak clips — any clip marked `placeholder: ...` is documented.
10. Any asset that may need regeneration.

**v1.1.1 audio-mode-specific checks (corrected priority)**: in addition to the 12 above.

- For `silent` projects (the most common 3D animation mode): verify no on-screen mouth movement and no dialogue/narration audio; if present, it contradicts the Step 0 choice.
- For `dialogue-led` projects (the other primary 3D animation mode): verify that every dialogue beat has a paired reaction shot within 1-2 shots; if not, the shot table needs revision.

## Task-directory organization

Store durable artifacts in the task directory in production order: project configuration, character cards, scene cards, shot table, text storyboards, optional pencil storyboards, single-shot clips, audio assets, assembled main video, and final delivery. Storyboard assets must remain separate from renderable clips because they contain labels, shot numbers, arrows, or sketch marks. Use filenames with project title, artifact role, and version; every downstream step must point to the latest approved filename.

For `dialogue-led`, keep per-shot dialogue assets in `<title>/audio/dialogue/`. For `silent`, do not create a dialogue or narration bus.

## Confirmation discipline

All creative and production decisions described by this checklist must be represented in `DESIGN.md`, `STORYBOARD.md`, and `demo.html` before Gate B. Gate B is the single user authorization for costly generation. After Gate B, character/scene anchor review and clip review are quality-control checks: if they change the approved story, identity, shot structure, audio mode, or model route, update the three documents and obtain confirmation again; otherwise record the accepted asset version in `QA-REPORT.md`.

## Regeneration and Latest-Asset Discipline

When the user regenerates or revises any artifact, all downstream steps must use the newest approved artifact, not the older one.

Rules:

- If a character card is regenerated, future shot tables, the text storyboards document (plus any extracted standalone text storyboard 文件), pencil storyboards (if visualization mode is on), single-shot video clips, assembled videos, and final composites must reference the regenerated labeled character card by exact character name. **v1.1: if the regenerated character has a different `speaks_on_screen` flag, every dialogue / mixed row referencing that character must be re-checked for speaker-binding.**
- If a scene card is regenerated, future shot tables, the text storyboards document (plus any extracted standalone text storyboard 文件), pencil storyboards (if visualization mode is on), single-shot video clips, assembled videos, and final composites must reference the regenerated scene card by exact scene name.
- If the shot table is revised, future text storyboards document (or extracted 文件), single-shot video clips, and assembly must use the revised table. The self-check in Step 5.5 must be re-run before storyboarding resumes. **v1.1: if the audio mode is changed in Step 0 after the shot table is built, the table must be revised to match the new audio mode distribution target and the self-check must re-run.**
- If a section in the text storyboards document is revised, the matching single-shot video clip must use the revised section. If that section has been extracted to a 独立 Markdown 文件, that 文件 is the source of truth; otherwise the document section is. **v1.1: if a section's `Mouth State` quadrant is revised, the matching clip must be re-rendered and re-checked by the v1.1 mouth-state ladder.**
- If a standalone extracted text storyboard is revised, after the user is satisfied, re-integrate it back into the text storyboards document (replace the placeholder with the latest content) and archive the 独立 Markdown 文件.
- In visualization mode, if a pencil storyboard is redrawn, the matching video clip is still bound to the text storyboards document (or extracted 文件); the pencil image is human-review-only and may be redrawn without forcing a video re-render.
- If a single-shot video clip is re-rendered, assembly, BGM matching, and final composite must use the new clip. If the user explicitly changes the model, record the new model in the Project Brief and re-check per-shot capability and prompt rules. **v1.1: if a clip is re-rendered for any lip-sync reason, the v1.1 character-confusion or mouth-state ladder applies, and the matching QC hard gate (Check 11 or 12) must re-run before assembly.**
- If BGM is regenerated, the final composite must use the regenerated BGM.

After any regeneration:

1. Mark the regenerated artifact as the current approved version in the next text output or reply.
2. Prefer the regenerated file path / 文件 over previous versions in all subsequent prompts.
3. If there are multiple versions on 任务目录, identify the chosen current version by filename or 文件 name before continuing.
4. Do not silently mix old and new assets in final assembly.
