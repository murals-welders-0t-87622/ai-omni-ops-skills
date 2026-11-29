# Development Status

Date: 2026-09-26
Workspace: isolated copy `development/douyin-fullflow-ops-next/`  
Overall: **not complete**. Local governance tooling is implemented and tested; real WorkBuddy and Ontology acceptance are not_run.

## Milestones

| Milestone | State | Evidence / remaining boundary |
|---|---|---|
| A0 baseline and client probe | Partial | Source copy/inventory/hash baseline is recorded; Windows metadata identifies the desktop client as WorkBuddy 5.6.2. Real team/member invocation and compatibility of documented Hook APIs remain unverified. |
| C1 shared contract freeze | Blocked | Local schema/fixture checks exist. No joint owner sign-off or shared schema hash. |
| A1 routes and capabilities | Local draft complete; baseline delta under review | Current isolated copy contains six routes, 45 internal Skill directories and one external capability. The initial A0 record counted 43 internal Skills; the two-entry delta needs source/history reconciliation. Not jointly frozen or runtime-loaded. |
| A2 recorder and version service | Local implementation complete; runtime acceptance pending | The task-record and version-governance Skills are registered and document the available CLI. SQLite, idempotency, revision/lease handling, artifact DTO, archive and usage records are implemented. Real WorkBuddy Skill loading/invocation remains not_run. |
| A3 WorkBuddy governance surface | Local stdio MCP adapter implemented; WorkBuddy 5.6.2 acceptance pending | Nine tools reuse the browser workbench's `GovernanceService` and SQLite ledger. The team lead must call them at handoffs; this is not passive event capture or automatic sync. Isolated protocol and shared-store tests pass, but no connector is installed in WorkBuddy, and an embedded UI, client compatibility, expert execution evidence, and runtime Skill receipts remain unverified. See `A3-WORKBUDDY-INTEGRATION-ASSESSMENT.md`. |
| A4 abnormal and end-to-end tests | Partial | 25 automated tests pass, including three MCP stdio task/version adapter tests and simulated topic-to-video and script-to-video paths. See the case matrix below. Real experts, external vendors and full T01-T30 are not_run. |
| A5 Ontology integration | Blocked by environment | No executable B-side service or joint test environment is available. No authority takeover, migration receipt, or rollback test. |
| I1/I2 joint acceptance and pilot | Not run | Depends on A4, B5, shared contract freeze, and explicit authorization. |

## Verification Evidence

- Automated tests: `python -m unittest discover -s tooling/tests -v` — **25 passed** on 2026-09-26.
- Static checks: `python -m compileall -q tooling` and `node --check tooling/workbench/app.js` — passed.
- Local shared-contract acceptance: the B handoff's isolated `verify_contracts.py` copy passed 13 fixture/gate examples and verified 552 reference-file hashes. The run wrote only to a temporary copy; it is not a live B-service or WorkBuddy test.
- Workbench browser: current-code local instance at `http://127.0.0.1:62238/`; task create/detail and pause/resume were exercised.
- Candidate release: `4.3.0`, `release_b5818624f90131b593d1641a`, 409 assets, manifest SHA-256 `fe200a12323440b203af1814f75f9895a3425afc0d6f28509cfc349a8117b5cb`, verification `valid: true`, no errors. It was created before later A4 hardening edits, so it verifies that captured snapshot but is not a snapshot of the current working tree. Status remains `candidate`; no final candidate was created.
- Backup created through the standalone prototype: `C:\Users\Administrator\AppData\Local\Temp\douyin-ops-workbench-live-a4\backups\governance-20260925T091341Z.zip`; 3,393,314 bytes; SHA-256 `b4afa992a4448c4e9bf57700b258350352dfa240c586cca3ada4b6baebc39af0`; ZIP CRC test passed; contains `governance.sqlite` and 410 other entries. No restore was performed against the live prototype.
- Restore failure injection during staged database copy preserved the pre-existing database and snapshots. The in-process lock does not coordinate another CLI/service process; stop other processes before operational restore.

## Shared Contract Notes

- Task creation matches `task-create/1.0.0`; `route_hint` is optional as specified by the schema.
- The local artifact response matches the shared artifact DTO field sets and uses a `local` locator.
- Gate assessment and command inputs are checked against shared field sets and local fixed policy. Missing quality scores do not pass.
- Local version-usage transport additionally accepts `command_id` and `idempotency_key` for local idempotency. These are not part of the shared version-usage DTO; an A/B adapter must separate transport metadata from the shared payload.
- Six valid fixture files receive lightweight top-level required/allowed field checks; command and gate examples also receive targeted checks. This is not a full JSON Schema 2020-12 implementation. The `jsonschema` package is not installed.
- Known policy-version naming and transport-envelope questions are recorded in [shared-contract-compatibility.md](shared-contract-compatibility.md).

## A4 Shared Matrix

`PASS_LOCAL` means local implementation behavior only. It does not imply B-side authorization, external vendor behavior, or real WorkBuddy execution.

