# A3 WorkBuddy Integration Assessment

Workspace: isolated copy `development/douyin-fullflow-ops-next/`
Disposition: **A3 remains not accepted.** A local stdio MCP adapter is implemented and tested against the isolated governance service, but it has not been installed or run inside WorkBuddy Desktop 5.6.2.

## Executive assessment

The WorkBuddy [Connector documentation](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Connector) documents custom MCP connectors and explicitly says external data is accessed on demand, not periodically fetched. This provides a viable **in-WorkBuddy tool-call path**: the team lead can create/update tasks, record artifacts and approvals, and register version usage by calling governance tools at each business handoff.

An isolated Python stdio MCP adapter now exposes the existing `GovernanceService` and SQLite ledger. It does not open a network port, create a second task database, read WorkBuddy's private database, or passively monitor other sessions. A record is written only when WorkBuddy actually calls one of the tools. The response and event command ID identify the source as `workbuddy-mcp-stdio` / `workbuddy-mcp:*`, but executor identity and stage completion remain tool-reported unless independently confirmed by runtime evidence.

The Connector document does **not** document an embedded custom dashboard UI or background event subscription. The current browser workbench can read the same ledger, but it is not a WorkBuddy-embedded panel. Public plugin Hooks remain a possible second, independent observation channel; compatibility and payloads remain unverified. Neither this implementation nor its isolated tests are A3 client acceptance.

## Evidence reviewed

Official documentation reviewed on 2026-09-25:

