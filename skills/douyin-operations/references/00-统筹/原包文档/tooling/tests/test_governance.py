from __future__ import annotations

import tempfile
import unittest
import json
import shutil
from pathlib import Path

from tooling.governance.service import GovernanceError, GovernanceService


PACKAGE_ROOT = Path(__file__).resolve().parents[2]


class GovernanceServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.data_root = self.root / "data"
        self.workspace_root = self.root / "workspace"
        self.service = GovernanceService(
            data_root=self.data_root,
            workspace_root=self.workspace_root,
            package_root=PACKAGE_ROOT,
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def create_task(self, route: str = "brand_to_plan") -> dict:
        return self.service.create_task(
            {
                "schema_version": "1.0.0",
                "command_id": "cmd-create-1",
                "idempotency_key": "create-1",
                "brand_id": "sample-brand",
                "goal": "Build a traceable operating plan.",
                "scope_end": "Accepted topic plan",
                "route_hint": route,
                "source_refs": ["file:brief.md"],
            }
        )

    def command(
        self,
        task_id: str,
        revision: int,
        action: str,
        payload: dict,
        key: str,
    ) -> dict:
        return {
            "schema_version": "1.0.0",
            "command_id": f"cmd-{key}",
            "idempotency_key": key,
            "task_id": task_id,
            "expected_revision": revision,
            "action": action,
            "payload": payload,
        }

    def complete_gate_stage(
        self,
        task_id: str,
        stage_key: str,
        executor_id: str,
        output_kind: str,
        assessment: dict,
        metadata: dict | None = None,
        assessment_overrides: dict | None = None,
        return_evaluation: bool = False,
    ) -> str | dict:
        state = self.service.get_task(task_id)
        stage = next(
            item
            for item in state["stages"]
            if item["stage_key"] == stage_key and item["status"] == "ready"
        )
        claim = self.service.execute_command(
            self.command(
                task_id,
                state["revision"],
                "claim_stage",
                {
                    "stage_run_id": stage["stage_run_id"],
                    "client_id": "test-client",
                    "executor_id": executor_id,
                },
                f"{stage_key}-claim",
            )
        )
        output_path = Path(state["workspace_path"]) / f"{stage_key}.md"
        output_path.write_text(f"Simulated test output for {stage_key}", encoding="utf-8")
        output = self.service.register_artifact(
            {
                "command_id": f"{stage_key}-output",
                "idempotency_key": f"{stage_key}-output",
                "task_id": task_id,
                "artifact_id": f"{stage_key}-output",
                "revision_no": 1,
                "kind": output_kind,
                "file_path": str(output_path),
                "metadata": metadata or {},
                "source_refs": [],
            }
        )
        assessment_document = {
            "schema_version": "1.0.0",
            "stage_run_id": stage["stage_run_id"],
            "policy_version": self.service.gate_policy["policy_version"],
            "input_revision": claim["input_revision"],
            "hard_checks": assessment["hard_checks"],
            "quality_checks": assessment["quality_checks"],
            "threshold": self.service.gate_policy["default_quality_threshold"],
            "empty_quality_mode": (
                "manual_review" if assessment["quality_checks"] else "hard_only"
            ),
            "evaluator_kind": "expert_assessment",
            "assessment_ref": f"{stage_key}-assessment",
        }
        assessment_document.update(assessment_overrides or {})
        assessment_path = Path(state["workspace_path"]) / f"{stage_key}-assessment.json"
        assessment_path.write_text(json.dumps(assessment_document), encoding="utf-8")
        assessment_artifact = self.service.register_artifact(
            {
                "command_id": f"{stage_key}-assessment",
                "idempotency_key": f"{stage_key}-assessment",
                "task_id": task_id,
                "artifact_id": f"{stage_key}-assessment",
                "revision_no": 1,
                "kind": "gate_assessment",
                "file_path": str(assessment_path),
                "source_refs": [],
            }
        )
        submitted = self.service.execute_command(
            self.command(
                task_id,
                assessment_artifact["task_revision"],
                "submit_stage",
                {
                    "stage_run_id": stage["stage_run_id"],
                    "attempt_id": claim["attempt_id"],
                    "lease_id": claim["lease_id"],
                    "fencing_token": claim["fencing_token"],
                    "input_revision": claim["input_revision"],
                    "artifact_revision_ids": [
                        output["artifact_revision_id"],
                        assessment_artifact["artifact_revision_id"],
                    ],
                },
                f"{stage_key}-submit",
            )
        )
        evaluation = self.service.execute_command(
            self.command(
                task_id,
                submitted["task_revision"],
                "evaluate_stage",
                {
                    "stage_run_id": stage["stage_run_id"],
                    "assessment_ref": assessment_artifact["artifact_revision_id"],
                },
                f"{stage_key}-evaluate",
            )
        )
        return evaluation if return_evaluation else output["artifact_revision_id"]

    def test_migration_wal_persistence_and_idempotency(self) -> None:
        task = self.create_task()
        repeated = self.service.create_task(
            {
                "schema_version": "1.0.0",
                "command_id": "cmd-create-1",
                "idempotency_key": "create-1",
                "brand_id": "sample-brand",
                "goal": "Build a traceable operating plan.",
                "scope_end": "Accepted topic plan",
                "route_hint": "brand_to_plan",
                "source_refs": ["file:brief.md"],
            }
        )
        self.assertEqual(task["task_id"], repeated["task_id"])

        revision = task["revision"]
        pause = self.command(
            task["task_id"], revision, "pause", {"reason": "test recovery"}, "pause-1"
        )
        first = self.service.execute_command(pause)
        self.assertEqual(first, self.service.execute_command(pause))
        with self.assertRaises(GovernanceError) as conflict:
            self.service.execute_command(
                self.command(
                    task["task_id"],
                    revision,
                    "resume",
                    {"reason": "different payload"},
                    "pause-1",
                )
            )
        self.assertEqual(conflict.exception.code, "IDEMPOTENCY_CONFLICT")

        connection = self.service.database.connect()
        self.assertEqual(connection.execute("PRAGMA journal_mode").fetchone()[0], "wal")
        connection.close()
        restarted = GovernanceService(
            data_root=self.data_root,
            workspace_root=self.workspace_root,
            package_root=PACKAGE_ROOT,
        )
        self.assertEqual(restarted.get_task(task["task_id"])["status"], "paused")
        self.assertEqual(restarted.get_task(task["task_id"])["revision"], revision + 1)

    def test_revision_conflict_and_artifact_path_boundary(self) -> None:
        task = self.create_task()
        first = self.command(
            task["task_id"],
            task["revision"],
            "pause",
            {"reason": "pause"},
            "pause-1",
        )
        self.service.execute_command(first)
        stale = self.command(
            task["task_id"],
            task["revision"],
            "resume",
            {"reason": "stale"},
            "resume-1",
        )
        with self.assertRaises(GovernanceError) as conflict:
            self.service.execute_command(stale)
        self.assertEqual(conflict.exception.code, "REVISION_CONFLICT")

        outside = self.root / "outside.txt"
        outside.write_text("outside", encoding="utf-8")
        with self.assertRaises(GovernanceError) as rejected:
            self.service.register_artifact(
                {
                    "command_id": "cmd-artifact-outside",
                    "idempotency_key": "artifact-outside",
                    "task_id": task["task_id"],
                    "artifact_id": "outside",
                    "revision_no": 1,
                    "kind": "note",
                    "file_path": str(outside),
                    "source_refs": [],
                }
            )
        self.assertEqual(rejected.exception.code, "PATH_OUTSIDE_WORKSPACE")

        inside = Path(task["workspace_path"]) / "result.txt"
        inside.write_text("accepted", encoding="utf-8")
        registered = self.service.register_artifact(
            {
                "command_id": "cmd-artifact-inside",
                "idempotency_key": "artifact-inside",
                "task_id": task["task_id"],
                "artifact_id": "result",
                "revision_no": 1,
                "kind": "note",
                "file_path": str(inside),
                "source_refs": [],
            }
        )
        self.assertEqual(registered["sha256"], self.service._sha256(inside))
        contract_artifact = registered["contract_artifact"]
        self.assertEqual(
            set(contract_artifact),
            {
                "schema_version",
                "artifact_revision_id",
                "artifact_id",
                "revision_no",
                "task_id",
                "brand_id",
                "kind",
                "files",
                "source_refs",
            },
        )
        file_ref = contract_artifact["files"][0]
        self.assertEqual(
            set(file_ref),
            {
                "file_id",
                "filename",
                "sha256",
                "bytes",
                "mime",
                "locator",
                "availability",
            },
        )
        self.assertEqual(file_ref["locator"]["kind"], "local")
        self.assertEqual(file_ref["availability"], "available")

    def test_create_task_contract_optional_route_and_parent_failures(self) -> None:
        request = {
            "schema_version": "1.0.0",
            "command_id": "create-without-route",
            "idempotency_key": "create-without-route",
            "brand_id": "sample-brand",
            "goal": "Clarify an unclassified request.",
            "scope_end": "A bounded task brief",
            "source_refs": [],
        }
        task = self.service.create_task(request)
        self.assertEqual(task["route_id"], "bounded_ad_hoc")
        forged_actor = self.command(
            task["task_id"],
            task["revision"],
            "pause",
            {"reason": "test payload validation"},
            "forged-actor",
        )
        forged_actor["actor_id"] = "pretend-admin"
        with self.assertRaises(GovernanceError) as rejected_actor:
            self.service.execute_command(forged_actor)
        self.assertEqual(rejected_actor.exception.code, "UNKNOWN_FIELDS")
        forged_payload = self.command(
            task["task_id"],
            task["revision"],
            "pause",
            {"reason": "test payload validation", "actor_id": "pretend-admin"},
            "forged-payload",
        )
        with self.assertRaises(GovernanceError) as rejected_payload:
            self.service.execute_command(forged_payload)
        self.assertEqual(rejected_payload.exception.code, "INVALID_REQUEST")

        existing_paths = set(self.workspace_root.rglob("*"))
        with self.assertRaises(GovernanceError) as missing_parent:
            self.service.create_task(
                {
                    **request,
                    "command_id": "create-missing-parent",
                    "idempotency_key": "create-missing-parent",
                    "parent_id": "missing-parent",
                }
            )
        self.assertEqual(missing_parent.exception.code, "PARENT_NOT_FOUND")
        self.assertEqual(set(self.workspace_root.rglob("*")), existing_paths)

        with self.assertRaises(GovernanceError) as wrong_brand:
            self.service.create_task(
                {
                    **request,
                    "command_id": "create-wrong-brand",
                    "idempotency_key": "create-wrong-brand",
                    "brand_id": "other-brand",
                    "parent_id": task["task_id"],
                }
            )
        self.assertEqual(wrong_brand.exception.code, "BRAND_SCOPE_MISMATCH")
        self.assertEqual(set(self.workspace_root.rglob("*")), existing_paths)

    def test_same_day_video_tasks_keep_workspaces_and_artifacts_separate(self) -> None:
        tasks = []
        for suffix in ("one", "two"):
            tasks.append(
                self.service.create_task(
                    {
                        "schema_version": "1.0.0",
                        "command_id": f"same-day-{suffix}",
                        "idempotency_key": f"same-day-{suffix}",
                        "brand_id": "sample-brand",
                        "goal": "Create a separately tracked script-to-video delivery.",
                        "scope_end": "Synthetic task isolation check",
                        "route_hint": "script_to_video",
                        "source_refs": [f"script:{suffix}"],
                    }
                )
            )
        self.assertNotEqual(tasks[0]["task_id"], tasks[1]["task_id"])
        self.assertNotEqual(tasks[0]["workspace_path"], tasks[1]["workspace_path"])

        artifact_ids = []
        for index, task in enumerate(tasks, start=1):
            artifact_path = Path(task["workspace_path"]) / "delivery.md"
            artifact_path.write_text(f"delivery-{index}", encoding="utf-8")
            registered = self.service.register_artifact(
                {
                    "command_id": f"same-day-artifact-{index}",
                    "idempotency_key": f"same-day-artifact-{index}",
                    "task_id": task["task_id"],
                    "artifact_id": f"same-day-delivery-{index}",
                    "revision_no": 1,
                    "kind": "delivery_report",
                    "file_path": str(artifact_path),
                    "source_refs": [],
                }
            )
            artifact_ids.append(registered["artifact_revision_id"])
        with self.service.database.read() as connection:
            rows = connection.execute(
                """
                SELECT task_id, artifact_revision_id, local_path
                FROM artifacts
                WHERE artifact_revision_id IN (?, ?)
                ORDER BY task_id
                """,
                artifact_ids,
            ).fetchall()
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0]["task_id"], rows[1]["task_id"])
        self.assertNotEqual(rows[0]["local_path"], rows[1]["local_path"])

    def test_script_route_reviews_input_before_production_plan(self) -> None:
        script_ref = "file:provided-script.md"
        task = self.service.create_task(
            {
                "schema_version": "1.0.0",
                "command_id": "script-route-create",
                "idempotency_key": "script-route-create",
                "brand_id": "sample-brand",
                "goal": "Reuse the supplied script for a video.",
                "scope_end": "Accepted video package",
                "route_hint": "script_to_video",
                "source_refs": [script_ref],
            }
        )
        initial = self.service.get_task(task["task_id"])
        self.assertEqual(
            next(stage["stage_key"] for stage in initial["stages"] if stage["status"] == "ready"),
            "input_review",
        )
        self.assertEqual(
            [stage["stage_key"] for stage in initial["stages"]],
            ["input_review", "production_plan", "production", "delivery"],
        )
        assessment = {
            "hard_checks": [
                {
                    "key": key,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{key}",
                }
                for key in ["script_readable", "source_rights_checked", "scope_confirmed"]
            ],
            "quality_checks": [
                {
                    "key": "input_completeness",
                    "applicable": True,
                    "weight": 1.0,
                    "achieved": 0.95,
                    "evidence_ref": "assessment:script-input",
                }
            ],
        }
        result = self.complete_gate_stage(
            task["task_id"],
            "input_review",
            "douyin-copywriting-expert",
            "verified_script_input",
            assessment,
            return_evaluation=True,
        )
        self.assertEqual(result["verdict"], "accepted")
        resumed = self.service.get_task(task["task_id"])
        self.assertEqual(resumed["source_refs"], [script_ref])
        self.assertEqual(
            next(stage["stage_key"] for stage in resumed["stages"] if stage["status"] == "ready"),
            "production_plan",
        )

    def test_shared_gate_assessment_contract_and_incomplete_quality(self) -> None:
        task = self.create_task()
        hard_only = lambda checks: {
            "hard_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{item}",
                }
                for item in checks
            ],
            "quality_checks": [],
        }
        scored = lambda hard, quality: {
            "hard_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{item}",
                }
                for item in hard
            ],
            "quality_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "weight": 1 / len(quality),
                    "achieved": None if index == 0 else 0.95,
                    "evidence_ref": f"evidence:{item}",
                }
                for index, item in enumerate(quality)
            ],
        }
        self.complete_gate_stage(
            task["task_id"],
            "intake",
            "douyin-strategy-expert",
            "verified_context",
            hard_only(["brand_scope_access", "goal_present", "source_refs_readable"]),
        )
        result = self.complete_gate_stage(
            task["task_id"],
            "strategy",
            "douyin-strategy-expert",
            "strategy_plan",
            scored(
                ["verified_context", "goal_present", "evidence_cited"],
                ["strategy_actionability", "strategy_evidence_clarity"],
            ),
            return_evaluation=True,
        )
        self.assertEqual(result["verdict"], "changes_requested")
        self.assertLess(result["score"], 0.8)

    def test_hard_failure_blocks_even_when_quality_is_high(self) -> None:
        task = self.create_task()
        hard_only = lambda checks: {
            "hard_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{item}",
                }
                for item in checks
            ],
            "quality_checks": [],
        }
        self.complete_gate_stage(
            task["task_id"],
            "intake",
            "douyin-strategy-expert",
            "verified_context",
            hard_only(["brand_scope_access", "goal_present", "source_refs_readable"]),
        )
        assessment = {
            "hard_checks": [
                {
                    "key": key,
                    "applicable": True,
                    "passed": key != "evidence_cited",
                    "evidence_ref": f"evidence:{key}",
                }
                for key in ["verified_context", "goal_present", "evidence_cited"]
            ],
            "quality_checks": [
                {
                    "key": key,
                    "applicable": True,
                    "weight": 0.5,
                    "achieved": 0.95,
                    "evidence_ref": f"evidence:{key}",
                }
                for key in ["strategy_actionability", "strategy_evidence_clarity"]
            ],
        }
        result = self.complete_gate_stage(
            task["task_id"],
            "strategy",
            "douyin-strategy-expert",
            "strategy_plan",
            assessment,
            return_evaluation=True,
        )
        self.assertEqual(result["score"], 0.95)
        self.assertEqual(result["verdict"], "blocked")

    def test_quality_at_exact_threshold_is_accepted(self) -> None:
        task = self.create_task()
        hard_only = lambda checks: {
            "hard_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{item}",
                }
                for item in checks
            ],
            "quality_checks": [],
        }
        self.complete_gate_stage(
            task["task_id"],
            "intake",
            "douyin-strategy-expert",
            "verified_context",
            hard_only(["brand_scope_access", "goal_present", "source_refs_readable"]),
        )
        assessment = {
            "hard_checks": [
                {
                    "key": key,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{key}",
                }
                for key in ["verified_context", "goal_present", "evidence_cited"]
            ],
            "quality_checks": [
                {
                    "key": key,
                    "applicable": True,
                    "weight": 0.5,
                    "achieved": 0.8,
                    "evidence_ref": f"evidence:{key}",
                }
                for key in ["strategy_actionability", "strategy_evidence_clarity"]
            ],
        }
        result = self.complete_gate_stage(
            task["task_id"],
            "strategy",
            "douyin-strategy-expert",
            "strategy_plan",
            assessment,
            return_evaluation=True,
        )
        self.assertEqual(result["score"], 0.8)
        self.assertEqual(result["threshold"], 0.8)
        self.assertEqual(result["verdict"], "accepted")

    def test_pause_revokes_execution_lease_and_resume_reopens_stage(self) -> None:
        task = self.create_task()
        stage_id = f"{task['task_id']}:intake:g1"
        claim = self.service.execute_command(
            self.command(
                task["task_id"],
                task["revision"],
                "claim_stage",
                {
                    "stage_run_id": stage_id,
                    "client_id": "client-one",
                    "executor_id": "douyin-strategy-expert",
                },
                "claim-1",
            )
        )
        with self.assertRaises(GovernanceError) as competing_claim:
            self.service.execute_command(
                self.command(
                    task["task_id"],
                    claim["task_revision"],
                    "claim_stage",
                    {
                        "stage_run_id": stage_id,
                        "client_id": "client-two",
                        "executor_id": "douyin-strategy-expert",
                    },
                    "claim-competitor",
                )
            )
        self.assertEqual(competing_claim.exception.code, "STAGE_ALREADY_CLAIMED")
        paused = self.service.execute_command(
            self.command(
                task["task_id"],
                claim["task_revision"],
                "pause",
                {"reason": "pause while stage is running"},
                "pause-running",
            )
        )
        state = self.service.get_task(task["task_id"])
        stage = state["stages"][0]
        self.assertEqual(state["status"], "paused")
        self.assertEqual(stage["status"], "ready")
        self.assertIsNone(stage["lease_id"])
        with self.assertRaises(GovernanceError) as rejected:
            self.service.execute_command(
                self.command(
                    task["task_id"],
                    paused["task_revision"],
                    "claim_stage",
                    {
                        "stage_run_id": stage_id,
                        "client_id": "client-two",
                        "executor_id": "douyin-strategy-expert",
                    },
                    "claim-while-paused",
                )
            )
        self.assertEqual(rejected.exception.code, "INVALID_TASK_STATE")

        resumed = self.service.execute_command(
            self.command(
                task["task_id"],
                paused["task_revision"],
                "resume",
                {"reason": "continue with the saved task"},
                "resume-running",
            )
        )
        self.assertEqual(resumed["status"], "ready")
        claimed_again = self.service.execute_command(
            self.command(
                task["task_id"],
                resumed["task_revision"],
                "claim_stage",
                {
                    "stage_run_id": stage_id,
                    "client_id": "client-two",
                    "executor_id": "douyin-strategy-expert",
                },
                "claim-2",
            )
        )
        self.assertEqual(claimed_again["fencing_token"], claim["fencing_token"] + 1)

    def test_change_request_creates_new_stage_generation(self) -> None:
        task = self.create_task()
        stage_id = f"{task['task_id']}:intake:g1"
        claim = self.service.execute_command(
            self.command(
                task["task_id"],
                task["revision"],
                "claim_stage",
                {
                    "stage_run_id": stage_id,
                    "client_id": "client-one",
                    "executor_id": "douyin-strategy-expert",
                },
                "change-claim",
            )
        )
        output = Path(task["workspace_path"]) / "intake.md"
        output.write_text("Initial intake", encoding="utf-8")
        artifact = self.service.register_artifact(
            {
                "command_id": "change-artifact",
                "idempotency_key": "change-artifact",
                "task_id": task["task_id"],
                "artifact_id": "intake",
                "revision_no": 1,
                "kind": "verified_context",
                "file_path": str(output),
                "source_refs": [],
            }
        )
        submitted = self.service.execute_command(
            self.command(
                task["task_id"],
                artifact["task_revision"],
                "submit_stage",
                {
                    "stage_run_id": stage_id,
                    "attempt_id": claim["attempt_id"],
                    "lease_id": claim["lease_id"],
                    "fencing_token": claim["fencing_token"],
                    "input_revision": claim["input_revision"],
                    "artifact_revision_ids": [artifact["artifact_revision_id"]],
                },
                "change-submit",
            )
        )
        changed = self.service.execute_command(
            self.command(
                task["task_id"],
                submitted["task_revision"],
                "request_change",
                {
                    "reason": "Correct a source attribution.",
                    "scope": "task",
                    "affected_artifact_revision_ids": [
                        artifact["artifact_revision_id"]
                    ],
                    "instructions": "Use the supplied official source.",
                },
                "change-request",
            )
        )
        state = self.service.get_task(task["task_id"])
        self.assertEqual(
            changed["impacted_stages"],
            ["intake", "strategy", "topic_confirmation", "topics"],
        )
        self.assertEqual(
            changed["new_stage_run_ids"],
            [
                f"{task['task_id']}:intake:g2",
                f"{task['task_id']}:strategy:g2",
                f"{task['task_id']}:topic_confirmation:g2",
                f"{task['task_id']}:topics:g2",
            ],
        )
        stages = {stage["stage_run_id"]: stage for stage in state["stages"]}
        self.assertEqual(stages[f"{task['task_id']}:intake:g1"]["status"], "superseded")
        self.assertEqual(stages[f"{task['task_id']}:intake:g2"]["status"], "ready")
        self.assertEqual(stages[f"{task['task_id']}:strategy:g2"]["status"], "pending")

    def test_change_request_rejects_late_stage_submit_but_keeps_candidate_file(self) -> None:
        task = self.create_task()
        hard_only = lambda checks: {
            "hard_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{item}",
                }
                for item in checks
            ],
            "quality_checks": [],
        }
        intake_artifact_id = self.complete_gate_stage(
            task["task_id"],
            "intake",
            "douyin-strategy-expert",
            "verified_context",
            hard_only(["brand_scope_access", "goal_present", "source_refs_readable"]),
        )
        state = self.service.get_task(task["task_id"])
        strategy = next(
            stage for stage in state["stages"] if stage["stage_key"] == "strategy"
        )
        claim = self.service.execute_command(
            self.command(
                task["task_id"],
                state["revision"],
                "claim_stage",
                {
                    "stage_run_id": strategy["stage_run_id"],
                    "client_id": "client-one",
                    "executor_id": "douyin-strategy-expert",
                },
                "late-submit-claim",
            )
        )
        candidate = Path(task["workspace_path"]) / "strategy-late-candidate.md"
        candidate.write_text("Candidate produced against the old input.", encoding="utf-8")
        changed = self.service.execute_command(
            self.command(
                task["task_id"],
                claim["task_revision"],
                "request_change",
                {
                    "reason": "Update the verified source before strategy work completes.",
                    "scope": "task",
                    "affected_artifact_revision_ids": [intake_artifact_id],
                    "instructions": "Use the newly approved source.",
                },
                "late-submit-change",
            )
        )
        self.assertIn("strategy", changed["impacted_stages"])
        self.assertTrue(candidate.is_file())
        with self.assertRaises(GovernanceError) as stale_submit:
            self.service.execute_command(
                self.command(
                    task["task_id"],
                    changed["task_revision"],
                    "submit_stage",
                    {
                        "stage_run_id": strategy["stage_run_id"],
                        "attempt_id": claim["attempt_id"],
                        "lease_id": claim["lease_id"],
                        "fencing_token": claim["fencing_token"],
                        "input_revision": claim["input_revision"],
                        "artifact_revision_ids": [intake_artifact_id],
                    },
                    "late-submit-old-result",
                )
            )
        self.assertEqual(stale_submit.exception.code, "STAGE_NOT_RUNNING")
        self.assertEqual(
            candidate.read_text(encoding="utf-8"),
            "Candidate produced against the old input.",
        )

    def test_topic_approval_binds_accepted_candidate_and_family(self) -> None:
        task = self.create_task()
        hard_only = lambda checks: {
            "hard_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{item}",
                }
                for item in checks
            ],
            "quality_checks": [],
        }
        scored = lambda hard, quality: {
            "hard_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "passed": True,
                    "evidence_ref": f"evidence:{item}",
                }
                for item in hard
            ],
            "quality_checks": [
                {
                    "key": item,
                    "applicable": True,
                    "weight": 1 / len(quality),
                    "achieved": 0.95,
                    "evidence_ref": f"evidence:{item}",
                }
                for item in quality
            ],
        }
        self.complete_gate_stage(
            task["task_id"],
            "intake",
            "douyin-strategy-expert",
            "verified_context",
            hard_only(["brand_scope_access", "goal_present", "source_refs_readable"]),
        )
        self.complete_gate_stage(
            task["task_id"],
            "strategy",
            "douyin-strategy-expert",
            "strategy_plan",
            scored(
                ["verified_context", "goal_present", "evidence_cited"],
                ["strategy_actionability", "strategy_evidence_clarity"],
            ),
        )
        candidate_id = self.complete_gate_stage(
            task["task_id"],
            "topics",
            "douyin-topic-expert",
            "topic_candidate",
            scored(
                [
                    "evidence_cited",
                    "content_family_selected",
                    "capability_needs_recorded",
                ],
                ["topic_differentiation", "business_goal_match"],
            ),
            metadata={"content_family": "creative"},
        )
        state = self.service.get_task(task["task_id"])
        self.assertEqual(
            next(stage["stage_key"] for stage in state["stages"] if stage["status"] == "ready"),
            "topic_confirmation",
        )
        unrelated_path = Path(state["workspace_path"]) / "unrelated-topic.md"
        unrelated_path.write_text("Not an accepted stage output", encoding="utf-8")
        unrelated = self.service.register_artifact(
            {
                "command_id": "unrelated-topic",
                "idempotency_key": "unrelated-topic",
                "task_id": task["task_id"],
                "artifact_id": "unrelated-topic",
                "revision_no": 1,
                "kind": "topic_candidate",
                "file_path": str(unrelated_path),
                "metadata": {"content_family": "creative"},
                "source_refs": [],
            }
        )
        with self.assertRaises(GovernanceError) as unapproved_source:
            self.service.create_task(
                {
                    "schema_version": "1.0.0",
                    "command_id": "video-from-unapproved-topic",
                    "idempotency_key": "video-from-unapproved-topic",
                    "brand_id": "sample-brand",
                    "goal": "Create a video from an unapproved topic.",
                    "scope_end": "Video package",
                    "route_hint": "topic_to_video",
                    "source_refs": [unrelated["artifact_revision_id"]],
                }
            )
        self.assertEqual(unapproved_source.exception.code, "PRECONDITION_MISSING")

        with self.assertRaises(GovernanceError) as rejected:
            self.service.execute_command(
                self.command(
                    task["task_id"],
                    unrelated["task_revision"],
                    "record_approval",
                    {
                        "stage_run_id": f"{task['task_id']}:topic_confirmation:g1",
                        "artifact_revision_ids": [
                            unrelated["artifact_revision_id"]
                        ],
                        "scope": "selected_topic",
                        "decision": "approved",
                        "evidence_ref": "user-confirmation:test",
                    },
                    "topic-unrelated-approval",
                )
            )
        self.assertEqual(rejected.exception.code, "TOPIC_NOT_IN_ACCEPTED_STAGE_OUTPUT")

        current = self.service.get_task(task["task_id"])
        approved = self.service.execute_command(
            self.command(
                task["task_id"],
                current["revision"],
                "record_approval",
                {
                    "stage_run_id": f"{task['task_id']}:topic_confirmation:g1",
                    "artifact_revision_ids": [candidate_id],
                    "scope": "selected_topic",
                    "decision": "approved",
                    "evidence_ref": "user-confirmation:test",
                },
                "topic-valid-approval",
            )
        )
        self.assertEqual(approved["status"], "accepted")
        final = self.service.get_task(task["task_id"])
        self.assertEqual(final["content_family"], "creative")
        self.assertEqual(final["stages"][-1]["status"], "accepted")
        video_task = self.service.create_task(
            {
                "schema_version": "1.0.0",
                "command_id": "video-from-approved-topic",
                "idempotency_key": "video-from-approved-topic",
                "brand_id": "sample-brand",
                "goal": "Create a video from the confirmed topic.",
                "scope_end": "Video package",
                "route_hint": "topic_to_video",
                "source_refs": [candidate_id],
            }
        )
        self.assertEqual(video_task["parent_id"], task["task_id"])
        self.assertEqual(video_task["content_family"], "creative")
        self.assertEqual(video_task["current_stage"], "creative")
        release = self.service.create_release_candidate(
            {
                "command_id": "video-release-candidate",
                "idempotency_key": "video-release-candidate",
                "version": "4.2.0",
                "contract_version": "handoff-contract/1.0.0",
                "policy_version": "gates/1.0.0",
                "validation_refs": ["unit-test:topic-to-video-golden-flow"],
                "compatibility": {
                    "previous_release_id": None,
                    "level": "MAJOR",
                    "migration_required": True,
                    "reason": "Golden-flow test candidate.",
                },
            }
        )
        usage = {
            "schema_version": "1.0.0",
            "task_id": video_task["task_id"],
            "release_id": release["release_id"],
            "client_id": "test-client",
            "desired_manifest_hash": release["manifest_hash"],
            "installed": {"state": "unverified", "evidence_refs": []},
            "loaded": {"state": "unverified", "evidence_refs": []},
            "drift": False,
        }
        self.service.record_version_usage(
            {
                **usage,
                "phase": "start",
                "command_id": "video-usage-start",
                "idempotency_key": "video-usage-start",
            }
        )

        self.complete_gate_stage(
            video_task["task_id"],
            "creative",
            "douyin-copywriting-expert",
            "creative_package",
            scored(
                ["approved_topic", "verified_facts", "family_package_present"],
                ["creative_clarity", "family_compatibility"],
            ),
        )

        video_state = self.service.get_task(video_task["task_id"])
        accepted_creative_stage_id = next(
            stage["stage_run_id"]
            for stage in video_state["stages"]
            if stage["stage_key"] == "creative"
        )
        plan_stage = next(
            stage for stage in video_state["stages"] if stage["stage_key"] == "production_plan"
        )
        plan_claim = self.service.execute_command(
            self.command(
                video_task["task_id"],
                video_state["revision"],
                "claim_stage",
                {
                    "stage_run_id": plan_stage["stage_run_id"],
                    "client_id": "test-client",
                    "executor_id": "douyin-creative-video-expert",
                },
                "video-plan-claim",
            )
        )
        plan_artifact_ids = []
        for kind, filename in (
            ("design", "DESIGN.md"),
            ("storyboard", "STORYBOARD.md"),
            ("demo", "demo.html"),
        ):
            path = Path(video_state["workspace_path"]) / filename
            path.write_text(f"Approved creative-family plan: {filename}", encoding="utf-8")
            registered = self.service.register_artifact(
                {
                    "command_id": f"video-plan-{kind}",
                    "idempotency_key": f"video-plan-{kind}",
                    "task_id": video_task["task_id"],
                    "artifact_id": f"video-plan-{kind}",
                    "revision_no": 1,
                    "kind": kind,
                    "file_path": str(path),
                    "metadata": {"primary_skill": "douyin-creative-video-production"},
                    "source_refs": [candidate_id],
                }
            )
            plan_artifact_ids.append(registered["artifact_revision_id"])
        after_plan_artifacts = self.service.get_task(video_task["task_id"])
        submitted_plan = self.service.execute_command(
            self.command(
                video_task["task_id"],
                after_plan_artifacts["revision"],
                "submit_stage",
                {
                    "stage_run_id": plan_stage["stage_run_id"],
                    "attempt_id": plan_claim["attempt_id"],
                    "lease_id": plan_claim["lease_id"],
                    "fencing_token": plan_claim["fencing_token"],
                    "input_revision": plan_claim["input_revision"],
                    "artifact_revision_ids": plan_artifact_ids,
                },
                "video-plan-submit",
            )
        )
        with self.assertRaises(GovernanceError) as incomplete_plan:
            self.service.execute_command(
                self.command(
                    video_task["task_id"],
                    submitted_plan["task_revision"],
                    "record_approval",
                    {
                        "stage_run_id": plan_stage["stage_run_id"],
                        "artifact_revision_ids": plan_artifact_ids[:2],
                        "scope": "production_plan",
                        "decision": "approved",
                        "evidence_ref": "user-confirmation:incomplete-plan",
                    },
                    "video-plan-approval-incomplete",
                )
            )
        self.assertEqual(incomplete_plan.exception.code, "PLAN_ARTIFACT_SET_MISMATCH")
        accepted_plan = self.service.execute_command(
            self.command(
                video_task["task_id"],
                submitted_plan["task_revision"],
                "record_approval",
                {
                    "stage_run_id": plan_stage["stage_run_id"],
                    "artifact_revision_ids": plan_artifact_ids,
                    "scope": "production_plan",
                    "decision": "approved",
                    "evidence_ref": "user-confirmation:complete-plan",
                },
                "video-plan-approval-valid",
            )
        )
        self.assertEqual(accepted_plan["decision"], "approved")

        plan_change = self.service.execute_command(
            self.command(
                video_task["task_id"],
                accepted_plan["task_revision"],
                "request_change",
                {
                    "reason": "Revise one element of the approved production plan.",
                    "scope": "task",
                    "affected_artifact_revision_ids": [plan_artifact_ids[0]],
                    "instructions": "Update the plan and reconfirm all three current files.",
                },
                "video-plan-revision-request",
            )
        )
        self.assertEqual(
            plan_change["impacted_stages"],
            ["delivery", "production", "production_plan"],
        )
        after_plan_change = self.service.get_task(video_task["task_id"])
        creative_after_change = next(
            stage for stage in after_plan_change["stages"] if stage["stage_key"] == "creative"
        )
        self.assertEqual(creative_after_change["stage_run_id"], accepted_creative_stage_id)
        self.assertEqual(creative_after_change["status"], "accepted")
        self.assertIn(accepted_plan["approval_id"], plan_change["invalidated_approval_ids"])
        with self.assertRaises(GovernanceError) as stale_plan_approval:
            self.service.execute_command(
                self.command(
                    video_task["task_id"],
                    plan_change["task_revision"],
                    "record_approval",
                    {
                        "stage_run_id": plan_stage["stage_run_id"],
                        "artifact_revision_ids": plan_artifact_ids,
                        "scope": "production_plan",
                        "decision": "approved",
                        "evidence_ref": "user-confirmation:stale-plan",
                    },
                    "video-plan-stale-approval",
                )
            )
        self.assertEqual(
            stale_plan_approval.exception.code,
            "APPROVAL_STAGE_NOT_READY",
        )

        revised_state = self.service.get_task(video_task["task_id"])
        revised_plan_stage = next(
            stage
            for stage in revised_state["stages"]
            if stage["stage_key"] == "production_plan" and stage["status"] == "ready"
        )
        revised_claim = self.service.execute_command(
            self.command(
                video_task["task_id"],
                revised_state["revision"],
                "claim_stage",
                {
                    "stage_run_id": revised_plan_stage["stage_run_id"],
                    "client_id": "test-client",
                    "executor_id": "douyin-creative-video-expert",
                },
                "video-plan-revision-claim",
            )
        )
        revised_plan_artifact_ids = []
        for kind, filename in (
            ("design", "DESIGN-revised.md"),
            ("storyboard", "STORYBOARD-revised.md"),
            ("demo", "demo-revised.html"),
        ):
            path = Path(revised_state["workspace_path"]) / filename
            path.write_text(f"Revised approved plan: {filename}", encoding="utf-8")
            registered = self.service.register_artifact(
                {
                    "command_id": f"video-plan-revised-{kind}",
                    "idempotency_key": f"video-plan-revised-{kind}",
                    "task_id": video_task["task_id"],
                    "artifact_id": f"video-plan-revised-{kind}",
                    "revision_no": 1,
                    "kind": kind,
                    "file_path": str(path),
                    "metadata": {"primary_skill": "douyin-creative-video-production"},
                    "source_refs": [candidate_id],
                }
            )
            revised_plan_artifact_ids.append(registered["artifact_revision_id"])
        revised_artifact_state = self.service.get_task(video_task["task_id"])
        revised_submission = self.service.execute_command(
            self.command(
                video_task["task_id"],
                revised_artifact_state["revision"],
                "submit_stage",
                {
                    "stage_run_id": revised_plan_stage["stage_run_id"],
                    "attempt_id": revised_claim["attempt_id"],
                    "lease_id": revised_claim["lease_id"],
                    "fencing_token": revised_claim["fencing_token"],
                    "input_revision": revised_claim["input_revision"],
                    "artifact_revision_ids": revised_plan_artifact_ids,
                },
                "video-plan-revision-submit",
            )
        )
        revised_approval = self.service.execute_command(
            self.command(
                video_task["task_id"],
                revised_submission["task_revision"],
                "record_approval",
                {
                    "stage_run_id": revised_plan_stage["stage_run_id"],
                    "artifact_revision_ids": revised_plan_artifact_ids,
                    "scope": "production_plan",
                    "decision": "approved",
                    "evidence_ref": "user-confirmation:revised-plan",
                },
                "video-plan-revision-approval",
            )
        )
        self.assertEqual(revised_approval["decision"], "approved")

        delivery_artifact_id = self.complete_gate_stage(
            video_task["task_id"],
            "production",
            "douyin-creative-video-expert",
            "video_package",
            scored(
                ["current_plan_accepted", "capabilities_authorized", "output_files_readable"],
                ["audio_visual_quality", "brand_consistency"],
            ),
        )
        delivery_report_id = self.complete_gate_stage(
            video_task["task_id"],
            "delivery",
            "douyin-creative-video-expert",
            "delivery_report",
            scored(
                ["delivery_files_readable", "verification_evidence_present"],
                ["delivery_spec_match"],
            ),
        )
        close_state = self.service.get_task(video_task["task_id"])
        closed = self.service.execute_command(
            self.command(
                video_task["task_id"],
                close_state["revision"],
                "close_task",
                {
                    "delivery_artifact_revision_ids": [
                        delivery_artifact_id,
                        delivery_report_id,
                    ]
                },
                "video-task-close",
            )
        )
        self.assertEqual(closed["status"], "completed")
        self.assertEqual(closed["archive_status"], "pending")
        record_version_usage = self.service.record_version_usage

        def fail_version_usage(_: dict) -> dict:
            raise OSError("injected version-use logging failure")

        self.service.record_version_usage = fail_version_usage
        with self.assertRaises(OSError):
            self.service.record_version_usage(
                {
                    **usage,
                    "phase": "end",
                    "command_id": "video-usage-end",
                    "idempotency_key": "video-usage-end",
                }
            )
        after_log_failure = self.service.get_task(video_task["task_id"])
        self.assertEqual(after_log_failure["status"], "completed")
        self.assertEqual(after_log_failure["archive_status"], "pending")
        self.service.record_version_usage = record_version_usage
        self.service.record_version_usage(
            {
                **usage,
                "phase": "end",
                "command_id": "video-usage-end",
                "idempotency_key": "video-usage-end",
            }
        )
        archived = self.service.reconcile_archive(
            {
                "command_id": "video-archive-reconcile",
                "idempotency_key": "video-archive-reconcile",
                "task_id": video_task["task_id"],
            }
        )
        self.assertEqual(archived["archive_status"], "complete")
        topic_state = self.service.get_task(task["task_id"])
        revised_topic = self.service.execute_command(
            self.command(
                task["task_id"],
                topic_state["revision"],
                "request_change",
                {
                    "reason": "Update the confirmed topic after the original delivery.",
                    "scope": "task",
                    "affected_artifact_revision_ids": [candidate_id],
                    "instructions": "Reconfirm the updated topic before new work.",
                },
                "topic-change-after-approval",
            )
        )
        self.assertTrue(revised_topic["invalidated_approval_ids"])
        with self.assertRaises(GovernanceError) as stale_topic:
            self.service.create_task(
                {
                    "schema_version": "1.0.0",
                    "command_id": "video-from-stale-topic",
                    "idempotency_key": "video-from-stale-topic",
                    "brand_id": "sample-brand",
                    "goal": "Try to reuse the superseded topic.",
                    "scope_end": "A new video task",
                    "route_hint": "topic_to_video",
                    "source_refs": [candidate_id],
                }
            )
        self.assertEqual(stale_topic.exception.code, "PRECONDITION_MISSING")

    def test_release_snapshot_validation_and_backup_restore(self) -> None:
        task = self.create_task()
        release = self.service.create_release_candidate(
            {
                "command_id": "cmd-release-1",
                "idempotency_key": "release-1",
                "version": "4.0.0",
                "contract_version": "handoff-contract/1.0.0",
                "policy_version": "gates/1.0.0",
                "validation_refs": ["unit-test:test_release_snapshot_validation_and_backup_restore"],
                "compatibility": {
                    "previous_release_id": None,
                    "level": "MAJOR",
                    "migration_required": True,
                    "reason": "Initial local governance candidate.",
                },
            }
        )
        self.assertEqual(release["status"], "candidate")
        self.assertTrue(self.service.verify_release(release["release_id"])["valid"])
        diff = self.service.inspect_package_changes()
        self.assertEqual(diff["baseline_release_id"], release["release_id"])
        self.assertEqual(diff["changes"]["count"], 0)

        backup = self.root / "governance-backup.zip"
        self.assertTrue(self.service.backup_to(backup)["sha256"])

        restored_root = self.root / "restored"
        restored = GovernanceService(
            data_root=restored_root,
            workspace_root=self.root / "restored-workspace",
            package_root=PACKAGE_ROOT,
        )
        restore_result = restored.restore_from(backup)
        self.assertTrue(restore_result["restored"])
        self.assertEqual(restored.get_task(task["task_id"])["task_id"], task["task_id"])
        self.assertTrue(restored.verify_release(release["release_id"])["valid"])

    def test_restore_failure_keeps_current_database_and_snapshots(self) -> None:
        backup_source = self.service.create_release_candidate(
            {
                "command_id": "restore-source-release",
                "idempotency_key": "restore-source-release",
                "version": "4.1.0",
                "contract_version": "handoff-contract/1.0.0",
                "policy_version": "gates/1.0.0",
                "validation_refs": ["unit-test"],
                "compatibility": {
                    "previous_release_id": None,
                    "level": "MAJOR",
                    "migration_required": True,
                    "reason": "Restore failure test source.",
                },
            }
        )
        backup = self.root / "restore-source.zip"
        self.service.backup_to(backup)

        restored = GovernanceService(
            data_root=self.root / "existing-data",
            workspace_root=self.root / "existing-workspace",
            package_root=PACKAGE_ROOT,
        )
        existing_task = restored.create_task(
            {
                "schema_version": "1.0.0",
                "command_id": "existing-before-restore",
                "idempotency_key": "existing-before-restore",
                "brand_id": "existing-brand",
                "goal": "Keep the current database on failure.",
                "scope_end": "Existing state remains available",
                "route_hint": "bounded_ad_hoc",
                "source_refs": [],
            }
        )
        existing_release = restored.create_release_candidate(
            {
                "command_id": "existing-release-before-restore",
                "idempotency_key": "existing-release-before-restore",
                "version": "4.1.1",
                "contract_version": "handoff-contract/1.0.0",
                "policy_version": "gates/1.0.0",
                "validation_refs": ["unit-test"],
                "compatibility": {
                    "previous_release_id": None,
                    "level": "PATCH",
                    "migration_required": False,
                    "reason": "Preserve existing snapshot.",
                },
            }
        )
        existing_snapshots = set(restored.database.releases_path.iterdir())

        def fail_copy(_: Path, destination: Path) -> None:
            destination.write_bytes(b"incomplete staged database")
            raise OSError("injected database backup-copy failure")

        restored._copy_database_snapshot = fail_copy
        with self.assertRaises(OSError):
            restored.restore_from(backup)
        self.assertEqual(restored.get_task(existing_task["task_id"])["task_id"], existing_task["task_id"])
        self.assertTrue(restored.verify_release(existing_release["release_id"])["valid"])
        self.assertEqual(
            set(restored.database.releases_path.iterdir()),
            existing_snapshots,
        )
        with self.assertRaises(GovernanceError) as absent:
            restored.verify_release(backup_source["release_id"])
        self.assertEqual(absent.exception.code, "RELEASE_NOT_FOUND")

    def test_snapshot_detects_tampering(self) -> None:
        release = self.service.create_release_candidate(
            {
                "command_id": "cmd-release-2",
                "idempotency_key": "release-2",
                "version": "4.0.1",
                "contract_version": "handoff-contract/1.0.0",
                "policy_version": "gates/1.0.0",
                "validation_refs": ["unit-test"],
                "compatibility": {
                    "previous_release_id": None,
                    "level": "PATCH",
                    "migration_required": False,
                    "reason": "Test tamper detection.",
                },
            }
        )
        with self.service.database.read() as connection:
            row = connection.execute(
                "SELECT manifest_json, snapshot_path FROM version_releases WHERE release_id = ?",
                (release["release_id"],),
            ).fetchone()
        asset = json.loads(row["manifest_json"])["assets"][0]
        target = Path(row["snapshot_path"]) / "package" / asset["path"]
        target.write_bytes(target.read_bytes() + b"tamper")
        verification = self.service.verify_release(release["release_id"])
        self.assertFalse(verification["valid"])
        self.assertTrue(any("asset_hash_mismatch" in error for error in verification["errors"]))

    def test_removed_skill_flags_active_route_impact(self) -> None:
        package_root = self.root / "package"
        (package_root / "governance").mkdir(parents=True)
        (package_root / ".codebuddy-plugin").mkdir(parents=True)
        shutil.copy2(PACKAGE_ROOT / "governance" / "routes.json", package_root / "governance" / "routes.json")
        shutil.copy2(
            PACKAGE_ROOT / "governance" / "gate-policies.json",
            package_root / "governance" / "gate-policies.json",
        )
        capabilities_path = package_root / "governance" / "capabilities.json"
        shutil.copy2(PACKAGE_ROOT / "governance" / "capabilities.json", capabilities_path)
        shutil.copy2(
            PACKAGE_ROOT / ".codebuddy-plugin" / "plugin.json",
            package_root / ".codebuddy-plugin" / "plugin.json",
        )

        catalog = json.loads(capabilities_path.read_text(encoding="utf-8"))
        strategy_skill = next(
            entry
            for entry in catalog["entries"]
            if entry["owner_expert_id"] == "douyin-strategy-expert"
        )
        skill_path = package_root / "skills" / strategy_skill["skill_id"] / "SKILL.md"
        skill_path.parent.mkdir(parents=True)
        skill_path.write_text("Synthetic strategy Skill for drift test.", encoding="utf-8")

        isolated = GovernanceService(
            data_root=self.root / "isolated-data",
            workspace_root=self.root / "isolated-workspace",
            package_root=package_root,
        )
        isolated.create_release_candidate(
            {
                "command_id": "skill-removal-baseline",
                "idempotency_key": "skill-removal-baseline",
                "version": "4.2.1",
                "contract_version": "handoff-contract/1.0.0",
                "policy_version": "gates/1.0.0",
                "validation_refs": ["unit-test:removed-skill-impact"],
                "compatibility": {
                    "previous_release_id": None,
                    "level": "MAJOR",
                    "migration_required": True,
                    "reason": "Capture the synthetic package baseline.",
                },
            }
        )
        task = isolated.create_task(
            {
                "schema_version": "1.0.0",
                "command_id": "skill-removal-active-task",
                "idempotency_key": "skill-removal-active-task",
                "brand_id": "sample-brand",
                "goal": "Keep an active strategy route visible during Skill drift.",
                "scope_end": "Local dependency impact check",
                "route_hint": "brand_to_plan",
                "source_refs": [],
            }
        )
        skill_path.unlink()

        impact = isolated.inspect_package_changes()
        self.assertIn(skill_path.relative_to(package_root).as_posix(), impact["changes"]["removed"])
        self.assertIn("douyin-strategy-expert", impact["impact"]["experts"])
        self.assertIn("brand_to_plan", impact["impact"]["routes"])
        self.assertIn(
            task["task_id"],
            [active["task_id"] for active in impact["impact"]["active_tasks"]],
        )
        self.assertFalse(impact["impact"]["requires_manual_review"])

    def test_contract_version_usage_keeps_client_claims_distinct(self) -> None:
        task = self.create_task()
        release = self.service.create_release_candidate(
            {
                "command_id": "cmd-release-usage",
                "idempotency_key": "release-usage",
                "version": "4.0.2",
                "contract_version": "handoff-contract/1.0.0",
                "policy_version": "gates/1.0.0",
                "validation_refs": ["unit-test"],
                "compatibility": {
                    "previous_release_id": None,
                    "level": "PATCH",
                    "migration_required": False,
                    "reason": "Usage contract test.",
                },
            }
        )
        start = {
            "schema_version": "1.0.0",
            "task_id": task["task_id"],
            "release_id": release["release_id"],
            "client_id": "client-test",
            "phase": "start",
            "desired_manifest_hash": release["manifest_hash"],
            "installed": {
                "state": "verified",
                "manifest_hash": release["manifest_hash"],
                "evidence_refs": ["claimed-install-scan"],
            },
            "loaded": {"state": "unverified", "evidence_refs": []},
            "drift": False,
            "command_id": "cmd-usage-start",
            "idempotency_key": "usage-start",
        }
        result = self.service.record_version_usage(start)
        self.assertEqual(result, self.service.record_version_usage(start))
        with self.service.database.read() as connection:
            row = connection.execute(
                "SELECT installed_status, loaded_status FROM version_usages WHERE usage_id = ?",
                (result["usage_id"],),
            ).fetchone()
        self.assertEqual(row["installed_status"], "self_reported")
        self.assertEqual(row["loaded_status"], "unverified")

        end = {
            **start,
            "phase": "end",
            "command_id": "cmd-usage-end",
            "idempotency_key": "usage-end",
            "installed": {"state": "unverified", "evidence_refs": []},
            "loaded": {"state": "unverified", "evidence_refs": []},
        }
        self.assertEqual(self.service.record_version_usage(end)["phase"], "end")


if __name__ == "__main__":
    unittest.main()
