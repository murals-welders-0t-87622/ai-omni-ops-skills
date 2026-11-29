# Expert Team Baseline Report

Date: 2026-09-26 (updated after isolated MCP adapter and A4 tests)
Status: A0/A1 remain draft or partially accepted; local recorder, browser workbench, and stdio MCP adapter exist; real WorkBuddy and Ontology acceptance remain not_run.

## Workspace and source

- Development copy: `development/douyin-fullflow-ops-next/`
- Source: `A-专家团优化开发交接包/references/expert-source/`
- The parent workspace contains delivery packages, not a Git repository. The source expert package has no Git metadata. No commit was created.
- The handoff manifest records source commit `2032c1352190079a7cbea9540ab980d8f719e63b`; this is a handoff-provided code baseline, not a newly fetched or verified upstream checkout.
- Handoff `source-manifest.json` SHA-256: `8cc46957b539242b6e223a44a399b336532037723ef409700a425f2377532118`.
- The expert source contains 521 files (23,532,533 bytes). All 521 copied files were compared by SHA-256; there were no missing or differing files.
- The original handoff and source package were not modified.

## Inventory

- `plugin.json` registers 10 team members: one lead and nine members.
- `agents/` contains 11 files. `douyin-video-expert.md` is present as a historical, unregistered file and must not be silently deleted or registered.
- `plugin.json` lists 43 internal Skills.
- The external `dynamic-video-craft` Skill is not bundled in this source package. A user-level directory and `SKILL.md` exist at `~/.workbuddy/skills/dynamic-video-craft/`; this confirms files are present, not that the client loaded or can execute it.

### Current inventory reconciliation (2026-09-25)

The initial A0 inventory above recorded 43 internal Skills. A fresh read of the current isolated copy finds 45 Skill directories, 45 internal entries in `plugin.json` and `capabilities.json`, and one additional external `dynamic-video-craft` capability entry (46 catalog entries total). All 45 internal directory IDs match between the plugin manifest, capability catalog, and local folders with `SKILL.md`; all 46 capability IDs have a Skill Registry row. The two-entry delta from the initial baseline has not yet been traced to a specific change history. Treat the initial count as a historical snapshot and the detailed HTML report's count as the current inventory.

## Confirmed package issues and questions

1. **Version conflict:** `plugin.json` and `VERSION.md` report `3.3.0`; `CHANGELOG.md` begins with `3.4.0`; `UPGRADE-GUIDE.md` still leads with the `3.3.0` upgrade. Whether `3.4.0` was released is unknown. Do not infer release state or change the version until verified.
2. **Missing team entry file:** the package has no root `settings.json`, although the supplied Team specification requires it to select the lead agent.
3. **Member field mismatch:** `plugin.json` member objects use `displayName`; the supplied Expert development specification documents `name`. Verify behavior against the actual client before changing native fields.
4. **No formal collaboration call instructions:** a text search across all 11 agent files found no `TeamCreate`, `AgentTool`, or equivalent formal team-creation/call mechanism. The lead describes orchestration duties but not executable client calls.
5. **Dependency declaration:** the package has no root `.mcp.json` and no `plugin.json.dependencies`. The lead names `ai-omni-ops` MCP and `品牌运营助手` as core dependencies. Whether those should be declared in this package must be resolved against the installed client and current integration model.

## Runtime capability probe

- No `workbuddy`, `codebuddy`, `wb`, or `ops-governance` command is available on this execution environment's PATH.
- Windows install metadata and `D:\workbuddy\WorkBuddy.exe` version resources identify the desktop client as WorkBuddy `5.6.2`. This does not establish compatibility with the WorkBuddy-hosted Hooks documentation, which describes the CodeBuddy Code runtime.
- This agent session does not expose WorkBuddy `TeamCreate` or `AgentTool` operations. A real team/member invocation, settings resolution, member display parsing, Skill runtime loading, and loaded-version evidence could not be tested.
- A WorkBuddy user-data directory exists. No files in the existing plugin installation were changed.
- No local persistence service, recorder CLI, or version workbench was found or tested.

## A0 disposition

Static source integrity and inventory checks pass, and desktop version metadata is recorded. A0 is not fully accepted because the handoff requires evidence of a real minimal team/member call; compatibility between WorkBuddy `5.6.2` and the documented Hook runtime is also unverified. Report client-dependent checks as `not_run`, not `pass`; continue only with isolated work that does not depend on those capabilities. Before modifying native package fields or installing anything, run the minimal test in a real WorkBuddy client and capture the runtime evidence.

