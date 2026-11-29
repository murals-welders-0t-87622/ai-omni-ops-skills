from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .governance.service import GovernanceError, GovernanceService


PROTOCOL_VERSIONS = {
    "2024-11-05",
    "2025-03-26",
    "2025-06-18",
    "2025-11-25",
}
DEFAULT_PROTOCOL_VERSION = "2025-03-26"
SERVER_INFO = {
    "name": "douyin-ops-governance",
    "version": "0.1.0",
}


def _schema(
    properties: dict[str, Any],
    required: list[str] | None = None,
    *,
    additional_properties: bool = False,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "additionalProperties": additional_properties,
    }
    if required:
        result["required"] = required
    return result


STRING = {"type": "string", "minLength": 1}
STRING_ARRAY = {"type": "array", "items": STRING}
IDENTIFIER_FIELDS = {
    "command_id": STRING,
    "idempotency_key": STRING,
}

VERSION_EVIDENCE = _schema(
    {
        "state": {
            "type": "string",
            "enum": ["verified", "unverified", "self_reported"],
        },
        "manifest_hash": {
            "type": ["string", "null"],
            "pattern": "^[a-f0-9]{64}$",
        },
        "evidence_refs": STRING_ARRAY,
    },
    ["state", "evidence_refs"],
)


TOOLS = [
    {
        "name": "ops_stage_contract",
        "description": (
            "只读返回本任务阶段的验收 schema、真实 input_revision、策略检查项和未通过模板。"
            "模板不是证据，不自动打分；submitted 不等于 accepted。"
        ),
        "inputSchema": _schema({"task_id": STRING, "stage_run_id": STRING}, ["task_id"]),
    },
    {
        "name": "ops_assessment_check",
        "description": (
            "只读预检查 gate assessment JSON 的字段和策略，不登记文件、不推进阶段、不替用户批准。"
            "请先 ops_stage_contract 取模板，补充真实证据后传 assessment_json 字符串。"
        ),
        "inputSchema": _schema({
            "task_id": STRING, "stage_run_id": STRING, "assessment_json": STRING,
        }, ["task_id", "stage_run_id", "assessment_json"]),
    },
    {
        "name": "ops_topic_save",
        "description": (
            "受控保存单条抖音选题。传扁平字段，程序组装 item 对象、核对任务品牌、"
            "排重、自动记录工具调用并读回验证。必须先有业务 task_id；相同 request_id 不重放。"
            "unknown/sending/checking 状态禁止重试，先人工核查。不是专家或 Skill 调度工具。"
        ),
        "inputSchema": _schema({
            "task_id": STRING, "request_id": STRING,
            "topic_title": STRING, "topic_content": STRING,
            "content_format": {"type": "string", "enum": ["视频", "图文", "长文章"]},
            "presentation_format": STRING,
            "topic_goal": STRING, "expert_skill": STRING,
            "reuse_cycle": STRING, "reusable": {"type": "boolean"},
            "recovery_for": STRING,
        }, ["task_id", "request_id", "topic_title", "topic_content"]),
    },
    {
        "name": "ops_topic_verify",
        "description": (
            "只读中台复核已有 unknown 调用，不创建或更新选题；仅更新本地核验记录。"
            "须给出 guard call_id、已有 topic_id 和哈希匹配的原始扁平请求 JSON。"
            "保留原失败事件和原结束时间，按中台字段规则核对，禁止用新请求冒充原始请求。"
        ),
        "inputSchema": _schema({
            "call_id": STRING, "topic_id": STRING, "original_request_json": STRING,
        }, ["call_id", "topic_id", "original_request_json"]),
    },
    {
        "name": "ops_tool_call_list",
        "description": "只读查询本任务由程序实际执行的工具调用流水；与专家/Skill 上报分开。",
        "inputSchema": _schema({"task_id": STRING}, ["task_id"]),
    },
    {
        "name": "ops_task_list",
        "description": "读取治理台账中的最近任务。这里只返回已由治理工具登记的任务，不会扫描 WorkBuddy 的其他会话。",
        "inputSchema": _schema(
            {"limit": {"type": "integer", "minimum": 1, "maximum": 500}}
        ),
    },
    {
        "name": "ops_task_context",
        "description": "读取任务当前 revision、阶段、工作目录和产物修订，供 WorkBuddy 恢复或继续同一任务。",
        "inputSchema": _schema({"task_id": STRING}, ["task_id"]),
    },
    {
        "name": "ops_execution_overview",
        "description": "按专家或 Skill 汇总主动上报的调用次数、成功、失败和恢复次数；不是 WorkBuddy 被动观测指标。",
        "inputSchema": _schema({}),
    },
    {
        "name": "ops_execution_event_record",
        "description": (
            "在真实专家或 Skill 调用前主动记录 started，收到实际结果后记录 succeeded/failed；"
            "恢复尝试须引用已有失败调用，"
            "并说明处理方法；结果均标为 MCP 工具上报，不能据此证明原生专家或 Skill 已加载。"
        ),
        "inputSchema": _schema(
            {
                "schema_version": {"type": "string", "const": "1.0.0"},
                **IDENTIFIER_FIELDS,
                "task_id": STRING,
                "invocation_id": STRING,
                "parent_invocation_id": {"type": ["string", "null"]},
                "recovery_for_invocation_id": {"type": ["string", "null"]},
                "recovery_method": {"type": ["string", "null"]},
                "stage_run_id": {"type": ["string", "null"]},
                "subject_kind": {"type": "string", "enum": ["expert", "skill"]},
                "subject_id": STRING,
                "event_type": {
                    "type": "string",
                    "enum": ["started", "succeeded", "failed"],
                },
                "attempt_no": {"type": "integer", "minimum": 1},
                "error_code": {"type": ["string", "null"]},
                "error_message": {"type": ["string", "null"]},
                "evidence_refs": STRING_ARRAY,
            },
            [
                "schema_version", "command_id", "idempotency_key", "task_id",
                "invocation_id", "subject_kind", "subject_id", "event_type",
                "attempt_no", "evidence_refs",
            ],
        ),
    },
    {
        "name": "ops_task_create",
        "description": (
            "新业务交付开始时主动创建治理任务，成功取得 task_id 后再调度专家；每个新交付调用一次；"
            "重试必须复用 command_id 与 idempotency_key。"
        ),
        "inputSchema": _schema(
            {
                "schema_version": {"type": "string", "const": "1.0.0"},
                **IDENTIFIER_FIELDS,
                "brand_id": STRING,
                "goal": STRING,
                "scope_end": STRING,
                "route_hint": {
                    "type": "string",
                    "enum": [
                        "brand_to_plan",
                        "topic_to_video",
                        "script_to_video",
                        "revise_deliverable",
                        "weekly_review",
                        "bounded_ad_hoc",
                    ],
                },
                "source_refs": STRING_ARRAY,
                "parent_id": {"type": ["string", "null"]},
            },
            [
                "schema_version",
                "command_id",
                "idempotency_key",
                "brand_id",
                "goal",
                "scope_end",
                "source_refs",
            ],
        ),
    },
    {
        "name": "ops_task_command",
        "description": (
            "执行受治理服务校验的阶段/任务命令。action 仅支持 claim_stage、"
            "submit_stage、evaluate_stage、record_approval、request_change、pause、"
            "cancel、resume、close_task；payload 字段必须严格符合该 action 契约。"
            "每次状态变更提供最新 expected_revision，并为语义操作稳定生成 command_id/"
            "idempotency_key；取消、关闭和审批必须先取得用户明确决定。"
        ),
        "inputSchema": _schema(
            {
                "schema_version": {"type": "string", "const": "1.0.0"},
                **IDENTIFIER_FIELDS,
                "task_id": STRING,
                "expected_revision": {"type": "integer", "minimum": 1},
                "action": {
                    "type": "string",
                    "enum": [
                        "claim_stage",
                        "submit_stage",
                        "evaluate_stage",
                        "record_approval",
                        "request_change",
                        "pause",
                        "cancel",
                        "resume",
                        "close_task",
                    ],
                },
                "payload": {"type": "object"},
            },
            [
                "schema_version",
                "command_id",
                "idempotency_key",
                "task_id",
                "expected_revision",
                "action",
                "payload",
            ],
        ),
    },
    {
        "name": "ops_artifact_register",
        "description": (
            "登记任务工作目录内已存在的产物文件及 SHA-256。服务会拒绝工作目录外路径，"
            "并要求 revision_no 按产物逐次递增。"
        ),
        "inputSchema": _schema(
            {
                **IDENTIFIER_FIELDS,
                "task_id": STRING,
                "artifact_id": STRING,
                "revision_no": {"type": "integer", "minimum": 1},
                "kind": STRING,
                "file_path": STRING,
                "mime_type": {"type": ["string", "null"]},
                "metadata": {"type": "object"},
                "source_refs": STRING_ARRAY,
            },
            [
                "command_id",
                "idempotency_key",
                "task_id",
                "artifact_id",
                "revision_no",
                "kind",
                "file_path",
            ],
        ),
    },
    {
        "name": "ops_release_list",
        "description": "读取本地专家包版本候选及其安装/加载登记状态；候选或自述状态不代表 WorkBuddy 已真实加载。",
        "inputSchema": _schema(
            {"limit": {"type": "integer", "minimum": 1, "maximum": 500}}
        ),
    },
    {
        "name": "ops_release_create_candidate",
        "description": (
            "按专家包白名单文件创建不可变版本候选快照。此操作不会发布、安装或热加载版本。"
        ),
        "inputSchema": _schema(
            {
                **IDENTIFIER_FIELDS,
                "version": {
                    "type": "string",
                    "pattern": "^\\d+\\.\\d+\\.\\d+$",
                },
                "contract_version": STRING,
                "policy_version": STRING,
                "validation_refs": STRING_ARRAY,
                "compatibility": _schema(
                    {
                        "previous_release_id": {"type": ["string", "null"]},
                        "level": {
                            "type": "string",
                            "enum": ["PATCH", "MINOR", "MAJOR"],
                        },
                        "migration_required": {"type": "boolean"},
                        "reason": STRING,
                    },
                    [
                        "previous_release_id",
                        "level",
                        "migration_required",
                        "reason",
                    ],
                ),
            },
            [
                "command_id",
                "version",
                "contract_version",
                "policy_version",
                "validation_refs",
                "compatibility",
            ],
        ),
    },
    {
        "name": "ops_release_validate",
        "description": "校验指定不可变版本候选的 manifest 与文件哈希。",
        "inputSchema": _schema({"release_id": STRING}, ["release_id"]),
    },
    {
        "name": "ops_version_usage_record",
        "description": (
            "仅在候选 release 已存在且已校验时记录任务开始/结束/漂移时使用的版本；"
            "MCP 调用只能证明此工具被调用；"
            "WorkBuddy 客户端实际安装/加载状态没有独立证据时必须填 unverified，"
            "不得将模型自述填成 verified。"
        ),
        "inputSchema": _schema(
            {
                "schema_version": {"type": "string", "const": "1.0.0"},
                **IDENTIFIER_FIELDS,
                "task_id": STRING,
                "release_id": STRING,
                "client_id": STRING,
                "phase": {
                    "type": "string",
                    "enum": ["start", "end", "drift"],
                },
                "desired_manifest_hash": {
                    "type": "string",
                    "pattern": "^[a-f0-9]{64}$",
                },
                "installed": VERSION_EVIDENCE,
                "loaded": VERSION_EVIDENCE,
                "drift": {"type": "boolean"},
            },
            [
                "schema_version",
                "command_id",
                "idempotency_key",
                "task_id",
                "release_id",
                "client_id",
                "phase",
                "desired_manifest_hash",
                "installed",
                "loaded",
                "drift",
            ],
        ),
    },
]

