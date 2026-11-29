# Business Workflow Routes

Status: local A1 draft. Shared contract `handoff-contract/1.0.0` has not been jointly frozen.

This file defines business handoffs only. It does not prescribe shot-by-shot work, internal Skill steps, or a universal video production method. The route catalog is mirrored in `../governance/routes.json`; keep both synchronized until generation tooling exists.

## Route catalog

| Route ID | Use when | Stages | Terminal deliverable |
|---|---|---|---|
| `brand_to_plan` | Starting from brand material and a business goal | `intake` → `strategy` → `topics` → `topic_confirmation` | Accepted strategy/topic plan |
| `topic_to_video` | Starting from an accepted topic | `creative` → `production_plan` → `production` → `delivery` | Accepted video package |
| `script_to_video` | Starting from an existing script or brief | `input_review` → `production_plan` → `production` → `delivery` | Accepted video package using the supplied script |
| `revise_deliverable` | Changing an existing artifact | `impact_review` → affected stages only → `delivery` | Revised, re-accepted artifact |
| `weekly_review` | Reviewing a defined period of published work | `data_fetch` → `analysis` → `recommendations` | Review and measurable next actions |
| `bounded_ad_hoc` | A supported request outside the standard routes | `clarify` → `execute` → `accept` | Independently accepted result |

## Stage contracts

### `brand_to_plan`

- `intake` — owner: strategy expert; requires the brand scope, stated goal, and available source references; produces a sourced context summary and explicit gaps.
- `strategy` — owner: strategy expert; requires verified context and goal; produces content-family priorities, rationale, constraints, and items needing user approval.
- `topics` — owner: topic expert; requires the strategy or sufficient verified substitute context; produces candidate topics, evidence, content family, and capability needs. A specific video Skill is not required at this stage.
- `topic_confirmation` — owner: lead coordinating the user decision; requires the selected candidate revision and its content family; produces `approved_topic`. Approval must bind to the selected topic revision before creative work starts.
- Confirm any material strategy decision before starting a separate production task.

### `topic_to_video`

- `creative` — owner: copywriting expert; requires an accepted topic, verified facts, and applicable constraints; produces a family-specific creative package.
- `production_plan` — owner: selected video expert; requires the creative package, assets or an explicit asset plan, and capability availability; selects one primary Skill, records its rationale and dependencies, and produces `DESIGN.md`, `STORYBOARD.md`, and `demo.html` for a full-video task.
- `production` — owner: the same video expert and primary Skill; requires an accepted production plan and authorized capabilities; produces the video and project/configuration artifacts.
- `delivery` — owner: video expert with lead coordination; requires readable output files and verification evidence; produces a delivery report and artifact references.

### `script_to_video`

- `input_review` — owner: copywriting expert; verifies the supplied script/brief, facts, rights, and intended scope without rewriting accepted content.
- Remaining stages follow `topic_to_video` from `production_plan`.
- Changes to the supplied script require an explicit change request; they are not silently folded into production.

### `revise_deliverable`

- `impact_review` — owner: the expert responsible for the affected artifact; identifies the requested delta, source revision, dependencies, and invalidated approvals or downstream artifacts.
- Re-run only the affected stages and dependent checks. Keep prior revisions and evidence immutable.
- `delivery` — re-check only impacted acceptance conditions plus any required whole-artifact integrity checks.

### `weekly_review`

- `data_fetch` — owner: data-review expert; requires a brand, authorized accounts, and a date range; records source coverage and missing data.
- `analysis` — owner: data-review expert; requires the fetched sample and any available production context; separates observations from causal claims.
- `recommendations` — owner: data-review expert; produces prioritized actions with a baseline and verification metric. Changes to public Skills or routes remain proposals until separately approved and released.

### `bounded_ad_hoc`

- `clarify` — lead identifies the requested result, brand/data scope, authority, acceptance criteria, and whether a supported expert or Skill exists.
- `execute` — assign the smallest capable expert set; keep specialist work with the specialist.
- `accept` — record the delivered artifact and limitations. This route cannot silently alter a shared route, public Skill, permissions, or publication state.

## Shared gate rules

- Hard conditions, conditional applicability, and quality scoring are separate. Missing a required fact, right, authorization, or artifact blocks the handoff regardless of quality score.
- Quality scoring only includes applicable quality criteria. The default target is `0.80`; a gate with no applicable quality criteria must explicitly use `hard_only` or require human review.
- Full-video production requires the three-artifact plan and an approval bound to those exact revisions before generation. A local excerpt, planner output, or other auxiliary Skill must not be presented as the full-video deliverable.
- Planning artifacts and intermediate confirmations do not authorize publication. Publication is a separate scope and requires its own authorization.
- A user-selected compatible expert or Skill is preserved. If it is unavailable or incompatible, stop and explain the gap before proposing a substitute.
- One primary video Skill owns a production attempt. Compatible auxiliary Skills may contribute bounded artifacts; two competing primary production Skills must not run for the same attempt.
- Record the task's route, policy, contract, brand-profile, and release revisions at start. Resume the same task after interruption; do not create a replacement task just to recover it.
