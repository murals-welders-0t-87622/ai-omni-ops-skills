import json
import tempfile
import unittest
from pathlib import Path

from tooling.governance.service import GovernanceError, GovernanceService
from tooling.mcp_server import call_tool


class AssessmentContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.service = GovernanceService(data_root=root / "db", workspace_root=root / "ws")
        self.task = self.service.create_task({
            "schema_version": "1.0.0", "command_id": "create", "idempotency_key": "create",
            "brand_id": "fixture", "goal": "Fixture review", "scope_end": "Fixture acceptance",
            "route_hint": "bounded_ad_hoc", "source_refs": [],
        })
        self.task_id = self.task["task_id"]
        self.contract = self.service.stage_contract(self.task_id)
        self.stage_id = self.contract["stage_run_id"]

    def tearDown(self):
        self.tmp.cleanup()

    def command(self, action, payload, key):
        return self.service.execute_command({
            "schema_version": "1.0.0", "command_id": key, "idempotency_key": key,
            "task_id": self.task_id, "expected_revision": self.service.get_task(self.task_id)["revision"],
            "action": action, "payload": payload,
        })

    def register(self, name, value, kind):
        path = Path(self.task["workspace_path"]) / f"{name}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        return self.service.register_artifact({
            "command_id": name, "idempotency_key": name, "task_id": self.task_id,
            "artifact_id": name, "revision_no": 1, "kind": kind,
            "file_path": str(path), "source_refs": [],
        })

    def test_context_exposes_policy_and_fail_closed_template_without_writes(self):
        before = self.service.get_task(self.task_id)
        context = self.service.task_context(self.task_id)
        contract = context["stage_contract"]
        self.assertEqual(contract["policy_key"], "bounded_ad_hoc.clarify")
        self.assertEqual(len(contract["assessment_template"]["hard_checks"]), 4)
        result = self.service.assessment_check(
            self.task_id, self.stage_id, json.dumps(contract["assessment_template"])
        )
        self.assertTrue(result["structure_valid"])
        self.assertFalse(result["declared_hard_checks_all_passed"])
        self.assertFalse(result["stage_transition_performed"])
        self.assertFalse(result["evidence_truth_verified"])
        self.assertEqual(before, self.service.get_task(self.task_id))

    def test_original_bad_shape_has_actionable_details(self):
        result = call_tool("ops_assessment_check", {
            "task_id": self.task_id, "stage_run_id": self.stage_id,
            "assessment_json": json.dumps({
                "stage_run_id": self.stage_id, "decision": "pass", "checks": [],
            }),
        }, self.service)
        self.assertTrue(result["isError"])
        error = json.loads(result["content"][0]["text"])["error"]
        self.assertEqual(error["code"], "ASSESSMENT_INVALID")
        self.assertIn("hard_checks", error["details"]["missing"])
        self.assertIn("decision", error["details"]["unexpected"])
        self.assertEqual(error["details"]["contract_tool"], "ops_stage_contract")

    def test_nested_field_type_reports_exact_path(self):
        assessment = self.contract["assessment_template"]
        assessment["hard_checks"][0]["passed"] = "true"
        with self.assertRaises(GovernanceError) as caught:
            self.service.assessment_check(self.task_id, self.stage_id, json.dumps(assessment))
        self.assertIn(
            "$.hard_checks[0].passed", [e["path"] for e in caught.exception.details["errors"]]
        )

    def test_stage_input_revision_is_not_task_revision_and_claim_syncs_status(self):
        self.command("claim_stage", {
            "stage_run_id": self.stage_id, "client_id": "fixture",
            "executor_id": "douyin-fullflow-ops-team-lead",
        }, "claim")
        contract = self.service.stage_contract(self.task_id)
        self.assertEqual(contract["task_status"], "running")
        self.assertEqual(contract["input_revision"], 1)
        self.assertEqual(contract["task_revision"], 2)
        assessment = contract["assessment_template"]
        assessment["input_revision"] = contract["task_revision"]
        with self.assertRaises(GovernanceError) as caught:
            self.service.assessment_check(self.task_id, self.stage_id, json.dumps(assessment))
        self.assertEqual(caught.exception.code, "ASSESSMENT_INPUT_REVISION_MISMATCH")

    def test_wrong_stage_bad_json_and_array_are_rejected(self):
        with self.assertRaises(GovernanceError):
            self.service.stage_contract(self.task_id, "another-task:clarify:g1")
        for value in ("{", "[]", "null"):
            with self.assertRaises(GovernanceError):
                self.service.assessment_check(self.task_id, self.stage_id, value)

    def test_template_can_drive_real_isolated_gate_but_not_skip_remaining_stages(self):
        claim = self.command("claim_stage", {
            "stage_run_id": self.stage_id, "client_id": "fixture",
            "executor_id": "douyin-fullflow-ops-team-lead",
        }, "claim")
        output = self.register("brief", {"fixture": True}, "bounded_task_brief")
        assessment = self.service.stage_contract(self.task_id)["assessment_template"]
        for check in assessment["hard_checks"]:
            check.update(passed=True, evidence_ref=output["artifact_revision_id"])
        assessment["assessment_ref"] = "fixture-assessment"
        self.service.assessment_check(self.task_id, self.stage_id, json.dumps(assessment))
        gate = self.register("gate", assessment, "gate_assessment")
        self.command("submit_stage", {
            "stage_run_id": self.stage_id, "attempt_id": claim["attempt_id"],
            "lease_id": claim["lease_id"], "fencing_token": claim["fencing_token"],
            "input_revision": claim["input_revision"],
            "artifact_revision_ids": [output["artifact_revision_id"]],
        }, "submit")
        result = self.command("evaluate_stage", {
            "stage_run_id": self.stage_id, "assessment_ref": gate["artifact_revision_id"],
        }, "evaluate")
        self.assertEqual(result["verdict"], "accepted")
        self.assertFalse(result["evidence_truth_verified"])
        self.assertEqual(self.service.stage_contract(self.task_id)["policy_key"], "bounded_ad_hoc.execute")
        with self.assertRaises(GovernanceError) as caught:
            self.command("close_task", {"delivery_artifact_revision_ids": [output["artifact_revision_id"]]}, "close")
        self.assertEqual(caught.exception.code, "TASK_NOT_ACCEPTED")

    def test_bounded_stage_meaning_matches_policy_and_preserves_scope(self):
        from tooling.governance.assessment_contract import BOUNDED_GUIDANCE
        for stage, guidance in BOUNDED_GUIDANCE.items():
            contract = self.service.stage_contract(self.task_id, f"{self.task_id}:{stage}:g1")
            self.assertEqual(set(guidance["checks"]), set(contract["policy"]["required_hard_checks"]))
            self.assertEqual(contract["scope_end"], self.task["scope_end"])
        self.assertIn("不要求用户已经批准成稿", self.contract["stage_guidance"]["checks"]["acceptance_criteria"])
        self.assertEqual(self.contract["workflow"][0], "claim_stage")

    def test_blocked_stage_and_recovery_preserve_rejected_gate(self):
        claim = self.command("claim_stage", {
            "stage_run_id": self.stage_id, "client_id": "fixture",
            "executor_id": "douyin-fullflow-ops-team-lead",
        }, "claim")
        assessment = self.contract["assessment_template"]
        gate = self.register("false-gate", assessment, "gate_assessment")
        self.command("submit_stage", {
            "stage_run_id": self.stage_id, "attempt_id": claim["attempt_id"],
            "lease_id": claim["lease_id"], "fencing_token": claim["fencing_token"],
            "input_revision": claim["input_revision"],
            "artifact_revision_ids": [gate["artifact_revision_id"]],
        }, "submit")
        self.assertEqual(self.service.stage_contract(self.task_id)["workflow"][0], "ops_assessment_check")
        self.command("evaluate_stage", {
            "stage_run_id": self.stage_id, "assessment_ref": gate["artifact_revision_id"],
        }, "evaluate")
        context = self.service.task_context(self.task_id)
        self.assertEqual(context["current_stage"]["status"], "blocked")
        self.assertEqual(context["stage_contract"]["workflow"], ["request_change", "ops_task_context"])
        self.command("request_change", {
            "scope": "workflow", "reason": "Fixture assessment interpretation correction",
            "instructions": "Reassess criteria without approving any content",
            "affected_artifact_revision_ids": [gate["artifact_revision_id"]],
        }, "recover")
        context = self.service.task_context(self.task_id)
        self.assertEqual(context["current_stage"]["stage_run_id"], f"{self.task_id}:clarify:g2")
        self.assertEqual(context["current_stage"]["status"], "ready")
        self.assertEqual(context["stage_contract"]["stage_run_id"], context["current_stage"]["stage_run_id"])
        task = self.service.get_task(self.task_id)
        self.assertEqual(task["gate_results"][0]["verdict"], "blocked")
        self.assertFalse(any(s["status"] == "accepted" for s in task["stages"]))


if __name__ == "__main__":
    unittest.main()