- [WorkBuddy Connector](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Connector)
- [MCP setup guide](https://www.codebuddy.cn/docs/ide/User-guide/MCP)
- [Plugin reference](https://www.workbuddy.ai/docs/cli/plugins-reference)
- [Hooks reference](https://www.workbuddy.ai/docs/cli/hooks)
- [Hooks guide](https://www.workbuddy.ai/docs/cli/hooks-guide)
- [Agent SDK hook system](https://www.workbuddy.ai/docs/cli/sdk-hooks)
- [Agent SDK overview](https://www.workbuddy.ai/docs/cli/sdk)

The local desktop installation is identified as **WorkBuddy 5.6.2** from Windows uninstall metadata and `D:\workbuddy\WorkBuddy.exe` version resources. The pages are hosted on WorkBuddy documentation but describe the “CodeBuddy Code” plugin/runtime, and no public version mapping between WorkBuddy 5.6.2 and the documented Hooks implementation was established. The hooks guide labels Hooks as **Beta** and warns that APIs and runtime behavior may evolve.

## Findings and limits

| Area | Documented candidate | Unresolved or not established |
|---|---|---|
| Lifecycle events | Plugin reference lists events including `SubagentStart`, `SubagentStop`, `TaskCreated`, `TaskCompleted`, and `InstructionsLoaded`. | Event semantics and payload schemas are not provided for all listed events. `TaskCreated` specifically refers to creation via `TaskCreate`; this is not shown to be the expert team's business task lifecycle. |
| Hook delivery | Plugin reference lists `command` and `http`; it says `http` POSTs event JSON to a URL. The Hooks Guide says an individual hook process times out after 60 seconds. | The general Hooks Reference describes `command` and `prompt` configuration but does not document the plugin reference's `http` action in the same way. HTTP-specific authentication, signing, retries, durable queueing, idempotency, and offline recovery are not established. |
| Scope and filtering | Hooks shipped in a plugin are merged with user/project hooks. The plugin reference says plugin hooks apply to the entire session while the plugin is enabled. Tool-name matchers are documented for tool lifecycle events; `FileChanged` can match a filename. | No documented matcher was found for expert/plugin identity on task or sub-agent events. It is not established that unrelated activity in the same session can be reliably excluded. |
| Common event context | SDK hook examples show `session_id`, `cwd`, `permission_mode`, and `hook_event_name`. Tool events include `tool_name` and `tool_input`; `UserPromptSubmit` includes `prompt`. | The common schema does not document a governance task ID, plugin ID, stable expert/agent ID, Skill version, or universal correlation ID. Tool input and prompt may contain user or business-sensitive content. |
| Skill usage/version | Plugin reference says `InstructionsLoaded` fires when `CODEBUDDY.md` or `.codebuddy/rules/*.md` files are loaded. | This does not establish that a plugin Skill was invoked or identify its version. The SDK hook event list does not include `InstructionsLoaded`, which is a documentation-surface discrepancy. |
| Event compatibility | Plugin reference advertises 27+ events. | The SDK hook reference lists a narrower set, including `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `Stop`, `SubagentStop`, compact, and worktree events. Both the event surface and hook action types differ across references. Whether WorkBuddy 5.6.2 supports the documented APIs and payloads remains unverified. |
| Custom connector | WorkBuddy documents custom MCP connectors, MCP + CLI and Skill + CLI integration, and says external data is accessed when instructed rather than periodically fetched. | The Connector documentation does not describe a push/event subscription or custom task-board panel. Exact stdio fields and launch behavior must be tested in WorkBuddy 5.6.2; the linked setup example is from CodeBuddy IDE. |
| Isolated MCP adapter | `tooling/mcp_server.py` implements stdio JSON-RPC initialize, tools/list, tools/call, and nine governance tools over the same local service/ledger as the browser workbench. Isolated tests verify task creation/readback across processes, repeat-call idempotency, stale-revision rejection, release candidate creation and hash validation, and version-use recording with MCP source identity and installed/loaded states left `unverified`. | This proves the adapter and local ledger path only. No WorkBuddy Connector is configured; actual client discovery, tool approval, Windows process launch, and displayed task/workbench synchronization are not tested. MCP records are tool-reported, not passive observations. |
| Product UI | Plugins can provide Skills/commands, agents, hooks, MCP servers, and LSP servers. Agents appear in the `/agents` UI; MCP servers appear as toolkit tools. The Hooks Guide also mentions a `/hooks` panel for reviewing hook configuration. | The documented `/hooks` panel is for hook review/approval, not a custom governance workbench. The reviewed plugin reference does not document arbitrary custom pages, panels, or an embedded workbench extension point. This is a documentation gap, not proof that no separate supported UI API exists. |

## Privacy and event-handling constraints

1. Do not collect prompt text, full tool arguments, transcript contents, or read transcript files merely because a hook provides a path to one.
2. A future prototype should allowlist only the minimum fields needed for correlation and audit. Until schemas and identifiers are verified, treat payloads as sensitive and do not forward them to a remote service.
3. Do not enable a user-wide hook to observe only one plugin by assumption. The documented plugin-hook scope is session-wide; expert-team filtering is not proven.
4. Any HTTP receiver will need an explicit authentication, replay/idempotency, retry, durable-failure, retention, and consent design before it can serve as a governance record.
5. Keep `self_reported`, `observed`, and `server_verified` evidence states distinct. A hook receipt alone must not imply a Skill version was loaded unless the event contains a validated package/version identity.

## Recommended next validation

1. In a dedicated WorkBuddy test project, install the custom MCP connector using isolated `DOUYIN_GOVERNANCE_HOME` and `DOUYIN_WORKSPACE_ROOT` paths. Do not edit user-wide settings or the installed `3.3.0` expert package. Confirm that the documented stdio config fields are accepted by WorkBuddy 5.6.2.
2. From the real WorkBuddy team lead, create a synthetic task, read it back, claim and submit a stage, register a synthetic artifact, record an explicit approval, and create/validate a version candidate. Verify that the browser workbench reading the same data root shows the same IDs and latest revisions.
3. Test duplicate tool calls, stale revisions, server restart, MCP disconnect/reconnect, and a rejected artifact path. Confirm failures do not create duplicate stages or claim completion.
4. Confirm how WorkBuddy exposes its conversation/session/task identity to MCP tools. If none is provided, keep the generated governance `task_id` as the correlation key; do not fabricate a WorkBuddy task/session ID.
5. Separately validate actual sub-agent start/stop and Skill/version runtime evidence through supported client events. Record only synthetic payload fields and redact business content. Do not enable a user-wide Hook based on assumed team filtering.
6. Ask the platform owner whether a supported custom UI/panel extension exists. MCP makes governance operations available inside WorkBuddy, but does not create an embedded dashboard. Keep the current browser view accurately labeled until an embedded UI extension is confirmed.

No hook was installed or enabled. No WorkBuddy global settings, installed plugin files, locked database, or Docker resources were changed.

## A3 acceptance gate

A3 remains **NOT_ACCEPTED** until both product requirements have evidence:

- The MCP Connector is installed and successfully exercised in WorkBuddy 5.6.2, with a real team-lead workflow and the same task/version IDs visible in the shared governance ledger/workbench; an embedded dashboard is a separate requirement that needs a documented UI extension point.
- Actual expert/Skill execution evidence is distinguishable from tool-reported state, and task/version correlation, privacy controls, idempotency, retry/failure handling, and client acceptance have been tested.