## A1 isolated route and handoff alignment

- All work remains in `development/douyin-fullflow-ops-next/`; the original handoff package and copied expert source were not edited.
- The lead SOP, topic/copywriting experts, topic and creative Skills, handoff contracts, Skill registry, and routing references now align on one boundary: topic planning identifies the content family, deliverables, and capability needs; the video expert selects the primary Skill during `production_plan`, preserving a user-selected compatible method.
- The revision-bound `DESIGN.md`, `STORYBOARD.md`, and `demo.html` confirmation gate is stated for all complete-video content families. Family-specific packages, such as the micro-drama input package, remain additional requirements rather than substitutes for the shared plan.
- `governance/routes.json` parses and contains six unique route IDs. Stage dependencies resolve within each route; concrete owners resolve to registered experts, and dynamic resolver owners are explicitly recognized.
- The machine-readable shared rules explicitly set `primary_skill_selection_stage: production_plan` and apply the three-artifact plan to every complete-video content family.
- `brand_to_plan` now has a `topic_confirmation` stage that binds user approval to the selected topic revision and emits the `approved_topic` required by `topic_to_video`; the stage dependency and JSON behavior check passed.
- The current `governance/capabilities.json` parses and contains 46 entries: each of the 45 plugin-registered internal Skills appears exactly once, plus the external `dynamic-video-craft` entry. No duplicate IDs, missing registered Skills, unexpected extra entries, unresolved owners, missing internal Skill files, or missing/duplicate Skill-registry rows were found.
- For all 45 current internal Skills, the catalog owner matches the single Skill-registry row; every owner resolves to a registered expert and every role uses a supported catalog value.
- The six route IDs in `references/workflow-routes.md` match the machine-readable catalog. A targeted stale-rule search found no remaining instruction that locks the primary Skill at topic stage or limits the shared complete-video gate to digital-human content.
- Catalog keys, ownership suitability, routes, and shared policies are still local drafts; they have not been jointly frozen with the Ontology contract.

## A2 local governance service

- A standard-library SQLite service and CLI now persist tasks, stage generations, artifacts, approvals, gate results, idempotency records, event history, execution attempts/leases, release candidates, version usage, and archive reconciliation.
- Local behavior includes revision conflicts, idempotent replay/conflict detection, lease fencing, revision-bound topic/plan approvals, task pause/resume, artifact path containment, candidate manifest hashing, and local backup/restore.
- Artifacts are task-local files. The adapter emits a shared `artifact` DTO with a local locator; managed server upload remains outside this service.
- Client installation/loading claims are downgraded to `self_reported` unless independently verifiable. Local state is not server-authoritative.
- A2 is **locally implemented, runtime acceptance pending**: `douyin-task-records` and `douyin-version-governance` are registered in the plugin, capability catalog, and Skill registry, and their documented CLI commands exist. Real WorkBuddy Skill loading and invocation have not been accepted.

## A3 local MCP adapter and browser evidence

