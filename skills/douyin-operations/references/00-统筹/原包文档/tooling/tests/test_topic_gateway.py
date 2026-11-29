from __future__ import annotations

import json
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from tooling.governance.service import GovernanceError, GovernanceService
from tooling.mcp_http import McpHttp, UpstreamError
from tooling.mcp_server import call_tool
from tooling.topic_gateway import CREATE, READ, TopicGateway, digest


class FakeMcp(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        message = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        state = self.server.state
        state["rpc"].append(message)
        method = message["method"]
        if method == "notifications/initialized":
            self.send_response(202)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        response = {"jsonrpc": "2.0", "id": message["id"]}
        if method == "initialize":
            response["result"] = {"protocolVersion": "2025-03-26"}
        elif method == "tools/list":
            response["result"] = {"tools": [
                {"name": CREATE, "inputSchema": {
                    "type": "array" if state["mode"] == "schema_changed" else "object",
                    "required": ["item"], "properties": {
                        "item": {"type": "object", "additionalProperties": True}
                    },
                }},
                {"name": READ}, {"name": "get_current_brand_context"},
            ]}
        else:
            params = message["params"]
            name, args = params["name"], params["arguments"]
            if name == "get_current_brand_context":
                body = {"status": "success", "data": {"brand": {"id": state["brand"]}}}
            elif name == READ:
                state["reads"] += 1
                rows = state["rows"] if state["mode"] != "missing_readback" else []
                body = {"status": "success", "data": {"topicLibrary": rows}}
            elif name == CREATE:
                if not isinstance(args, dict) or not isinstance(args.get("item"), dict):
                    response["error"] = {"code": -32602, "message": "root: must be object"}
                    body = None
                else:
                    callback = state.get("before_create")
                    if callback:
                        callback()
                    state["creates"] += 1
                    row = {"id": "topic-fixture", **args["item"]}
                    state["rows"].append(row)
                    if state["mode"] == "lost_reply":
                        self.send_response(503)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    body = {"status": "success", "data": {"topicLibrary": state["rows"]}}
            else:
                response["error"] = {"code": -32601, "message": "unknown"}
                body = None
            if body is not None:
                response["result"] = {"content": [{"type": "text", "text": json.dumps(body)}]}
        raw = json.dumps(response).encode()
        if state["mode"] == "sse":
            raw = b"event: message\ndata: " + raw + b"\n\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream" if state["mode"] == "sse" else "application/json")
        self.send_header("Mcp-Session-Id", "fixture-session")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class TopicGatewayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.service = GovernanceService(
            data_root=self.root / "data", workspace_root=self.root / "workspace"
        )
        self.task = self.service.create_task({
            "schema_version": "1.0.0", "command_id": "task", "idempotency_key": "task",
            "brand_id": "fixture-brand", "goal": "Save one fixture topic",
            "scope_end": "Read-back verified fixture", "route_hint": "bounded_ad_hoc",
            "source_refs": [],
        })
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeMcp)
        self.state = self.server.state = {
            "rpc": [], "rows": [], "reads": 0, "creates": 0,
            "brand": "fixture-brand", "mode": "json",
        }
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/mcp"
        config_path = self.root / "mcp.json"
        config_path.write_text(json.dumps({"mcpServers": {"fixture": {
            "url": self.url, "type": "streamableHttp",
            "headers": {"x-brand-id": "fixture-brand", "Authorization": "Bearer local-fixture-only"},
        }}}))
        self.config = {
            "enabled": True, "brand_id": "fixture-brand", "expected_url": self.url,
            "mcp_config_path": str(config_path), "server_name": "fixture",
        }
        (self.service.database.data_root / "topic-gateway.json").write_text(json.dumps(self.config))
        self.gateway = TopicGateway(self.service)
        self.request = {
            "task_id": self.task["task_id"], "request_id": "save-fixture-once",
            "topic_title": "Fixture title", "topic_content": "Fixture content",
        }

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tmp.cleanup()

    def test_pre_array_rejected_post_flat_request_verified_and_durable_start(self):
        client = McpHttp(self.url, {})
        client.initialize()
        with self.assertRaises(UpstreamError):
            client.call(CREATE, [{"topicTitle": "old-invalid-array"}])
        self.assertEqual(self.state["creates"], 0)
        def before():
            calls = self.service.get_task(self.task["task_id"])["tool_calls"]
            self.assertEqual(calls[0]["status"], "sending")
            self.assertEqual(calls[0]["events"][-1]["kind"], "tool_started")
            self.assertEqual(calls[0]["events"][-1]["details"]["tool"], CREATE)
        self.state["before_create"] = before
        response = call_tool("ops_topic_save", self.request, self.service)
        self.assertFalse(response["isError"])
        result = json.loads(response["content"][0]["text"])
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["source_level"], "gateway_observed")
        self.assertEqual(self.state["creates"], 1)
        self.assertEqual(self.service.get_task(self.task["task_id"])["execution_traces"], [])
        self.assertEqual(self.service.execution_overview(), [])

    def test_same_id_replayed_without_network_and_conflicts_rejected(self):
        first = self.gateway.save(self.request)
        count = len(self.state["rpc"])
        self.assertEqual(self.gateway.save(self.request), first)
        self.assertEqual(len(self.state["rpc"]), count)
        with self.assertRaises(GovernanceError):
            self.gateway.save({**self.request, "topic_content": "different"})
        with self.assertRaises(GovernanceError):
            self.gateway.save({**self.request, "request_id": "new-id"})
        self.assertEqual(self.state["creates"], 1)

    def test_timeout_after_commit_unknown_blocks_new_ids(self):
        self.state["mode"] = "lost_reply"
        result = self.gateway.save(self.request)
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(self.state["creates"], 1)
        self.assertEqual(self.gateway.save(self.request)["status"], "unknown")
        with self.assertRaises(GovernanceError):
            self.gateway.save({**self.request, "request_id": "unsafe-retry"})
        self.assertEqual(self.state["creates"], 1)
        self.assertNotIn("local-fixture-only", json.dumps(result))

    def test_missing_readback_is_not_success(self):
        self.state["mode"] = "missing_readback"
        self.assertEqual(self.gateway.save(self.request)["status"], "unknown")

    def test_cross_brand_blocked_before_write(self):
        self.state["brand"] = "other-brand"
        result = self.gateway.save(self.request)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_code"], "UPSTREAM_BRAND_MISMATCH")
        self.assertEqual(self.state["creates"], 0)

    def test_existing_exact_topic_skips_create(self):
        self.state["rows"] = [{
            "id": "existing", "topicTitle": "Fixture title",
            "topicContent": "Fixture content", "topicPlatform": "抖音",
        }]
        result = self.gateway.save(self.request)
        self.assertEqual(result["status"], "existing")
        self.assertEqual(self.state["creates"], 0)

    def test_existing_conflicting_title_does_not_write(self):
        self.state["rows"] = [{"id": "old", "topicTitle": "Fixture title", "topicContent": "different"}]
        self.assertEqual(self.gateway.save(self.request)["status"], "failed")
        self.assertEqual(self.state["creates"], 0)

    def test_pre_send_failure_can_have_explicit_recovery(self):
        self.state["brand"] = "wrong"
        first = self.gateway.save(self.request)
        self.state["brand"] = "fixture-brand"
        second = self.gateway.save({
            **self.request, "request_id": "fixed-brand", "recovery_for": first["call_id"],
        })
        self.assertEqual(second["status"], "verified")
        self.assertEqual(second["recovery_for"], first["call_id"])

    def test_array_nested_payload_and_invalid_fields_rejected(self):
        for request in ([], {"item": {}}, {**self.request, "reusable": "false"},
                        {**self.request, "topic_title": ["title"]}):
            with self.assertRaises(GovernanceError):
                self.gateway.save(request)
        self.assertEqual(self.state["creates"], 0)

    def test_concurrent_same_request_sends_at_most_once(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(lambda _: self.gateway.save(self.request), range(4)))
        self.assertEqual(len({row["call_id"] for row in rows}), 1)
        self.assertEqual(self.state["creates"], 1)

    def test_sse_transport_and_append_only_events(self):
        self.state["mode"] = "sse"
        self.assertEqual(self.gateway.save(self.request)["status"], "verified")
        with self.assertRaises(sqlite3.IntegrityError):
            with self.service.database.transaction() as connection:
                connection.execute("DELETE FROM guarded_tool_events")

    def test_closed_or_missing_task_and_disabled_config(self):
        with self.assertRaises(GovernanceError):
            self.gateway.save({**self.request, "task_id": "missing"})
        with self.service.database.transaction() as connection:
            connection.execute("UPDATE tasks SET status='paused' WHERE task_id=?", (self.task["task_id"],))
        with self.assertRaises(GovernanceError):
            self.gateway.save(self.request)
        with self.service.database.transaction() as connection:
            connection.execute("UPDATE tasks SET status='ready' WHERE task_id=?", (self.task["task_id"],))
        disabled = TopicGateway(self.service, config={**self.config, "enabled": False})
        self.assertEqual(disabled.save(self.request)["status"], "failed")
        self.assertEqual(len(self.state["rpc"]), 0)

    def test_mcp_array_args_never_reach_gateway(self):
        result = call_tool("ops_topic_save", [], self.service)
        self.assertTrue(result["isError"])
        self.assertEqual(self.state["creates"], 0)

    def test_schema_drift_is_an_error_before_any_write(self):
        self.state["mode"] = "schema_changed"
        result = call_tool("ops_topic_save", self.request, self.service)
        self.assertTrue(result["isError"])
        body = json.loads(result["content"][0]["text"])
        self.assertEqual(body["status"], "failed")
        self.assertEqual(body["error_code"], "UPSTREAM_SCHEMA_CHANGED")
        self.assertEqual(self.state["creates"], 0)

    def test_invalid_content_format_rejected_without_write(self):
        with self.assertRaises(GovernanceError) as caught:
            self.gateway.save({**self.request, "content_format": "剧情短片型"})
        self.assertEqual(caught.exception.code, "INVALID_CONTENT_FORMAT")
        self.assertEqual(self.state["creates"], 0)

    def test_non_reusable_cycle_normalized_before_sending(self):
        result = self.gateway.save({
            **self.request, "content_format": "视频", "reusable": False, "reuse_cycle": "单次",
        })
        self.assertEqual(result["status"], "verified")
        self.assertNotIn("reuseCycle", self.state["rows"][0])
        self.assertEqual(result["events"][0]["details"]["normalizations"][0]["field"], "reuseCycle")

    def test_reusable_cycle_is_not_discarded(self):
        result = self.gateway.save({
            **self.request, "reusable": True, "reuse_cycle": "14天",
        })
        self.assertEqual(result["status"], "verified")
        self.assertEqual(self.state["rows"][0]["reuseCycle"], "14天")

    def seed_legacy_unknown(self):
        self.state["mode"] = "lost_reply"
        canonical = {
            **self.request, "content_format": "视频", "reusable": False, "reuse_cycle": "单次",
        }
        result = self.gateway.save(canonical)
        original = {**canonical, "content_format": "剧情短片型"}
        # Simulate a persisted request from the previous gateway version.
        with self.service.database.transaction() as connection:
            connection.execute("UPDATE guarded_tool_calls SET request_hash=? WHERE call_id=?",
                               (digest(original), result["call_id"]))
        self.state["mode"] = "json"
        return result, original, {
            "call_id": result["call_id"], "topic_id": "topic-fixture",
            "original_request_json": json.dumps(original, ensure_ascii=False),
        }

    def test_legacy_recheck_preserves_timing_history_and_never_writes(self):
        before, original, request = self.seed_legacy_unknown()
        result = self.gateway.verify(request)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["topic_id"], "topic-fixture")
        self.assertEqual(result["ended_at"], before["ended_at"])
        self.assertEqual(result["events"][:len(before["events"])], before["events"])
        self.assertEqual(result["events"][-1]["kind"], "recheck_verified")
        self.assertEqual(self.state["creates"], 1)
        self.assertEqual(self.gateway.save(original)["status"], "verified")
        self.assertEqual(self.gateway.verify(request)["status"], "verified")
        self.assertEqual(self.state["creates"], 1)

    def test_recheck_wrong_original_or_topic_cannot_verify(self):
        before, original, request = self.seed_legacy_unknown()
        with self.assertRaises(GovernanceError):
            self.gateway.verify({
                **request, "original_request_json": json.dumps({**original, "topic_content": "forged"}),
            })
        result = self.gateway.verify({**request, "topic_id": "wrong"})
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(self.state["creates"], 1)
        self.assertEqual(result["events"][-1]["kind"], "recheck_failed")

    def test_recheck_genuine_content_difference_remains_unknown(self):
        before, original, request = self.seed_legacy_unknown()
        self.state["rows"][0]["topicContent"] = "different business content"
        self.assertEqual(self.gateway.verify(request)["status"], "unknown")
        self.assertEqual(self.state["creates"], 1)

    def test_recheck_brand_and_active_call_are_protected(self):
        before, original, request = self.seed_legacy_unknown()
        self.state["brand"] = "other-brand"
        self.assertEqual(self.gateway.verify(request)["status"], "unknown")
        with self.service.database.transaction() as connection:
            connection.execute("UPDATE guarded_tool_calls SET status='sending' WHERE call_id=?",
                               (before["call_id"],))
        with self.assertRaises(GovernanceError):
            self.gateway.verify(request)
        self.assertEqual(self.state["creates"], 1)


if __name__ == "__main__":
    unittest.main()
