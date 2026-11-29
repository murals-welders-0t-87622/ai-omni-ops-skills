from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import sqlite3
import tempfile
import unittest
from pathlib import Path

from tooling.governance.database import Database, PACKAGE_ROOT
from tooling.governance.service import GovernanceError, GovernanceService
from tooling.mcp_server import call_tool


class ExecutionTraceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.service = GovernanceService(
            data_root=self.root / "data",
            workspace_root=self.root / "workspace",
            package_root=PACKAGE_ROOT,
        )
        self.task = self.service.create_task({
            "schema_version": "1.0.0",
            "command_id": "create-execution-test",
            "idempotency_key": "create-execution-test",
            "brand_id": "execution-test",
            "goal": "Track expert and skill attempts.",
            "scope_end": "A reported recovery chain.",
            "route_hint": "bounded_ad_hoc",
            "source_refs": [],
        })

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def event(
        self, invocation: str, event_type: str, *,
        subject_kind: str = "expert", subject_id: str = "douyin-strategy-expert",
        **overrides: object,
    ) -> dict:
        request = {
            "schema_version": "1.0.0",
            "command_id": f"{invocation}-{event_type}",
            "idempotency_key": f"{invocation}-{event_type}",
            "task_id": self.task["task_id"],
            "invocation_id": invocation,
            "subject_kind": subject_kind,
            "subject_id": subject_id,
            "event_type": event_type,
            "attempt_no": 1,
            "stage_run_id": None,
            "parent_invocation_id": None,
            "recovery_for_invocation_id": None,
            "recovery_method": None,
            "error_code": "FILE_MISSING" if event_type == "failed" else None,
            "error_message": "Missing input photo." if event_type == "failed" else None,
            "evidence_refs": ["workbuddy:tool:read-1"],
        }
        request.update(overrides)
        return request

    def test_failure_recovery_and_aggregate_keep_provenance(self) -> None:
        task_id = self.task["task_id"]
        started = self.event("expert-1", "started")
        receipt = self.service.record_execution_event(
            started, source_level="workbuddy_tool_reported"
        )
        self.assertEqual(receipt, self.service.record_execution_event(
            started, source_level="workbuddy_tool_reported"
        ))
        self.service.record_execution_event(self.event(
            "read-1", "started", subject_kind="skill", subject_id="asset-reader",
            parent_invocation_id="expert-1",
        ), source_level="workbuddy_tool_reported")
        self.service.record_execution_event(self.event(
            "read-1", "failed", subject_kind="skill", subject_id="asset-reader",
            parent_invocation_id="expert-1",
        ), source_level="workbuddy_tool_reported")
        recovery = dict(
            subject_kind="skill", subject_id="asset-fallback",
            parent_invocation_id="expert-1", recovery_for_invocation_id="read-1",
            recovery_method="Request verified source assets from the user.",
            attempt_no=2,
        )
        self.service.record_execution_event(
            self.event("retry-1", "started", **recovery),
            source_level="workbuddy_tool_reported",
        )
        self.service.record_execution_event(
            self.event("retry-1", "succeeded", **recovery),
            source_level="workbuddy_tool_reported",
        )
        self.service.record_execution_event(
            self.event("expert-1", "succeeded"),
            source_level="workbuddy_tool_reported",
        )
        traces = self.service.get_task(task_id)["execution_traces"]
        self.assertEqual(len(traces), 3)
        self.assertEqual(traces[1]["status"], "failed")
        self.assertEqual(traces[1]["recovered_by"][0]["method"], recovery["recovery_method"])
        self.assertEqual(traces[1]["recovered_by"][0]["status"], "succeeded")
        self.assertEqual(traces[0]["source_level"], "workbuddy_tool_reported")
        self.assertEqual(self.service.task_context(task_id)["execution_traces"], traces)
        overview = {item["subject_id"]: item for item in self.service.execution_overview()}
        self.assertEqual(overview["asset-reader"]["failed"], 1)
        self.assertEqual(overview["asset-reader"]["recovered"], 1)
        self.assertEqual(overview["asset-fallback"]["succeeded"], 1)
        self.assertEqual(overview["douyin-strategy-expert"]["succeeded"], 1)
        self.assertEqual(self.service.get_task(task_id)["revision"], 1)
        with self.service.database.transaction() as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "UPDATE execution_events SET subject_id = 'other' WHERE task_id = ?",
                    (task_id,),
                )

    def test_rejects_false_success_duplicate_outcome_and_cross_task_recovery(self) -> None:
        with self.assertRaises(GovernanceError) as not_started:
            self.service.record_execution_event(self.event("missing", "succeeded"))
        self.assertEqual(not_started.exception.code, "EXECUTION_NOT_FOUND")
        self.service.record_execution_event(self.event("one", "started"))
        with self.assertRaises(GovernanceError) as not_failed:
            self.service.record_execution_event(self.event(
                "retry", "started", recovery_for_invocation_id="one",
                recovery_method="Retry after failure.",
            ))
        self.assertEqual(not_failed.exception.code, "RECOVERY_TARGET_INVALID")
        self.service.record_execution_event(self.event("one", "failed"))
        with self.assertRaises(GovernanceError) as duplicate:
            self.service.record_execution_event(self.event(
                "one", "succeeded", command_id="one-another-outcome",
                idempotency_key="one-another-outcome",
            ))
        self.assertEqual(duplicate.exception.code, "EXECUTION_CONFLICT")
        with self.assertRaises(GovernanceError) as mismatch:
            self.service.record_execution_event(self.event(
                "one", "failed", error_message="Different result.",
            ))
        self.assertEqual(mismatch.exception.code, "IDEMPOTENCY_CONFLICT")
        with self.assertRaises(GovernanceError) as unknown:
            self.service.record_execution_event(self.event(
                "bad", "started", stage_run_id="stage-from-somewhere-else",
            ))
        self.assertEqual(unknown.exception.code, "STAGE_NOT_FOUND")

    def test_mcp_records_only_tool_reported_evidence_and_refuses_override(self) -> None:
        request = self.event("mcp-call", "started")
        response = call_tool("ops_execution_event_record", request, self.service)
        self.assertFalse(response["isError"])
        self.assertIn("workbuddy_tool_reported", response["content"][0]["text"])
        trace = self.service.get_task(self.task["task_id"])["execution_traces"][0]
        self.assertEqual(trace["source_level"], "workbuddy_tool_reported")
        self.assertEqual(trace["status"], "running_unverified")
        request["source_level"] = "runtime_verified"
        rejected = call_tool("ops_execution_event_record", request, self.service)
        self.assertTrue(rejected["isError"])
        self.assertIn("UNKNOWN_FIELDS", rejected["content"][0]["text"])

    def test_upgrade_existing_version_one_database(self) -> None:
        old_root = self.root / "old"
        old_root.mkdir()
        path = old_root / "governance.sqlite"
        connection = sqlite3.connect(path)
        connection.executescript(
            "CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT);"
            "INSERT INTO schema_migrations VALUES (1, 'before');"
            "CREATE TABLE tasks (task_id TEXT PRIMARY KEY);"
        )
        connection.close()
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda _: Database(old_root), range(8)))
        reopened = sqlite3.connect(path)
        try:
            versions = [row[0] for row in reopened.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            )]
            tables = [row[0] for row in reopened.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='execution_events'"
            )]
        finally:
            reopened.close()
        self.assertEqual(versions, [1, 2, 3])
        self.assertEqual(tables, ["execution_events"])

    def test_tool_misclassification_rejected_and_history_excluded(self) -> None:
        with self.assertRaises(GovernanceError) as caught:
            self.service.record_execution_event(self.event(
                "tool", "started", subject_kind="skill",
                subject_id="create_brand_growth_topic_library_item",
            ))
        self.assertEqual(caught.exception.code, "TOOL_IS_NOT_SKILL")
        # Seed a historical pre-validation record without changing any stored event.
        with self.service.database.transaction() as connection:
            connection.execute("""
                INSERT INTO execution_events (
                    event_id,task_id,invocation_id,subject_kind,subject_id,
                    event_type,attempt_no,evidence_refs_json,source_level,
                    command_id,created_at
                ) VALUES ('old-event',?,'old-tool','skill',
                    'create_brand_growth_topic_library_item','started',1,'[]',
                    'workbuddy_tool_reported','old-command','2026-09-26T00:00:00Z')
            """, (self.task["task_id"],))
        traces = self.service.get_task(self.task["task_id"])["execution_traces"]
        self.assertTrue(traces[0]["excluded_from_metrics"])
        self.assertEqual(self.service.execution_overview(), [])


if __name__ == "__main__":
    unittest.main()
