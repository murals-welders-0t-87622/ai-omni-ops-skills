import json
import tempfile
import unittest
from pathlib import Path

from tooling.audit_workbuddy_session import audit


TOOL = "mcp__brand__create_brand_growth_topic_library_item"


class WorkBuddyAuditTests(unittest.TestCase):
    def run_audit(self, rows):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "session.jsonl"
            path.write_text(
                "\n".join(json.dumps(row) for row in rows), encoding="utf-8"
            )
            before = path.read_bytes()
            result = audit(path)
            self.assertEqual(path.read_bytes(), before)
            return result

    def call(self, call_id, params):
        return {
            "type": "function_call",
            "name": "DeferExecuteTool",
            "callId": call_id,
            "arguments": json.dumps({"toolName": TOOL, "params": params}),
        }

    def result(self, call_id, text):
        return {
            "type": "function_call_result",
            "callId": call_id,
            "status": "completed",
            "output": {"type": "text", "text": text},
        }

    def test_array_failure_and_object_success_match_by_call_id(self):
        report = self.run_audit([
            self.call("bad", [{"topicTitle": "private-title"}]),
            self.call("good", {"item": {"topicTitle": "private-title"}}),
            self.result("good", '{"status":"success"}'),
            self.result("bad", "root: must be object"),
        ])
        self.assertEqual(report["topic_outcomes"], {
            "root_type_rejected": 1, "reported_success": 1
        })
        self.assertEqual(report["topic_calls"][0]["params_type"], "array")
        self.assertEqual(report["topic_calls"][1]["item_type"], "object")
        self.assertNotIn("private-title", json.dumps(report))

    def test_prose_and_completed_transport_are_not_business_success(self):
        report = self.run_audit([
            {"type": "message", "role": "assistant",
             "content": "Created all topics; ops_execution_event_record succeeded"},
            self.call("unknown", {"item": {}}),
            self.result("unknown", "business failed"),
            self.call("missing", {"item": {}}),
        ])
        self.assertEqual(report["governance_calls"], [])
        self.assertEqual(report["topic_outcomes"], {
            "unverified_result": 1, "no_result": 1
        })

    def test_governance_requires_actual_call(self):
        report = self.run_audit([{
            "type": "function_call", "name": "DeferExecuteTool", "callId": "g",
            "arguments": {
                "toolName": "mcp__douyin-ops-governance-test__ops_task_create",
                "params": {"token": "do-not-export"},
            },
        }])
        self.assertEqual(len(report["governance_calls"]), 1)
        self.assertNotIn("do-not-export", json.dumps(report))

    def test_malformed_records_are_visible(self):
        report = self.run_audit([[], {
            "type": "function_call", "name": "DeferExecuteTool",
            "arguments": "{broken",
        }])
        self.assertEqual(report["unparsed_lines"], [1, 2])


if __name__ == "__main__":
    unittest.main()
