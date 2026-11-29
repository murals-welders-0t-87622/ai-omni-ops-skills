from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tooling.governance.database import PACKAGE_ROOT
from tooling.governance.service import GovernanceService
from tooling.mcp_server import MCP_CLIENT_ID, TOOLS, call_tool


class GovernanceMcpServerTests(unittest.TestCase):
    def test_mcp_version_tools_create_validate_and_record_unverified_usage(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            service = GovernanceService(
                data_root=root / "data",
                workspace_root=root / "workspace",
                package_root=PACKAGE_ROOT,
            )
            task = service.create_task(
                {
                    "schema_version": "1.0.0",
                    "command_id": "task-for-version",
                    "idempotency_key": "task-for-version",
                    "brand_id": "mcp-version-test",
                    "goal": "Exercise version governance through MCP tools.",
                    "scope_end": "An isolated version usage record.",
                    "route_hint": "bounded_ad_hoc",
                    "source_refs": [],
                }
            )
            candidate_response = call_tool(
                "ops_release_create_candidate",
                {
                    "command_id": "candidate-via-mcp",
                    "idempotency_key": "candidate-via-mcp",
                    "version": "99.0.0",
                    "contract_version": "handoff-contract/1.0.0",
                    "policy_version": "gate-policy/1.0.0",
                    "validation_refs": ["isolated MCP integration test"],
                    "compatibility": {
                        "previous_release_id": None,
                        "level": "MAJOR",
                        "migration_required": False,
                        "reason": "Isolated adapter verification.",
                    },
                },
                service,
            )
            candidate = json.loads(candidate_response["content"][0]["text"])
            release_id = candidate["release_id"]
            self.assertEqual(candidate["status"], "candidate")
            self.assertEqual(candidate["recorded_via"], MCP_CLIENT_ID)
            self.assertEqual(
                candidate["evidence_level"], "workbuddy_tool_reported"
            )

            validation_response = call_tool(
                "ops_release_validate", {"release_id": release_id}, service
            )
            validation = json.loads(
                validation_response["content"][0]["text"]
            )
            self.assertTrue(validation["valid"])

            usage_response = call_tool(
                "ops_version_usage_record",
                {
                    "schema_version": "1.0.0",
                    "command_id": "usage-start-via-mcp",
                    "idempotency_key": "usage-start-via-mcp",
                    "task_id": task["task_id"],
                    "release_id": release_id,
                    "client_id": "model-supplied-client",
                    "phase": "start",
                    "desired_manifest_hash": candidate["manifest_hash"],
                    "installed": {"state": "unverified", "evidence_refs": []},
                    "loaded": {"state": "unverified", "evidence_refs": []},
                    "drift": False,
                },
                service,
            )
            usage = json.loads(usage_response["content"][0]["text"])
            self.assertEqual(usage["recorded_via"], MCP_CLIENT_ID)
            self.assertEqual(usage["evidence_level"], "workbuddy_tool_reported")
            with service.database.read() as connection:
                row = connection.execute(
                    "SELECT evidence_json, installed_status, loaded_status "
                    "FROM version_usages WHERE usage_id = ?",
                    (usage["usage_id"],),
                ).fetchone()
            self.assertEqual(
                json.loads(row["evidence_json"])["client_id"], MCP_CLIENT_ID
            )
            self.assertEqual(row["installed_status"], "unverified")
            self.assertEqual(row["loaded_status"], "unverified")

    def test_stdio_protocol_connects_to_shared_governance_store(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            environment = os.environ.copy()
            environment["DOUYIN_GOVERNANCE_HOME"] = str(root / "data")
            environment["DOUYIN_WORKSPACE_ROOT"] = str(root / "workspace")
            environment["PYTHONPATH"] = str(PACKAGE_ROOT)

            requests = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "test-client", "version": "1"},
                    },
                },
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "ops_task_create",
                        "arguments": {
                            "schema_version": "1.0.0",
                            "command_id": "mcp-create-task",
                            "idempotency_key": "mcp-create-task",
                            "brand_id": "mcp-test-brand",
                            "goal": "Verify WorkBuddy connector task creation.",
                            "scope_end": "An MCP-created task in the shared local ledger.",
                            "route_hint": "bounded_ad_hoc",
                            "source_refs": [],
                        },
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "ops_task_create",
                        "arguments": {
                            "schema_version": "1.0.0",
                            "command_id": "mcp-create-task",
                            "idempotency_key": "mcp-create-task",
                            "brand_id": "mcp-test-brand",
                            "goal": "Verify WorkBuddy connector task creation.",
                            "scope_end": "An MCP-created task in the shared local ledger.",
                            "route_hint": "bounded_ad_hoc",
                            "source_refs": [],
                        },
                    },
                },
            ]
            completed = subprocess.run(
                [sys.executable, "-m", "tooling.mcp_server"],
                cwd=PACKAGE_ROOT,
                env=environment,
                input="".join(json.dumps(item) + "\n" for item in requests),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            responses = [json.loads(line) for line in completed.stdout.splitlines()]
            self.assertEqual([response["id"] for response in responses], [1, 2, 3, 4])
            self.assertEqual(
                responses[0]["result"]["protocolVersion"], "2025-03-26"
            )
            self.assertEqual(
                responses[0]["result"]["serverInfo"]["name"],
                "douyin-ops-governance",
            )

            listed_tools = responses[1]["result"]["tools"]
            self.assertEqual(
                {tool["name"] for tool in listed_tools},
                {tool["name"] for tool in TOOLS},
            )
            self.assertEqual(responses[2]["result"]["isError"], False)
            created = json.loads(responses[2]["result"]["content"][0]["text"])
            task_id = created["task_id"]
            self.assertEqual(created["route_id"], "bounded_ad_hoc")
            self.assertEqual(created["status"], "ready")
            self.assertEqual(created["recorded_via"], "workbuddy-mcp-stdio")
            self.assertEqual(created["evidence_level"], "workbuddy_tool_reported")
            repeated = json.loads(responses[3]["result"]["content"][0]["text"])
            self.assertEqual(repeated["task_id"], task_id)

            stale_revision = subprocess.run(
                [sys.executable, "-m", "tooling.mcp_server"],
                cwd=PACKAGE_ROOT,
                env=environment,
                input=json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 5,
                        "method": "tools/call",
                        "params": {
                            "name": "ops_task_command",
                            "arguments": {
                                "schema_version": "1.0.0",
                                "command_id": "mcp-stale-pause",
                                "idempotency_key": "mcp-stale-pause",
                                "task_id": task_id,
                                "expected_revision": 999,
                                "action": "pause",
                                "payload": {"reason": "stale revision check"},
                            },
                        },
                    }
                )
                + "\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )
            self.assertEqual(stale_revision.returncode, 0, stale_revision.stderr)
            stale_error = json.loads(
                json.loads(stale_revision.stdout)["result"]["content"][0]["text"]
            )["error"]
            self.assertEqual(stale_error["code"], "REVISION_CONFLICT")

            readback = subprocess.run(
                [sys.executable, "-m", "tooling.mcp_server"],
                cwd=PACKAGE_ROOT,
                env=environment,
                input=json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 6,
                        "method": "tools/call",
                        "params": {
                            "name": "ops_task_context",
                            "arguments": {"task_id": task_id},
                        },
                    }
                )
                + "\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )
            self.assertEqual(readback.returncode, 0, readback.stderr)
            context_response = json.loads(readback.stdout)
            context = json.loads(
                context_response["result"]["content"][0]["text"]
            )
            self.assertEqual(context["task_id"], task_id)
            self.assertEqual(context["authority"], "local")
            self.assertEqual(context["current_stage"]["stage_key"], "clarify")
            service = GovernanceService(
                data_root=root / "data",
                workspace_root=root / "workspace",
                package_root=PACKAGE_ROOT,
            )
            with service.database.read() as connection:
                event = connection.execute(
                    "SELECT command_id FROM domain_events WHERE task_id = ?",
                    (task_id,),
                ).fetchone()
            self.assertEqual(event["command_id"], "workbuddy-mcp:mcp-create-task")

    def test_invalid_governance_tool_call_is_reported_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            environment = os.environ.copy()
            environment["DOUYIN_GOVERNANCE_HOME"] = str(root / "data")
            environment["DOUYIN_WORKSPACE_ROOT"] = str(root / "workspace")
            environment["PYTHONPATH"] = str(PACKAGE_ROOT)
            request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "ops_task_context",
                    "arguments": {"task_id": "missing-task"},
                },
            }

            completed = subprocess.run(
                [sys.executable, "-m", "tooling.mcp_server"],
                cwd=PACKAGE_ROOT,
                env=environment,
                input=json.dumps(request) + "\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            response = json.loads(completed.stdout)
            self.assertTrue(response["result"]["isError"])
            error = json.loads(response["result"]["content"][0]["text"])["error"]
            self.assertEqual(error["code"], "TASK_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
