# Local Governance Tooling

This isolated development copy contains a Python standard-library recorder and
a loopback-only local workbench. It is not an Ontology service and does not
provide team authentication or proof of WorkBuddy execution.

## Requirements

- Python 3.11 or newer
- No third-party Python packages

## Data locations

- `DOUYIN_GOVERNANCE_HOME`: SQLite database, immutable release snapshots, and
  workbench-created backups.
- `DOUYIN_WORKSPACE_ROOT`: per-task workspaces.

When unset, the service uses the current user's local application data directory
and `~/Documents/DouyinWorkspace`.

## Run

From the package root:

```text
python -m tooling.governance.cli --help
python -m tooling.workbench.server --port 8765
```

For an isolated environment, provide explicit writable roots:

```text
python -m tooling.workbench.server --port 0 --data-root <local-data-dir> --workspace-root <workspace-dir>
```

Port `0` asks the operating system to assign an available loopback port; the
selected URL is printed at startup.

Open `http://127.0.0.1:8765/` on the same machine. The server always binds to
loopback. The workbench checks the host, same-origin requests, a per-process
CSRF token, and a same-site session cookie. Do not expose it through a reverse
proxy or change the bind address without adding real authentication.

## WorkBuddy custom MCP connector

`tooling.mcp_server` is a local stdio MCP adapter over the same
`GovernanceService` and SQLite data used by the workbench. It exposes task
list/context/create/command, artifact registration, release list/create/verify,
version-usage recording, execution event recording, and execution overview
tools. It does not read WorkBuddy databases,
monitor sessions, or passively discover Agent/Skill activity. A governance
record is written only when the WorkBuddy Agent explicitly calls a tool.

For each reported expert/Skill invocation, `ops_execution_event_record` records
`started` followed by `succeeded` or `failed` under the same `invocation_id`.
A recovery attempt uses a new ID, references an already failed invocation via
`recovery_for_invocation_id`, and provides a `recovery_method`. Both events are
idempotent and append-only; a failed invocation is not erased when recovery
succeeds. The task context includes the chain, and `ops_execution_overview`
groups attempts, successes, failures, recovered failures, and missing end
reports by expert/Skill. Elapsed time measures time between MCP reports, not
independently observed WorkBuddy execution time. Execution reports do not
advance the task revision or approve a stage.

The WorkBuddy Connector page documents custom MCP connectors and says external
data is accessed on demand, not periodically fetched:

- https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Connector

The linked MCP setup guide shows a stdio configuration shape, but is published
for CodeBuddy IDE. Confirm the exact configuration fields in WorkBuddy Desktop
5.6.2 before installing; this example is a template, not an installed setting:

```json
{
  "mcpServers": {
    "douyin-ops-governance": {
      "type": "stdio",
      "command": "C:\\Path\\To\\Python311\\python.exe",
      "args": ["-m", "tooling.mcp_server"],
      "env": {
        "PYTHONPATH": "D:\\Path\\To\\douyin-fullflow-ops-next",
        "DOUYIN_GOVERNANCE_HOME": "D:\\Path\\To\\isolated-runtime\\governance",
        "DOUYIN_WORKSPACE_ROOT": "D:\\Path\\To\\isolated-runtime\\workspace"
      },
      "description": "Local task and version governance tools"
    }
  }
}
```

Add the connector only through an isolated WorkBuddy test project after
reviewing the paths. Use a dedicated writable data/workspace root; do not point
it at production records or another Docker/database instance. The connector
runs as the current Windows user and has that user's filesystem permissions.
The stdio transport opens no network port.

Tools use the existing revision checks, idempotency keys, and artifact path
boundaries. A successful tool call proves that WorkBuddy called the governance
tool; expert execution and loaded Skill versions remain `unverified` unless
separate runtime evidence is available. The workbench can read the same ledger
when configured with the same data root, but that does not make its page an
embedded WorkBuddy panel.

The workbench shows the per-task call timeline and aggregated reported
statistics from `/api/execution-overview`, refreshing visible task data every
10 seconds. It does not discover calls omitted by the Agent. Do not treat the
reported rates as a performance ranking without checking evidence and sample
size. In a parallel WorkBuddy test setup, explicitly choose the `-test` MCP
connector and its isolated data root; duplicate tool names across connectors
can otherwise write to the wrong ledger.

## Read-only WorkBuddy call audit

```text
python -m tooling.audit_workbuddy_session "<absolute-path-to-session.jsonl>"
```

This reads persisted `function_call` / `function_call_result` records and pairs
them by call ID. It reports topic parameter root types, reported outcomes and
actual governance calls through `DeferExecuteTool`. Assistant prose is not
execution evidence. It does not replay requests, write governance events or
print original business payloads. Missing results remain unverified; malformed
records are reported by line number.