| ID | State | Evidence / gap |
|---|---|---|
| T01 | NOT_RUN | B-owned source classification and provenance service unavailable. |
| T02 | NOT_RUN | B-owned duplicate import behavior unavailable. |
| T03 | NOT_RUN | B-owned conflicting fact preservation unavailable. |
| T04 | PASS_LOCAL | `test_script_route_reviews_input_before_production_plan` uses a synthetic supplied-script reference and verifies input review is first, acceptance advances to production planning, and the original source reference is preserved. This is local route behavior, not real script-expert execution. |
| T05 | PASS_LOCAL | High quality score with failed hard check returns `blocked`. |
| T06 | PASS_LOCAL | Score exactly `0.80` passes at threshold `0.80`. |
| T07 | PASS_LOCAL | Applicable quality item with `achieved: null` returns `changes_requested`. |
| T08 | PASS_LOCAL | Competing local stage claim returns `STAGE_ALREADY_CLAIMED`; one lease remains. |
| T09 | PASS_LOCAL | Identical idempotent command replay returns stored response. |
| T10 | PASS_LOCAL | Reusing an idempotency key with a different payload returns `IDEMPOTENCY_CONFLICT`. |
| T11 | PASS_LOCAL | Upstream change supersedes a running downstream stage; its late submit is rejected and the unregistered candidate file remains available. |
| T12 | PARTIAL_LOCAL | Changing one registered production-plan artifact reopens only `production_plan` and its dependent production/delivery stages; the accepted creative stage remains unchanged. Cover-only selective rerun is not tested because cover assets are not modeled as an independent tracked stage/artifact. |
| T13 | PASS_LOCAL | Topic confirmation binds the accepted revision; a later change invalidates that approval and prevents new downstream tasks from reusing the stale topic. A simulated video-plan revision also invalidates its three-artifact approval, requires approval of the new current set, and closes using latest stage generations while retaining superseded history. Existing child tasks remain historical. |
| T14 | NOT_RUN | Unknown external-job submission reconciliation is B-owned and unavailable. |
| T15 | NOT_RUN | External callback replay/order and budget reconciliation unavailable. |
| T16 | NOT_RUN | Late external success after cancellation unavailable. |
| T17 | PASS_LOCAL | Injected version-use logging failure leaves the task completed with `archive_status=pending`; after logging recovers, version-use end and archive reconciliation complete without rerunning production. |
| T18 | PASS_LOCAL | WAL persistence survives service recreation; staged restore-copy failure preserves current database. Not a real platform outage test. |
| T19 | PARTIAL_LOCAL | Missing/wrong-brand parent and artifact path escape are rejected; full cross-brand authorization and no-leak server behavior require B. |
| T20 | NOT_RUN | Server token revocation/replay protection requires B. |
| T21 | NOT_RUN | Legacy MCP/web bypass prevention requires B. |
| T22 | PARTIAL_LOCAL | Source diff and self-reported-vs-unverified usage are represented; changed file with an unreloaded live session is not tested. |
| T23 | PARTIAL_LOCAL | Removing a Skill from an isolated package identifies the owning expert, impacted route, and active local tasks. WorkBuddy loaded-session warning delivery and acknowledgement lifecycle still need client evidence. |
| T24 | PARTIAL_LOCAL | Candidate compatibility metadata is captured; forced-stage migration of in-flight tasks is not implemented/verified. |
| T25 | PARTIAL_LOCAL | Six bounded routes exist; consultation-without-mutation behavior needs a dedicated case. |
| T26 | NOT_RUN | Prompt-injection-as-source-content behavior requires real expert run and adversarial fixture. |
| T27 | PASS_LOCAL | Two same-day script-to-video tasks receive distinct workspaces; same-named synthetic delivery files remain separately registered. |
| T28 | NOT_RUN | Migration receipt recovery depends on B-side authority service. |
| T29 | PARTIAL_LOCAL | Local backup/restore checks task and release snapshot recovery; cross-environment permissions and external jobs are not represented. |
| T30 | NOT_RUN | Production/staging project isolation is B-owned and unavailable. |

## Next Acceptance Steps

1. Reconcile the initial 43-Skill A0 baseline against the current 45 internal Skill directories and record the two-entry change history.
2. Confirm whether the documented CodeBuddy Hooks apply to WorkBuddy Desktop 5.6.2; validate payloads in an isolated test project and prove expert-team filtering before enabling any event forwarding.
3. Ask the platform owner whether a supported custom UI/panel extension exists; retain A3 as not accepted until the agreed WorkBuddy task surface and event evidence are tested.
4. Run A0 and A2 minimal real calls in the supported WorkBuddy client after confirming runtime compatibility; capture team/member call evidence, loaded Skill version, and task/version Skill results.
5. Finish local partial A4 cases that do not depend on B, then record actual test IDs and evidence paths.
6. Obtain the B-side executable service, freeze and sign the shared contract version/hash, and execute B-owned permission, migration, external-job, rollback and isolation tests.
7. Do not generate the final HTML completion report until required A0-A5 and joint acceptance evidence is available. Keep all unrun cases labeled `NOT_RUN`.