- `tooling/mcp_server.py` exposes nine stdio MCP tools over the same `GovernanceService` and SQLite ledger as the loopback browser workbench. It provides a tool-call path for the WorkBuddy team lead to record tasks, stages, artifacts, approvals, and version usage at explicit handoffs.
- This is an active-call adapter, not passive observation or automatic synchronization. It does not read WorkBuddy's private database, subscribe to task/run events, AgentTool callbacks, Skill loading receipts, or automatic Git/Skill version changes. The browser page remains a separate local UI, not an embedded WorkBuddy panel.
- MCP write receipts identify `workbuddy-mcp-stdio` / `workbuddy-mcp:*` and `workbuddy_tool_reported`. This proves a governance tool call only; it does not independently verify expert execution or installed/loaded Skill versions.
- Public WorkBuddy-hosted documentation describes Beta plugin Hooks and HTTP event POSTs, but it does not establish this installed client's compatibility, expert-team filtering, stable task/agent/Skill-version identity, or an embedded custom workbench API. The event lists differ between plugin and SDK references. See [A3 integration assessment](A3-WORKBUDDY-INTEGRATION-ASSESSMENT.md); this is documentation review only, not runtime evidence.
- Browser testing on `127.0.0.1:62238` confirmed task creation/detail and pause/resume only within this prototype's local database. This validates prototype behavior, not the planned A3 WorkBuddy integration.
- Isolated MCP subprocess tests cover initialization, tool discovery, task creation, and cross-process readback from the same store. MCP version-tool tests cover candidate creation, manifest validation, and version-use recording with client identity fixed to the MCP channel and installed/loaded states left `unverified`. These are local adapter tests, not WorkBuddy client acceptance.
- No WorkBuddy user/project Connector settings have been changed, and no connector has been installed or run in WorkBuddy Desktop 5.6.2.
- Candidate `4.3.0` was created and verified: 409 assets, release ID `release_b5818624f90131b593d1641a`, manifest SHA-256 `fe200a12323440b203af1814f75f9895a3425afc0d6f28509cfc349a8117b5cb`, `valid: true`, no verification errors. Later A4 hardening edits mean this captured candidate is not the current working-tree snapshot. It remains `candidate`; no final candidate, release promotion, or client installation occurred.
- The prototype-triggered backup exists at `C:\Users\Administrator\AppData\Local\Temp\douyin-ops-workbench-live-a4\backups\governance-20260925T091341Z.zip`; size 3,393,314 bytes; SHA-256 `b4afa992a4448c4e9bf57700b258350352dfa240c586cca3ada4b6baebc39af0`. ZIP integrity passed and includes `governance.sqlite` plus 410 other entries. Restore was deliberately not run against the prototype data.
- Backup and restore now serialize operations within the service process. Restore stages and integrity-checks a replacement database before `os.replace`; a simulated failure during the staged database copy preserved existing records. This is not a cross-process maintenance lock: stop other service/CLI processes before operational restore.

## A4 local verification and runtime boundary

- Latest local automated run: **25 tests passed**. In addition to the previous 22 service/workbench tests, three MCP tests verify stdio initialization and tool discovery, shared-store creation/readback across processes, repeated task creation idempotency, stale revision rejection, isolated release candidate creation and hash validation, and version-use recording with MCP source identity and installed/loaded states left `unverified`.
- `python -m compileall -q tooling` and `node --check tooling/workbench/app.js` passed.
- The B handoff `verify_contracts.py` was run from an isolated temporary copy: **13** fixture/gate checks and **552** reference-file hash checks passed. The verifier's own scope excludes live system/WorkBuddy tests; the B handoff source was not modified.
- A local simulated path reaches topic approval, plan approval, production, delivery, task close, version-use end, and archive reconciliation. It is not a real expert or vendor execution.
- The shared 30-case matrix is only partially covered locally. B-owned authorization, source ingestion/conflict, external job reconciliation, server migration, and environment-isolation cases are not established by these local tests.

## A5/shared integration boundary

- Local tests now compare required/top-level fields of the six valid shared fixtures against their schemas and inspect forged-actor/missing-lease examples. This is a lightweight consistency guard, not a full Draft 2020-12 JSON Schema validator; no `jsonschema` package is installed.
- Task creation now matches the shared schema by treating `route_hint` as optional. Artifact response DTOs match the shared field set. Version-usage `command_id` and `idempotency_key` are local transport/idempotency metadata, not fields in the shared `version-usage` DTO; an A/B adapter must keep that boundary explicit.
- No running B-side Ontology service, jointly signed contract hash, migration environment, or real `tools/list` response is available. A/B integration and migration remain `not_run`, not pass.
- Known policy-version naming and transport-envelope questions are documented in `shared-contract-compatibility.md`.

## Remaining acceptance

1. In a dedicated WorkBuddy 5.6.2 test project, install the MCP connector with isolated data/workspace roots; verify configuration acceptance, tool discovery, a real lead-driven handoff, and that the browser workbench reads the same task/version records.
2. Separately capture client/version evidence and perform a real minimal team creation/member invocation, then verify Skill loading and task/version Skill invocation.
3. Complete the local A4 exception matrix and run the shared T01-T30 cases where A can provide the owning behavior; label each as local, simulated, real-platform, or not_run.
4. Obtain the B-side executable service and jointly freeze the schema/version/hash; run permission, migration, rollback, and cross-system conflict tests.
5. The requested current-state HTML report is available at [专家团当前流程与规划对照报告.html](专家团当前流程与规划对照报告.html). It is a stage report, not a completion claim; update it to a completion report only after required A0-A5 and real joint acceptance evidence exists.