TOOL_NAMES = {tool["name"] for tool in TOOLS}
WRITE_TOOLS = {
    "ops_execution_event_record",
    "ops_task_create",
    "ops_task_command",
    "ops_artifact_register",
    "ops_release_create_candidate",
    "ops_version_usage_record",
}
MCP_SOURCE_PREFIX = "workbuddy-mcp:"
MCP_CLIENT_ID = "workbuddy-mcp-stdio"


def _tool_error(error: dict[str, Any]) -> dict[str, Any]:
    return {
        "isError": True,
        "content": [
            {
                "type": "text",
                "text": json.dumps({"error": error}, ensure_ascii=False),
            }
        ],
    }


def _tool_success(value: Any) -> dict[str, Any]:
    return {
        "isError": False,
        "content": [
            {
                "type": "text",
                "text": json.dumps(value, ensure_ascii=False, separators=(",", ":")),
            }
        ],
    }


def _stamp_source(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    stamped = dict(arguments)
    if name in WRITE_TOOLS and isinstance(stamped.get("command_id"), str):
        command_id = stamped["command_id"]
        if not command_id.startswith(MCP_SOURCE_PREFIX):
            stamped["command_id"] = MCP_SOURCE_PREFIX + command_id

    if name == "ops_task_command":
        payload = stamped.get("payload")
        if isinstance(payload, dict) and stamped.get("action") == "claim_stage":
            stamped["payload"] = {**payload, "client_id": MCP_CLIENT_ID}
    elif name == "ops_version_usage_record":
        stamped["client_id"] = MCP_CLIENT_ID
    return stamped


def call_tool(
    name: str, arguments: dict[str, Any], service: GovernanceService
) -> dict[str, Any]:
    # region debug-point A:argument-shape
    import os
    import urllib.request
    debug_url = os.environ.get("DOUYIN_DEBUG_URL", "")
    if debug_url.startswith("http://127.0.0.1:"):
        try:
            urllib.request.urlopen(urllib.request.Request(
                debug_url, data=json.dumps({
                    "sessionId": "topic-mcp-schema",
                    "runId": os.environ.get("DOUYIN_DEBUG_RUN", "pre-fix"),
                    "hypothesisId": "A", "msg": "[DEBUG] MCP argument shape",
                    "data": {"tool": name, "type": type(arguments).__name__},
                }).encode(), headers={"Content-Type": "application/json"}
            ), timeout=0.5).close()
        except Exception:
            pass
    # endregion
    if name not in TOOL_NAMES:
        return _tool_error(
            {"code": "UNKNOWN_TOOL", "message": f"Unknown governance tool: {name}."}
        )
    if not isinstance(arguments, dict):
        return _tool_error(
            {"code": "INVALID_ARGUMENTS", "message": "Tool arguments must be an object."}
        )

    arguments = _stamp_source(name, arguments)
    try:
        if name == "ops_stage_contract":
            result = service.stage_contract(arguments["task_id"], arguments.get("stage_run_id"))
        elif name == "ops_assessment_check":
            result = service.assessment_check(
                arguments["task_id"], arguments["stage_run_id"], arguments["assessment_json"],
            )
        elif name == "ops_topic_save":
            from tooling.topic_gateway import TopicGateway
            result = TopicGateway(service).save(arguments)
        elif name == "ops_topic_verify":
            from tooling.topic_gateway import TopicGateway
            result = TopicGateway(service).verify(arguments)
        elif name == "ops_tool_call_list":
            result = service.get_task(arguments["task_id"])["tool_calls"]
        elif name == "ops_task_list":
            result = service.list_tasks(arguments.get("limit", 100))
        elif name == "ops_task_context":
            result = service.task_context(arguments["task_id"])
        elif name == "ops_execution_overview":
            result = service.execution_overview()
        elif name == "ops_execution_event_record":
            result = service.record_execution_event(
                arguments, source_level="workbuddy_tool_reported"
            )
        elif name == "ops_task_create":
            result = service.create_task(arguments)
        elif name == "ops_task_command":
            result = service.execute_command(arguments)
        elif name == "ops_artifact_register":
            result = service.register_artifact(arguments)
        elif name == "ops_release_list":
            result = service.list_releases(arguments.get("limit", 100))
        elif name == "ops_release_create_candidate":
            result = service.create_release_candidate(arguments)
        elif name == "ops_release_validate":
            result = service.verify_release(arguments["release_id"])
        else:
            result = service.record_version_usage(arguments)
        if name in ("ops_topic_save", "ops_topic_verify"):
            response = _tool_success(result)
            response["isError"] = result["status"] not in ("verified", "existing")
            return response
        if name in WRITE_TOOLS and isinstance(result, dict):
            result = {
                **result,
                "recorded_via": MCP_CLIENT_ID,
                "evidence_level": "workbuddy_tool_reported",
            }
        return _tool_success(result)
    except GovernanceError as exc:
        return _tool_error(exc.as_dict())
    except (KeyError, TypeError, ValueError) as exc:
        return _tool_error(
            {"code": "INVALID_ARGUMENTS", "message": str(exc)}
        )
    except Exception:
        print(f"Unhandled error in MCP tool {name}.", file=sys.stderr, flush=True)
        return _tool_error(
            {"code": "INTERNAL_ERROR", "message": "The governance tool failed."}
        )


def handle_message(
    message: Any, service: GovernanceService
) -> dict[str, Any] | None:
    if not isinstance(message, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request"},
        }

    request_id = message.get("id")
    has_id = "id" in message
    method = message.get("method")
    if message.get("jsonrpc") != "2.0" or not isinstance(method, str):
        if not has_id:
            return None
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32600, "message": "Invalid Request"},
        }

    if not has_id:
        return None

    params = message.get("params", {})
    if not isinstance(params, dict):
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32602, "message": "Invalid params"},
        }

    if method == "initialize":
        requested_version = params.get("protocolVersion")
        if requested_version and requested_version not in PROTOCOL_VERSIONS:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32602,
                    "message": "Unsupported MCP protocol version.",
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": requested_version or DEFAULT_PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        result: dict[str, Any] = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments", {})
        if not isinstance(name, str) or not isinstance(arguments, dict):
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32602, "message": "Invalid tool call parameters."},
            }
        result = call_tool(name, arguments, service)
    else:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": "Method not found"},
        }

    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def serve(input_stream: TextIO, output_stream: TextIO, service: GovernanceService) -> int:
    for line in input_stream:
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
        else:
            response = handle_message(message, service)
        if response is not None:
            output_stream.write(
                json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n"
            )
            output_stream.flush()
    return 0


def main() -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        return serve(sys.stdin, sys.stdout, GovernanceService())
    except Exception as exc:
        print(f"Unable to start governance MCP server: {exc}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