For the 2026-09-26 incident, 13 array-shaped topic requests were rejected and
one `{ "item": {...} }` request succeeded. See
`references/mcp-write-contract.md` for the corrected execution rules.
The test workspace `AGENTS.md` supplies a per-turn entry reminder; this remains
an instruction, not a runtime interception mechanism.

## Discoverable stage assessment

`ops_stage_contract(task_id, stage_run_id?)` and `ops_task_context.stage_contract`
publish the current policy, structural schema, required inputs/outputs, stage
input revision and a fail-closed assessment template. Hard checks default false;
quality scores default null. Never use the task revision as the input revision.

`ops_assessment_check(task_id, stage_run_id, assessment_json)` is a read-only
shape/policy preflight, not an evidence reviewer or stage transition. Structural
errors now include JSON paths and missing/unexpected fields. Register a checked
assessment at a new immutable absolute file path for each revision, then invoke
evaluate_stage with stage_run_id and the registered assessment_ref.

All route stages must be accepted before close_task. A submitted stage is not
accepted, and a completed task does not imply archive_status is finished.
Claiming a stage now also synchronizes task status in the same transaction.
This does not retrospectively change old task statuses or score live artifacts.

Bounded-stage contracts include stage meaning and a status-aware remaining
workflow. Clarify checks that acceptance criteria are defined, not that the
final content is already approved. Execute stays within the existing task
scope, including read-only reconciliation of an already saved topic.
Blocked stages remain visible in task_context. A workflow interpretation
correction uses request_change with affected assessment outputs, retaining
the old gate and creating new stage generations without approving anything.
evaluate_stage applies assessment assertions and policy; it is not an
independent fact verifier for arbitrary evidence text.

## Guarded topic save (test connector)

`ops_topic_save` accepts flat task/request IDs, title/content and optional topic
fields. It pins one configured brand connector, validates its current schema,
checks brand context and task state, searches for existing content, builds
`{"item": {...}}` in Python, and verifies saved fields by reading back.
`ops_tool_call_list` and task context expose `tool_calls`. These are separately
labelled `gateway_observed`, never expert/Skill performance records.

The opt-in configuration is `<DOUYIN_GOVERNANCE_HOME>/topic-gateway.json`:

```json
{
  "enabled": true,
  "brand_id": "<pinned-brand-id>",
  "mcp_config_path": "<existing-local-mcp-config>",
  "server_name": "<exact-existing-brand-connector>",
  "expected_url": "http://127.0.0.1:<port>/api/openclaw/mcp"
}
```

No credentials are copied into this file or returned in receipts. HTTPS and
loopback HTTP are supported; redirects and automatic network retries are not.
Schema v3 adds durable call reservations and append-only tool events.
Same task/request ID returns the original receipt without replay. An active,
unknown or verified brand/title reservation blocks a different request ID too.
`verified` requires matching read-back; `existing` means no create was needed.
`failed` is pre-send failure; an explicit recovery uses a new request ID and
`recovery_for` pointing to that failed guard call. `unknown`, `sending`, and
`checking` require read-only/manual reconciliation before any future write.
There is deliberately no automatic unlock/retry on timeout or process death.

New saves validate `content_format` as 视频/图文/长文章. Non-reusable topics
have no reuse cycle. Normalization is recorded instead of being silently
described as byte-for-byte equality.

`ops_topic_verify` accepts `call_id`, `topic_id`, and `original_request_json`.
It requires the original request hash, permits only a finished `unknown` call,
reads brand context and the existing topic, and checks all requested fields
under the confirmed backend normalization rules. It never dispatches create
or update. Success appends `recheck_verified` and preserves the original end
timestamp and all original events. Wrong IDs, wrong brand or substantive
content differences remain unverified. An in-flight call cannot be reconciled.

This is an opt-in guarded create path, not an interceptor for arbitrary
WorkBuddy tools or expert execution. Calls bypassing it are not observed.
Global credentials, the WorkBuddy client and original brand connector are
unchanged. Tests use only a disposable HTTP MCP server and temporary databases.

## Tests

```text
python -m unittest discover -s tooling/tests -v
node --check tooling/workbench/app.js
python -m compileall -q tooling
```

The tests use temporary data roots. They cover SQLite WAL and restart
persistence, command idempotency, revision conflicts, artifact path boundaries,
snapshot hashes and tamper detection, backup/restore, and same-origin workbench
requests.

## Current boundaries

- Release snapshots remain `candidate`; this build does not install or promote
  them to a client release.
- Installed and loaded status remain unverified until a supported client can
  provide independently checkable evidence.
- Local task ownership cannot mutate server-authoritative tasks.
- External generation jobs are not cancelled by local pause or cancel commands.
- The local gate policy and route catalog remain draft and are not a jointly
  frozen A/B contract.
- Backup and restore serialize operations within one service process. Restore
  stages and integrity-checks the replacement database before atomic install.
  Stop any other CLI or service process using the same data root before restore;
  the in-process lock cannot coordinate independent processes.
