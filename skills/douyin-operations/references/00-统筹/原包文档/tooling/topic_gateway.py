"""Narrow topic-create gateway with durable reservations and observed tool events."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from pathlib import Path

try:
    from .governance.database import _utc_now
    from .governance.service import GovernanceError
    from .mcp_http import McpHttp, UpstreamError
except ImportError:
    from governance.database import _utc_now  # type: ignore
    from governance.service import GovernanceError  # type: ignore
    from mcp_http import McpHttp, UpstreamError  # type: ignore

CREATE = "create_brand_growth_topic_library_item"
READ = "get_brand_growth_topic_library_workspace"
FIELDS = {
    "topic_title": "topicTitle", "topic_content": "topicContent",
    "content_format": "contentFormat", "presentation_format": "presentationFormat",
    "topic_goal": "topicGoal", "expert_skill": "expertSkill",
    "reuse_cycle": "reuseCycle",
}


def digest(value):
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode()).hexdigest()


def list_calls(connection, task_id):
    rows = connection.execute(
        "SELECT * FROM guarded_tool_calls WHERE task_id=? ORDER BY started_at",
        (task_id,),
    ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item.pop("request_hash")
        item.pop("content_key")
        item["source_level"] = "gateway_observed"
        item["events"] = [{
            **dict(e), "details": json.loads(e["details_json"]),
        } for e in connection.execute(
            "SELECT seq,kind,details_json,created_at FROM guarded_tool_events "
            "WHERE call_id=? ORDER BY seq", (row["call_id"],),
        )]
        result.append(item)
    return result


class TopicGateway:
    def __init__(self, service, config=None, client_factory=McpHttp):
        self.service = service
        self.db = service.database
        self.config = config
        self.client_factory = client_factory

    def _client(self, brand_id):
        try:
            config = self.config
            if config is None:
                config = json.loads(
                    (self.db.data_root / "topic-gateway.json").read_text(encoding="utf-8")
                )
            if config.get("enabled") is not True:
                raise ValueError()
            if config["brand_id"] != brand_id:
                raise GovernanceError("BRAND_MISMATCH", "Task does not match the pinned brand.")
            servers = json.loads(Path(config["mcp_config_path"]).read_text(
                encoding="utf-8"))["mcpServers"]
            upstream = servers[config["server_name"]]
            if upstream.get("disabled") or upstream.get("type") != "streamableHttp":
                raise ValueError()
            if upstream["url"] != config["expected_url"]:
                raise ValueError()
            if upstream["headers"].get("x-brand-id") != brand_id:
                raise GovernanceError("BRAND_MISMATCH", "Connector brand does not match task.")
            return self.client_factory(upstream["url"], upstream["headers"], timeout=30)
        except GovernanceError:
            raise
        except Exception:
            raise GovernanceError(
                "GATEWAY_NOT_CONFIGURED", "Pinned test gateway configuration is unavailable."
            ) from None

    def receipt(self, call_id):
        with self.db.read() as connection:
            row = connection.execute(
                "SELECT task_id FROM guarded_tool_calls WHERE call_id=?", (call_id,)
            ).fetchone()
            return next(item for item in list_calls(connection, row["task_id"])
                        if item["call_id"] == call_id)

    @staticmethod
    def _event(connection, call_id, kind, details=None):
        connection.execute(
            "INSERT INTO guarded_tool_events(call_id,kind,details_json,created_at) "
            "VALUES (?,?,?,?)",
            (call_id, kind, json.dumps(details or {}), _utc_now()),
        )

    def _finish(self, call_id, status, error=None, topic_id=None):
        with self.db.transaction() as connection:
            connection.execute(
                "UPDATE guarded_tool_calls SET status=?,error_code=?,topic_id=?,ended_at=? "
                "WHERE call_id=?",
                (status, error, topic_id, _utc_now(), call_id),
            )
            self._event(connection, call_id, status, {
                "error_code": error, "topic_id": topic_id,
            })
        return self.receipt(call_id)

    def _call(self, client, call_id, name, arguments):
        with self.db.transaction() as connection:
            self._event(connection, call_id, "tool_started", {
                "tool": name, "arguments_type": "object",
                "item_type": "object" if "item" in arguments else None,
            })
        result = client.call(name, arguments)
        with self.db.transaction() as connection:
            self._event(connection, call_id, "tool_returned", {"tool": name})
        return result

    @staticmethod
    def _topics(body):
        if body.get("status") != "success" or body.get("allowed") is False:
            raise UpstreamError("READ_NOT_SUCCESSFUL")
        data = body.get("data")
        rows = data.get("topicLibrary") if isinstance(data, dict) else None
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise UpstreamError("INVALID_TOPIC_WORKSPACE")
        return rows

    @staticmethod
    def _matching(rows, item):
        same_title = [row for row in rows if row.get("topicTitle", "").strip()
                      == item["topicTitle"]]
        if not same_title:
            return None
        if len(same_title) != 1:
            raise UpstreamError("AMBIGUOUS_EXISTING_TITLE")
        row = same_title[0]
        # region debug-point A:readback-normalization
        import os
        import urllib.request
        debug_url = os.environ.get("DOUYIN_DEBUG_URL", "")
        if debug_url.startswith("http://127.0.0.1:"):
            try:
                urllib.request.urlopen(urllib.request.Request(
                    debug_url, data=json.dumps({
                        "sessionId": "topic-mcp-schema",
                        "runId": os.environ.get("DOUYIN_DEBUG_RUN", "normalization-pre"),
                        "hypothesisId": "A", "msg": "[DEBUG] readback field comparison",
                        "data": {"mismatch_fields": [k for k, v in item.items() if row.get(k) != v]},
                    }).encode(), headers={"Content-Type": "application/json"},
                ), timeout=0.5).close()
            except Exception:
                pass
        # endregion
        if not row.get("id") or any(row.get(k) != v for k, v in item.items()):
            raise UpstreamError("EXISTING_TOPIC_CONTENT_MISMATCH")
        return row["id"]

    @staticmethod
    def _prepare(request, *, legacy=False):
        allowed = {"task_id", "request_id", "recovery_for", "reusable"} | FIELDS.keys()
        if not isinstance(request, dict) or set(request) - allowed:
            raise GovernanceError("INVALID_ARGUMENTS", "Only flat topic fields are supported.")
        for key in ("task_id", "request_id", "topic_title", "topic_content"):
            if not isinstance(request.get(key), str) or not request[key].strip():
                raise GovernanceError("INVALID_ARGUMENTS", f"{key} must be a nonempty string.")
        if any(not isinstance(request[k], str) or len(request[k]) > 30000 for k in FIELDS if k in request):
            raise GovernanceError("INVALID_ARGUMENTS", "Topic fields must be bounded strings.")
        if "reusable" in request and not isinstance(request["reusable"], bool):
            raise GovernanceError("INVALID_ARGUMENTS", "reusable must be boolean.")
        item = {target: request[source].strip() for source, target in FIELDS.items()
                if source in request}
        item["topicPlatform"] = "抖音"
        if "reusable" in request:
            item["reusable"] = request["reusable"]
        normalizations = []
        if "contentFormat" in item and item["contentFormat"] not in ("视频", "图文", "长文章"):
            if not legacy:
                raise GovernanceError(
                    "INVALID_CONTENT_FORMAT",
                    "content_format must be 视频, 图文 or 长文章; use presentation_format for creative style.",
                )
            normalizations.append({
                "field": "contentFormat", "submitted": item["contentFormat"],
                "stored": "视频", "rule": "backend_content_format_enum",
            })
            item["contentFormat"] = "视频"
        if not request.get("reusable", False) and "reuseCycle" in item:
            normalizations.append({
                "field": "reuseCycle", "submitted": item["reuseCycle"],
                "stored": None, "rule": "non_reusable_has_no_cycle",
            })
            item["reuseCycle"] = None
        return item, normalizations

    def save(self, request):
        if isinstance(request, dict) and all(
            isinstance(request.get(key), str) for key in ("task_id", "request_id")
        ):
            with self.db.read() as connection:
                previous = connection.execute(
                    "SELECT call_id,request_hash FROM guarded_tool_calls "
                    "WHERE task_id=? AND request_id=?",
                    (request["task_id"], request["request_id"]),
                ).fetchone()
            if previous:
                if previous["request_hash"] != digest(request):
                    raise GovernanceError("IDEMPOTENCY_CONFLICT", "Same request ID has different input.")
                return self.receipt(previous["call_id"])
        item, normalizations = self._prepare(request)
        task_id, request_id = request["task_id"], request["request_id"]
        fingerprint = digest(request)
        call_id = "guard_" + uuid.uuid4().hex
        replay_id = None
        with self.db.transaction() as connection:
            task = connection.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if not task:
                raise GovernanceError("TASK_NOT_FOUND", "Create a business task first.")
            previous = connection.execute(
                "SELECT * FROM guarded_tool_calls WHERE task_id=? AND request_id=?",
                (task_id, request_id),
            ).fetchone()
            if previous:
                if previous["request_hash"] != fingerprint:
                    raise GovernanceError("IDEMPOTENCY_CONFLICT", "Same request ID has different input.")
                replay_id = previous["call_id"]
            else:
                if task["status"] not in ("ready", "running") or task["authority"] != "local":
                    raise GovernanceError("TASK_NOT_RUNNABLE", "Task is not runnable locally.")
                recovery = request.get("recovery_for")
                if recovery is not None:
                    old = connection.execute(
                        "SELECT * FROM guarded_tool_calls WHERE call_id=? AND task_id=?",
                        (recovery, task_id),
                    ).fetchone()
                    if not old or old["status"] != "failed":
                        raise GovernanceError("INVALID_RECOVERY", "Only a definite failure may be retried.")
                try:
                    connection.execute(
                        "INSERT INTO guarded_tool_calls "
                        "(call_id,task_id,request_id,request_hash,content_key,recovery_for,"
                        "status,tool_name,started_at) VALUES (?,?,?,?,?,?,'checking',?,?)",
                        (call_id, task_id, request_id, fingerprint,
                         digest([task["brand_id"], item["topicTitle"]]), recovery, CREATE, _utc_now()),
                    )
                except sqlite3.IntegrityError:
                    raise GovernanceError(
                        "TOPIC_RESERVED", "Topic already has a completed, active or uncertain call; inspect it first."
                    ) from None
                self._event(connection, call_id, "accepted", {"normalizations": normalizations})
        if replay_id:
            return self.receipt(replay_id)
        sent = False
        try:
            client = self._client(task["brand_id"])
            client.initialize()
            discovered = client.rpc("tools/list", {})
            schemas = {tool["name"]: tool.get("inputSchema", {})
                       for tool in discovered.get("tools", []) if isinstance(tool, dict)}
            schema = schemas.get(CREATE, {})
            item_schema = schema.get("properties", {}).get("item", {})
            if (schema.get("type") != "object" or schema.get("required") != ["item"]
                or item_schema.get("type") != "object"
                or item_schema.get("additionalProperties") is not True
                or item_schema.get("required")
                or READ not in schemas or "get_current_brand_context" not in schemas):
                raise UpstreamError("UPSTREAM_SCHEMA_CHANGED")
            context = self._call(client, call_id, "get_current_brand_context", {})
            if (context.get("status") != "success"
                or context.get("data", {}).get("brand", {}).get("id") != task["brand_id"]):
                raise UpstreamError("UPSTREAM_BRAND_MISMATCH")
            before = self._topics(self._call(client, call_id, READ, {}))
            existing = self._matching(before, item)
            if existing:
                return self._finish(call_id, "existing", topic_id=existing)
            with self.db.transaction() as connection:
                current = connection.execute("SELECT status FROM tasks WHERE task_id=?", (task_id,)).fetchone()
                if current["status"] not in ("ready", "running"):
                    raise GovernanceError("TASK_NOT_RUNNABLE", "Task paused before dispatch.")
                connection.execute("UPDATE guarded_tool_calls SET status='sending' WHERE call_id=?", (call_id,))
                self._event(connection, call_id, "dispatching")
            # From this point, interruption may leave an upstream write committed.
            sent = True
            reply = self._call(client, call_id, CREATE, {
                "item": {key: value for key, value in item.items() if value is not None}
            })
            if reply.get("status") != "success" or reply.get("allowed") is False:
                return self._finish(call_id, "unknown", "WRITE_NOT_CONFIRMED")
            created_id = self._matching(self._topics(reply), item)
            if not created_id:
                return self._finish(call_id, "unknown", "MISSING_CREATED_ID")
            after = self._topics(self._call(client, call_id, READ, {}))
            verified_id = self._matching(after, item)
            if verified_id != created_id:
                return self._finish(call_id, "unknown", "READBACK_MISMATCH", created_id)
            return self._finish(call_id, "verified", topic_id=created_id)
        except (GovernanceError, UpstreamError) as error:
            code = error.code if isinstance(error, GovernanceError) else str(error)
            return self._finish(call_id, "unknown" if sent else "failed", code)
        except Exception:
            return self._finish(call_id, "unknown" if sent else "failed", "GATEWAY_INTERNAL_ERROR")

    def verify(self, request):
        """Reconcile an uncertain call by ID; never dispatch a write."""
        required = {"call_id", "topic_id", "original_request_json"}
        if (not isinstance(request, dict) or set(request) != required
            or any(not isinstance(request[k], str) or not request[k].strip() for k in required)
            or len(request["original_request_json"]) > 300000):
            raise GovernanceError("INVALID_ARGUMENTS", "Provide call_id, topic_id and original_request_json.")
        try:
            original = json.loads(request["original_request_json"])
        except ValueError:
            raise GovernanceError("INVALID_ARGUMENTS", "Original request must be valid JSON.") from None
        call_id = request["call_id"]
        with self.db.read() as connection:
            row = connection.execute(
                "SELECT c.*,t.brand_id,t.authority FROM guarded_tool_calls c "
                "JOIN tasks t ON t.task_id=c.task_id WHERE c.call_id=?", (call_id,),
            ).fetchone()
        if not row:
            raise GovernanceError("CALL_NOT_FOUND", "Guarded call not found.")
        if row["request_hash"] != digest(original):
            raise GovernanceError("ORIGINAL_REQUEST_MISMATCH", "Original request hash does not match.")
        if row["authority"] != "local":
            raise GovernanceError("AUTHORITY_MISMATCH", "Only local calls may be reconciled.")
        if row["status"] in ("verified", "existing"):
            if request["topic_id"] != row["topic_id"]:
                raise GovernanceError("TOPIC_ID_MISMATCH", "Call was verified against a different topic.")
            return self.receipt(call_id)
        if row["status"] != "unknown":
            raise GovernanceError("CALL_NOT_UNCERTAIN", "Only a finished unknown call can be reconciled.")
        item, normalizations = self._prepare(original, legacy=True)
        with self.db.transaction() as connection:
            self._event(connection, call_id, "recheck_started", {
                "topic_id": request["topic_id"], "normalizations": normalizations,
                "basis": "original_request_hash_and_backend_normalization",
            })
        try:
            client = self._client(row["brand_id"])
            client.initialize()
            # Only the two fixed read tools are reachable on this path.
            context = self._call(client, call_id, "get_current_brand_context", {})
            if (context.get("status") != "success"
                or context.get("data", {}).get("brand", {}).get("id") != row["brand_id"]):
                raise UpstreamError("UPSTREAM_BRAND_MISMATCH")
            topics = self._topics(self._call(client, call_id, READ, {}))
            selected = [topic for topic in topics if topic.get("id") == request["topic_id"]]
            if len(selected) != 1 or self._matching(selected, item) != request["topic_id"]:
                raise UpstreamError("READBACK_ID_OR_CONTENT_MISMATCH")
        except (GovernanceError, UpstreamError) as exc:
            code = exc.code if isinstance(exc, GovernanceError) else str(exc)
            with self.db.transaction() as connection:
                self._event(connection, call_id, "recheck_failed", {"error_code": code})
            return self.receipt(call_id)
        except Exception:
            with self.db.transaction() as connection:
                self._event(connection, call_id, "recheck_failed", {"error_code": "RECHECK_INTERNAL_ERROR"})
            return self.receipt(call_id)
        with self.db.transaction() as connection:
            changed = connection.execute(
                "UPDATE guarded_tool_calls SET status='verified',topic_id=?,error_code=NULL "
                "WHERE call_id=? AND status='unknown'", (request["topic_id"], call_id),
            ).rowcount
            if changed:
                self._event(connection, call_id, "recheck_verified", {
                    "topic_id": request["topic_id"], "normalizations": normalizations,
                    "original_outcome": "unknown",
                })
        return self.receipt(call_id)
