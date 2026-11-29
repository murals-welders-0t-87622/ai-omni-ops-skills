from __future__ import annotations

import getpass
import hashlib
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import tempfile
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from .database import Database, PACKAGE_ROOT, SCHEMA_VERSION


class GovernanceError(Exception):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": str(self), "details": self.details}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def request_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def json_value(value: str | None, fallback: Any) -> Any:
    return fallback if value is None else json.loads(value)


class GovernanceService:
    def __init__(
        self,
        data_root: Path | None = None,
        workspace_root: Path | None = None,
        package_root: Path | None = None,
    ) -> None:
        self.package_root = (package_root or PACKAGE_ROOT).resolve()
        self.workspace_root = (
            workspace_root
            or Path(
                os.environ.get(
                    "DOUYIN_WORKSPACE_ROOT",
                    str(Path.home() / "Documents" / "DouyinWorkspace"),
                )
            )
        ).expanduser().resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.database = Database(data_root)
        self.routes = self._read_json(self.package_root / "governance" / "routes.json")
        self.gate_policy = self._read_json(
            self.package_root / "governance" / "gate-policies.json"
        )
        plugin = self._read_json(
            self.package_root / ".codebuddy-plugin" / "plugin.json"
        )
        self.experts = {member["id"] for member in plugin.get("members", [])}
        self.actor_id = f"local:{getpass.getuser()}"
        self.route_map = {route["route_id"]: route for route in self.routes["routes"]}
        self._validate_catalogs()

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Unable to load governance input {path}: {exc}") from exc

    def _validate_catalogs(self) -> None:
        if len(self.route_map) != len(self.routes.get("routes", [])):
            raise RuntimeError("Route IDs must be unique.")
        if self.gate_policy.get("policy_status") != "draft_local":
            raise RuntimeError("Local gate policy must remain visibly marked as a draft.")
        for route in self.routes["routes"]:
            stage_keys = {stage["key"] for stage in route["stages"]}
            if len(stage_keys) != len(route["stages"]):
                raise RuntimeError(f"Duplicate stage key in route {route['route_id']}.")
            for stage in route["stages"]:
                for dependency in stage.get("depends_on", []):
                    if dependency not in stage_keys:
                        raise RuntimeError(
                            f"Unknown dependency {dependency} in "
                            f"{route['route_id']}.{stage['key']}."
                        )
                if (
                    stage["owner"] not in self.experts
                    and stage["owner"]
                    not in {
                        "selected_video_expert",
                        "responsible_artifact_expert",
                        "owners_from_impact_map",
                        "selected_capable_expert",
                    }
                ):
                    raise RuntimeError(
                        f"Unknown owner {stage['owner']} in "
                        f"{route['route_id']}.{stage['key']}."
                    )

    def _idempotent(
        self,
        scope: str,
        key: str,
        request: dict[str, Any],
        work: Callable[[Any], dict[str, Any]],
    ) -> dict[str, Any]:
        if not isinstance(key, str) or not key.strip():
            raise GovernanceError("INVALID_REQUEST", "idempotency_key is required.")
        digest = request_hash(request)
        with self.database.transaction() as connection:
            existing = connection.execute(
                """
                SELECT request_hash, response_json
                FROM idempotency_records
                WHERE scope = ? AND idempotency_key = ?
                """,
                (scope, key),
            ).fetchone()
            if existing:
                if existing["request_hash"] != digest:
                    raise GovernanceError(
                        "IDEMPOTENCY_CONFLICT",
                        "The idempotency key was already used with a different request.",
                    )
                return json.loads(existing["response_json"])

            response = work(connection)
            connection.execute(
                """
                INSERT INTO idempotency_records(
                    scope, idempotency_key, request_hash, response_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (scope, key, digest, canonical_json(response), utc_now()),
            )
            return response

    def create_task(self, request: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "schema_version",
            "command_id",
            "idempotency_key",
            "brand_id",
            "goal",
            "scope_end",
            "route_hint",
            "source_refs",
            "parent_id",
        }
        self._reject_unknown(request, allowed)
        if request.get("schema_version") != "1.0.0":
            raise GovernanceError("INVALID_SCHEMA", "schema_version must be 1.0.0.")
        for field in ("command_id", "brand_id", "goal", "scope_end"):
            if not isinstance(request.get(field), str) or not request[field].strip():
                raise GovernanceError("INVALID_REQUEST", f"{field} is required.")
        source_refs = request.get("source_refs")
        if not isinstance(source_refs, list) or any(
            not isinstance(value, str) or not value.strip() for value in source_refs
        ):
            raise GovernanceError(
                "INVALID_REQUEST", "source_refs must be an array of non-empty strings."
            )
        route_hint = request.get("route_hint", "bounded_ad_hoc")
        if not isinstance(route_hint, str) or not route_hint.strip():
            raise GovernanceError("INVALID_REQUEST", "route_hint must be a string.")
        route = self.route_map.get(route_hint)
        if not route:
            raise GovernanceError(
                "UNSUPPORTED_ROUTE", f"Unknown route: {route_hint}."
            )
        parent_id = request.get("parent_id")
        if parent_id is not None and (
            not isinstance(parent_id, str) or not parent_id.strip()
        ):
            raise GovernanceError("INVALID_REQUEST", "parent_id must be a string.")
        task_id = new_id("task")
        now = utc_now()
        day = datetime.now().astimezone().strftime("%Y-%m-%d")
        brand_folder = re.sub(r"[^A-Za-z0-9._-]+", "_", request["brand_id"]).strip(
            "._-"
        )
        if not brand_folder:
            raise GovernanceError("INVALID_REQUEST", "brand_id cannot form a safe path.")
        task_workspace = (
            self.workspace_root / brand_folder / day / task_id
        ).resolve()
        try:
            task_workspace.relative_to(self.workspace_root)
        except ValueError as exc:
            raise GovernanceError("PATH_OUTSIDE_WORKSPACE", "Unsafe task path.") from exc

        def work(connection: Any) -> dict[str, Any]:
            resolved_parent_id = parent_id
            resolved_content_family = None
            if parent_id:
                parent = connection.execute(
                    "SELECT brand_id FROM tasks WHERE task_id = ?", (parent_id,)
                ).fetchone()
                if not parent:
                    raise GovernanceError("PARENT_NOT_FOUND", "parent task not found.")
                if parent["brand_id"] != request["brand_id"]:
                    raise GovernanceError(
                        "BRAND_SCOPE_MISMATCH",
                        "A child task must belong to its parent's brand.",
                    )
            if route["route_id"] == "topic_to_video":
                topic_task_id, resolved_content_family = self._approved_topic_source(
                    connection, request["brand_id"], source_refs
                )
                if parent_id and parent_id != topic_task_id:
                    raise GovernanceError(
                        "PARENT_SOURCE_MISMATCH",
                        "The topic-to-video parent must own the approved topic source.",
                    )
                resolved_parent_id = topic_task_id
            task_workspace.mkdir(parents=True, exist_ok=False)
            connection.execute(
                """
                INSERT INTO tasks(
                    task_id, brand_id, goal, scope_end, route_id, route_version,
                    content_family, status, revision, archive_status, authority,
                    parent_id, workspace_path, source_refs_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'ready', 1, 'pending', 'local',
                    ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    request["brand_id"],
                    request["goal"],
                    request["scope_end"],
                    route["route_id"],
                    route["route_version"],
                    resolved_content_family,
                    resolved_parent_id,
                    str(task_workspace),
                    canonical_json(source_refs),
                    now,
                    now,
                ),
            )
            for index, stage in enumerate(route["stages"]):
                stage_id = f"{task_id}:{stage['key']}:g1"
                connection.execute(
                    """
                    INSERT INTO stage_runs(
                        stage_run_id, task_id, stage_key, generation,
                        owner_expert_id, status, dependencies_json, requires_json,
                        produces_json, work_mode, approval_mode, input_revision,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (
                        stage_id,
                        task_id,
                        stage["key"],
                        stage["owner"],
                        "ready" if index == 0 else "pending",
                        canonical_json(stage.get("depends_on", [])),
                        canonical_json(stage.get("requires", [])),
                        canonical_json(stage.get("produces", [])),
                        stage.get("work_mode", "expert_work"),
                        stage.get("approval"),
                        now,
                        now,
                    ),
                )
            self._insert_event(
                connection,
                task_id,
                request["command_id"],
                "task.created",
                0,
                1,
                {
                    "route_id": route["route_id"],
                    "route_version": route["route_version"],
                    "source_refs": source_refs,
                },
            )
            return self._task_summary(connection, task_id)

        try:
            return self._idempotent(
                "task.create:" + self.actor_id,
                request["idempotency_key"],
                request,
                work,
            )
        except Exception:
            if task_workspace.exists():
                shutil.rmtree(task_workspace, ignore_errors=True)
            raise

    @staticmethod
    def _approved_topic_source(
        connection: Any, brand_id: str, source_refs: list[str]
    ) -> tuple[str, str]:
        matched_task_families: dict[str, str] = {}
        for source_ref in source_refs:
            artifact = connection.execute(
                """
                SELECT a.artifact_revision_id, a.kind, a.task_id, a.metadata_json,
                    t.brand_id
                FROM artifacts a
                JOIN tasks t ON t.task_id = a.task_id
                WHERE a.artifact_revision_id = ?
                """,
                (source_ref,),
            ).fetchone()
            if not artifact:
                continue
            if artifact["brand_id"] != brand_id:
                raise GovernanceError(
                    "BRAND_SCOPE_MISMATCH",
                    "Approved topic source belongs to a different brand.",
                )
            if artifact["kind"] != "topic_candidate":
                continue
            topics_stage = connection.execute(
                """
                SELECT output_artifact_revision_ids_json, status
                FROM stage_runs
                WHERE task_id = ? AND stage_key = 'topics'
                ORDER BY generation DESC LIMIT 1
                """,
                (artifact["task_id"],),
            ).fetchone()
            approvals = connection.execute(
                """
                SELECT a.artifact_revision_ids_json
                FROM approvals a
                JOIN stage_runs s ON s.stage_run_id = a.stage_run_id
                WHERE a.task_id = ? AND a.scope = 'selected_topic'
                  AND a.decision = 'approved' AND s.stage_key = 'topic_confirmation'
                  AND s.status = 'accepted'
                """,
                (artifact["task_id"],),
            ).fetchall()
            if (
                topics_stage
                and topics_stage["status"] == "accepted"
                and source_ref
                in json_value(topics_stage["output_artifact_revision_ids_json"], [])
                and any(
                    source_ref in json_value(row["artifact_revision_ids_json"], [])
                    for row in approvals
                )
                and json_value(artifact["metadata_json"], {}).get("content_family")
            ):
                matched_task_families[artifact["task_id"]] = json_value(
                    artifact["metadata_json"], {}
                )["content_family"]
        if len(matched_task_families) == 1:
            return next(iter(matched_task_families.items()))
        if len(matched_task_families) > 1:
            raise GovernanceError(
                "AMBIGUOUS_APPROVED_TOPIC",
                "A video task must identify exactly one approved topic source.",
            )
        raise GovernanceError(
            "PRECONDITION_MISSING",
            "topic_to_video requires a current, approved topic_candidate revision in source_refs.",
            {"missing_inputs": ["approved_topic_revision"]},
        )

    def get_task(self, task_id: str) -> dict[str, Any]:
        with self.database.read() as connection:
            task = connection.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if not task:
                raise GovernanceError("TASK_NOT_FOUND", f"Task {task_id} not found.")
            result = dict(task)
            result["source_refs"] = json_value(result.pop("source_refs_json"), [])
            stages = connection.execute(
                """
                SELECT * FROM stage_runs
                WHERE task_id = ?
                ORDER BY rowid
                """,
                (task_id,),
            ).fetchall()
            result["stages"] = [self._stage_dict(row) for row in stages]
            artifacts = connection.execute(
                "SELECT * FROM artifacts WHERE task_id = ? ORDER BY created_at",
                (task_id,),
            ).fetchall()
            result["artifacts"] = [self._artifact_dict(row) for row in artifacts]
            result["contract_artifacts"] = [
                self._artifact_contract(
                    row,
                    result["brand_id"],
                    Path(row["local_path"]),
                    available=self._artifact_matches_disk(row),
                )
                for row in artifacts
            ]
            approvals = connection.execute(
                "SELECT * FROM approvals WHERE task_id = ? ORDER BY created_at",
                (task_id,),
            ).fetchall()
            result["approvals"] = [
                {
                    **dict(row),
                    "artifact_revision_ids": json_value(
                        row["artifact_revision_ids_json"], []
                    ),
                }
                for row in approvals
            ]
            usages = connection.execute(
                """
                SELECT u.*, r.package_version, r.manifest_hash, r.status AS release_status
                FROM version_usages u
                JOIN version_releases r ON r.release_id = u.release_id
                WHERE u.task_id = ? ORDER BY u.started_at
                """,
                (task_id,),
            ).fetchall()
            result["version_usages"] = [dict(row) for row in usages]
            gates = connection.execute(
                "SELECT * FROM gate_results WHERE task_id = ? ORDER BY created_at",
                (task_id,),
            ).fetchall()
            result["gate_results"] = [
                {
                    **dict(row),
                    "assessment": json_value(row["assessment_json"], {}),
                }
                for row in gates
            ]
            events = connection.execute(
                """
                SELECT event_seq, event_id, kind, from_revision, to_revision,
                       actor_id, payload_json, created_at
                FROM domain_events WHERE task_id = ? ORDER BY event_seq
                """,
                (task_id,),
            ).fetchall()
            result["events"] = [
                {
                    **dict(row),
                    "payload": json_value(row["payload_json"], {}),
                }
                for row in events
            ]
            result["execution_traces"] = self._execution_traces(connection, task_id)
            from tooling.topic_gateway import list_calls
            result["tool_calls"] = list_calls(connection, task_id)
            return result

    def task_context(self, task_id: str) -> dict[str, Any]:
        task = self.get_task(task_id)
        latest = {}
        for stage in task["stages"]:
            if stage["stage_key"] not in latest or stage["generation"] > latest[stage["stage_key"]]["generation"]:
                latest[stage["stage_key"]] = stage
        next_stage = next(
            (
                stage
                for stage in latest.values()
                if stage["status"] != "accepted"
            ),
            None,
        )
        return {
            "task_id": task_id,
            "revision": task["revision"],
            "status": task["status"],
            "archive_status": task["archive_status"],
            "authority": task["authority"],
            "route_id": task["route_id"],
            "route_version": task["route_version"],
            "current_stage": next_stage,
            "workspace_path": task["workspace_path"],
            "artifact_revisions": [
                {
                    "artifact_revision_id": item["artifact_revision_id"],
                    "kind": item["kind"],
                    "sha256": item["sha256"],
                    "local_path": item["local_path"],
                }
                for item in task["artifacts"]
            ],
            "execution_traces": task["execution_traces"],
            "tool_calls": task["tool_calls"],
            "stage_contract": self.stage_contract(task_id),
        }

    def stage_contract(self, task_id: str, stage_run_id: str | None = None) -> dict[str, Any]:
        from .assessment_contract import BOUNDED_GUIDANCE, SCHEMA, template
        task = self.get_task(task_id)
        latest = {}
        for stage in task["stages"]:
            if stage["stage_key"] not in latest or stage["generation"] > latest[stage["stage_key"]]["generation"]:
                latest[stage["stage_key"]] = stage
        if stage_run_id:
            stage = next((s for s in latest.values() if s["stage_run_id"] == stage_run_id), None)
            if stage is None:
                raise GovernanceError("STAGE_NOT_FOUND", "Use a current stage belonging to this task.")
        else:
            stage = next((s for s in latest.values() if s["status"] != "accepted"), None)
        result = {
            "task_id": task_id, "task_revision": task["revision"],
            "task_status": task["status"],
            "completion_rule": "All current stages must be accepted before close_task. submitted is not accepted.",
            "artifact_rule": "Use a new immutable absolute file path per revision; register the actual deliverable, not only metadata.",
        }
        if stage is None:
            return {**result, "all_stages_accepted": True, "next_action": "close_task"}
        policy_key = f"{task['route_id']}.{stage['stage_key']}"
        policy = self.gate_policy["stages"].get(policy_key)
        if policy is None:
            raise GovernanceError("GATE_POLICY_MISSING", f"No gate policy for {policy_key}.")
        if stage["status"] in ("blocked", "changes_requested"):
            workflow = ["request_change", "ops_task_context"]
        elif stage["status"] == "pending":
            workflow = ["wait_for_dependencies"]
        elif stage["status"] == "accepted":
            workflow = ["ops_task_context"]
        elif stage["work_mode"] == "user_approval" or stage["status"] == "waiting_approval":
            workflow = ["record_approval"]
        else:
            workflow = []
            if stage["status"] == "ready":
                workflow.append("claim_stage")
            if stage["status"] in ("ready", "running"):
                workflow.append("submit_stage")
            workflow.extend(
                ["record_approval"] if policy.get("approval_required") else
                ["ops_assessment_check", "register gate_assessment with a new absolute path", "evaluate_stage"]
            )
        return {
            **result, "all_stages_accepted": False,
            "stage_run_id": stage["stage_run_id"], "stage_status": stage["status"],
            "owner_expert_id": stage["owner_expert_id"], "scope_end": task["scope_end"],
            "stage_guidance": BOUNDED_GUIDANCE.get(stage["stage_key"], {})
            if task["route_id"] == "bounded_ad_hoc" else {},
            "input_revision": stage["input_revision"], "requires": stage["requires"],
            "produces": stage["produces"], "policy_key": policy_key,
            "policy": policy, "assessment_schema": SCHEMA,
            "assessment_template": template(stage, self.gate_policy, policy),
            "approval_required": bool(policy.get("approval_required") or stage["work_mode"] == "user_approval"),
            "workflow": workflow,
            "recovery_guidance": (
                "For an assessment interpretation error, use request_change with scope=workflow, "
                "a reason, instructions and affected_artifact_revision_ids linked to the current stage. "
                "This creates new stage generations and preserves the rejected assessment. "
                "It does not approve content or authorize new business actions."
            ) if stage["status"] in ("blocked", "changes_requested") else None,
            "template_is_evidence": False,
        }

    def assessment_check(self, task_id: str, stage_run_id: str, assessment_json: str) -> dict[str, Any]:
        contract = self.stage_contract(task_id, stage_run_id)
        if not isinstance(assessment_json, str):
            raise GovernanceError("INVALID_REQUEST", "assessment_json must be a JSON string.")
        try:
            assessment = json.loads(assessment_json)
        except ValueError:
            raise GovernanceError("ASSESSMENT_INVALID", "Assessment must be valid JSON.",
                                  {"path": "$", "expected_type": "object"}) from None
        score, incomplete = self._validate_assessment(
            contract["policy"], assessment, stage_run_id, contract["input_revision"],
        )
        return {
            "structure_valid": True, "policy_valid": True,
            "task_id": task_id, "stage_run_id": stage_run_id,
            "task_revision": contract["task_revision"], "input_revision": contract["input_revision"],
            "declared_hard_checks_all_passed": all(c["passed"] for c in assessment["hard_checks"]),
            "declared_quality_score": score, "quality_incomplete": incomplete,
            "approval_required": contract["approval_required"],
            "evidence_truth_verified": False, "stage_transition_performed": False,
        }

    def list_tasks(self, limit: int = 100) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 500))
        with self.database.read() as connection:
            rows = connection.execute(
                """
                SELECT task_id, brand_id, goal, scope_end, route_id, status,
                       revision, archive_status, created_at, updated_at
                FROM tasks ORDER BY created_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def record_execution_event(
        self, request: dict[str, Any], *, source_level: str = "local_manual"
    ) -> dict[str, Any]:
        self._reject_unknown(
            request,
            {
                "schema_version", "command_id", "idempotency_key", "task_id",
                "invocation_id", "parent_invocation_id", "recovery_for_invocation_id",
                "recovery_method", "stage_run_id", "subject_kind", "subject_id",
                "event_type", "attempt_no", "error_code", "error_message",
                "evidence_refs",
            },
        )
        if request.get("schema_version") != "1.0.0":
            raise GovernanceError("INVALID_SCHEMA", "schema_version must be 1.0.0.")
        for field in ("command_id", "task_id", "invocation_id", "subject_id"):
            if not isinstance(request.get(field), str) or not request[field].strip():
                raise GovernanceError("INVALID_REQUEST", f"{field} is required.")
        for field in (
            "parent_invocation_id", "recovery_for_invocation_id", "recovery_method",
            "stage_run_id", "error_code", "error_message",
        ):
            value = request.get(field)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise GovernanceError("INVALID_REQUEST", f"{field} must be a non-empty string.")
        if request.get("subject_kind") not in ("expert", "skill"):
            raise GovernanceError("INVALID_REQUEST", "subject_kind must be expert or skill.")
        if self._is_tool_subject(request["subject_id"]):
            raise GovernanceError(
                "TOOL_IS_NOT_SKILL", "Use the guarded tool ledger, not expert/Skill events."
            )
        if request.get("event_type") not in ("started", "succeeded", "failed"):
            raise GovernanceError("INVALID_REQUEST", "Unsupported execution event_type.")
        if type(request.get("attempt_no")) is not int or request["attempt_no"] < 1:
            raise GovernanceError("INVALID_REQUEST", "attempt_no must be a positive integer.")
        refs = request.get("evidence_refs")
        if not isinstance(refs, list) or any(
            not isinstance(ref, str) or not ref.strip() for ref in refs
        ):
            raise GovernanceError("INVALID_REQUEST", "evidence_refs must be an array of strings.")
        if request["event_type"] == "failed" and not request.get("error_message"):
            raise GovernanceError("INVALID_REQUEST", "A failure requires error_message.")
        if request["event_type"] != "failed" and (
            request.get("error_message") or request.get("error_code")
        ):
            raise GovernanceError("INVALID_REQUEST", "Only failures can carry an error.")
        if bool(request.get("recovery_for_invocation_id")) != bool(request.get("recovery_method")):
            raise GovernanceError(
                "INVALID_REQUEST", "Recovery requires both a failed invocation and a method."
            )
        if source_level not in ("local_manual", "workbuddy_tool_reported"):
            raise GovernanceError("INVALID_REQUEST", "Unsupported execution evidence source.")

        def work(connection: Any) -> dict[str, Any]:
            task = connection.execute(
                "SELECT task_id FROM tasks WHERE task_id = ?", (request["task_id"],)
            ).fetchone()
            if task is None:
                raise GovernanceError("TASK_NOT_FOUND", "Task not found.")
            stage_id = request.get("stage_run_id")
            if stage_id and not connection.execute(
                "SELECT 1 FROM stage_runs WHERE task_id = ? AND stage_run_id = ?",
                (request["task_id"], stage_id),
            ).fetchone():
                raise GovernanceError("STAGE_NOT_FOUND", "Stage is not part of this task.")
            previous = connection.execute(
                """
                SELECT * FROM execution_events
                WHERE task_id = ? AND invocation_id = ? ORDER BY rowid
                """,
                (request["task_id"], request["invocation_id"]),
            ).fetchall()
            if request["event_type"] == "started":
                if previous:
                    raise GovernanceError("EXECUTION_CONFLICT", "Invocation already started.")
                if request.get("parent_invocation_id") == request["invocation_id"]:
                    raise GovernanceError("EXECUTION_CONFLICT", "Invocation cannot parent itself.")
                if request.get("parent_invocation_id") and not connection.execute(
                    """
                    SELECT 1 FROM execution_events
                    WHERE task_id = ? AND invocation_id = ? AND event_type = 'started'
                    """,
                    (request["task_id"], request["parent_invocation_id"]),
                ).fetchone():
                    raise GovernanceError("EXECUTION_NOT_FOUND", "Parent invocation not found.")
                recovery_id = request.get("recovery_for_invocation_id")
                if recovery_id and not connection.execute(
                    """
                    SELECT 1 FROM execution_events
                    WHERE task_id = ? AND invocation_id = ? AND event_type = 'failed'
                    """,
                    (request["task_id"], recovery_id),
                ).fetchone():
                    raise GovernanceError("RECOVERY_TARGET_INVALID", "Recovery target must have failed.")
            else:
                if not previous or previous[0]["event_type"] != "started":
                    raise GovernanceError("EXECUTION_NOT_FOUND", "Invocation has not started.")
                if len(previous) != 1:
                    raise GovernanceError("EXECUTION_CONFLICT", "Invocation already has a result.")
                start = previous[0]
                for field in (
                    "subject_kind", "subject_id", "stage_run_id", "attempt_no",
                    "parent_invocation_id", "recovery_for_invocation_id", "recovery_method",
                ):
                    if start[field] != request.get(field):
                        raise GovernanceError("EXECUTION_CONFLICT", f"{field} differs from start.")
            event_id = new_id("execution")
            now = utc_now()
            connection.execute(
                """
                INSERT INTO execution_events(
                    event_id, task_id, invocation_id, parent_invocation_id,
                    recovery_for_invocation_id, stage_run_id, subject_kind, subject_id,
                    event_type, attempt_no, error_code, error_message, recovery_method,
                    evidence_refs_json, source_level, command_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id, request["task_id"], request["invocation_id"],
                    request.get("parent_invocation_id"), request.get("recovery_for_invocation_id"),
                    stage_id, request["subject_kind"], request["subject_id"],
                    request["event_type"], request["attempt_no"], request.get("error_code"),
                    request.get("error_message"), request.get("recovery_method"),
                    canonical_json(refs), source_level, request["command_id"], now,
                ),
            )
            return {
                "event_id": event_id,
                "task_id": request["task_id"],
                "invocation_id": request["invocation_id"],
                "event_type": request["event_type"],
                "source_level": source_level,
                "created_at": now,
            }

        return self._idempotent(
            "execution.event:" + request["task_id"],
            request.get("idempotency_key"),
            request,
            work,
        )

    @staticmethod
    def _execution_traces(connection: Any, task_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM execution_events"
        params: tuple[str, ...] = ()
        if task_id is not None:
            query += " WHERE task_id = ?"
            params = (task_id,)
        rows = connection.execute(query + " ORDER BY rowid", params).fetchall()
        traces: dict[tuple[str, str], dict[str, Any]] = {}
        for row in rows:
            key = (row["task_id"], row["invocation_id"])
            if row["event_type"] == "started":
                traces[key] = {
                    "task_id": row["task_id"],
                    "invocation_id": row["invocation_id"],
                    "parent_invocation_id": row["parent_invocation_id"],
                    "recovery_for_invocation_id": row["recovery_for_invocation_id"],
                    "recovery_method": row["recovery_method"],
                    "stage_run_id": row["stage_run_id"],
                    "subject_kind": row["subject_kind"],
                    "subject_id": row["subject_id"],
                    "attempt_no": row["attempt_no"],
                    "status": "running_unverified",
                    "started_at": row["created_at"],
                    "ended_at": None,
                    "elapsed_seconds": None,
                    "error_code": None,
                    "error_message": None,
                    "evidence_refs": json_value(row["evidence_refs_json"], []),
                    "source_level": row["source_level"],
                    "recovered_by": [],
                }
            elif key in traces:
                trace = traces[key]
                trace["status"] = row["event_type"]
                trace["ended_at"] = row["created_at"]
                trace["error_code"] = row["error_code"]
                trace["error_message"] = row["error_message"]
                trace["evidence_refs"] += json_value(row["evidence_refs_json"], [])
                start_time = datetime.fromisoformat(trace["started_at"].replace("Z", "+00:00"))
                end_time = datetime.fromisoformat(row["created_at"].replace("Z", "+00:00"))
                trace["elapsed_seconds"] = max(0.0, round((end_time - start_time).total_seconds(), 2))
        for trace in traces.values():
            target = traces.get((trace["task_id"], trace["recovery_for_invocation_id"]))
            if target and target["status"] == "failed":
                target["recovered_by"].append({
                    "invocation_id": trace["invocation_id"],
                    "subject_kind": trace["subject_kind"],
                    "subject_id": trace["subject_id"],
                    "method": trace["recovery_method"],
                    "status": trace["status"],
                })
        for trace in traces.values():
            trace["excluded_from_metrics"] = GovernanceService._is_tool_subject(trace["subject_id"])
        return list(traces.values())

    @staticmethod
    def _is_tool_subject(subject_id: str) -> bool:
        return subject_id.startswith("mcp__") or subject_id in {
            "create_brand_growth_topic_library_item", "ops_topic_save",
            "ops_topic_verify", "ops_tool_call_list", "ops_stage_contract", "ops_assessment_check",
        }

    def execution_overview(self) -> list[dict[str, Any]]:
        with self.database.read() as connection:
            traces = self._execution_traces(connection)
        summary: dict[tuple[str, str], dict[str, Any]] = {}
        for trace in traces:
            if trace["excluded_from_metrics"]:
                continue
            key = (trace["subject_kind"], trace["subject_id"])
            item = summary.setdefault(key, {
                "subject_kind": key[0], "subject_id": key[1], "attempts": 0,
                "succeeded": 0, "failed": 0, "recovered": 0, "unreported": 0,
                "average_reported_seconds": None,
            })
            item["attempts"] += 1
            status = trace["status"]
            if status == "running_unverified":
                item["unreported"] += 1
            elif status == "succeeded":
                item["succeeded"] += 1
            else:
                item["failed"] += 1
                if any(recovery["status"] == "succeeded" for recovery in trace["recovered_by"]):
                    item["recovered"] += 1
            if trace["elapsed_seconds"] is not None:
                item.setdefault("_durations", []).append(trace["elapsed_seconds"])
        for item in summary.values():
            durations = item.pop("_durations", [])
            if durations:
                item["average_reported_seconds"] = round(sum(durations) / len(durations), 2)
        return sorted(summary.values(), key=lambda item: (item["subject_kind"], item["subject_id"]))

    def list_releases(self, limit: int = 100) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 500))
        with self.database.read() as connection:
            rows = connection.execute(
                "SELECT * FROM version_releases ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            result = []
            for row in rows:
                summary = self._release_summary(row)
                usage = connection.execute(
                    """
                    SELECT COUNT(*) AS usage_count,
                           MAX(started_at) AS last_used_at,
                           MAX(installed_status) AS installed_status,
                           MAX(loaded_status) AS loaded_status
                    FROM version_usages WHERE release_id = ?
                    """,
                    (row["release_id"],),
                ).fetchone()
                summary.update(dict(usage))
                result.append(summary)
            return result

    def inspect_package_changes(self) -> dict[str, Any]:
        assets = self._package_assets()
        source_revision = request_hash(
            [{"path": item["path"], "sha256": item["sha256"]} for item in assets]
        )
        with self.database.read() as connection:
            baseline = connection.execute(
                "SELECT * FROM version_releases ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
            active_tasks = connection.execute(
                """
                SELECT task_id, route_id, status FROM tasks
                WHERE status NOT IN ('completed', 'cancelled', 'failed')
                ORDER BY created_at DESC
                """
            ).fetchall()

        current_by_path = {item["path"]: item for item in assets}
        baseline_by_path: dict[str, dict[str, Any]] = {}
        if baseline:
            baseline_manifest = json.loads(baseline["manifest_json"])
            baseline_by_path = {
                item["path"]: item for item in baseline_manifest.get("assets", [])
            }
        added = sorted(set(current_by_path) - set(baseline_by_path))
        removed = sorted(set(baseline_by_path) - set(current_by_path))
        modified = sorted(
            path
            for path in set(current_by_path) & set(baseline_by_path)
            if current_by_path[path]["sha256"] != baseline_by_path[path]["sha256"]
        )
        changed_paths = added + removed + modified

        changed_experts: set[str] = set()
        unknown_impact: list[str] = []
        global_route_change = False
        for path in changed_paths:
            parts = Path(path).parts
            if len(parts) >= 2 and parts[0] == "agents":
                changed_experts.add(Path(parts[1]).stem)
            elif len(parts) >= 3 and parts[0] == "skills":
                skill_id = parts[1]
                entry = next(
                    (
                        item
                        for item in self._read_json(
                            self.package_root / "governance" / "capabilities.json"
                        )["entries"]
                        if item["skill_id"] == skill_id
                    ),
                    None,
                )
                if entry:
                    changed_experts.add(entry["owner_expert_id"])
                else:
                    unknown_impact.append(path)
            elif path in {
                "governance/routes.json",
                "governance/gate-policies.json",
                "governance/capabilities.json",
            }:
                global_route_change = True
            elif parts[0] not in {"tooling"}:
                unknown_impact.append(path)

        impacted_routes = set()
        for route in self.routes["routes"]:
            for stage in route["stages"]:
                owner = stage["owner"]
                if (
                    global_route_change
                    or owner in changed_experts
                    or (owner == "selected_video_expert" and any(
                        expert.endswith("-video-expert") for expert in changed_experts
                    ))
                    or (owner == "responsible_artifact_expert" and changed_experts)
                ):
                    impacted_routes.add(route["route_id"])
        if unknown_impact and not impacted_routes:
            impacted_routes.update(route["route_id"] for route in self.routes["routes"])
        active_impacts = [
            dict(task)
            for task in active_tasks
            if task["route_id"] in impacted_routes or unknown_impact
        ]
        return {
            "source_revision": source_revision,
            "asset_count": len(assets),
            "baseline_release_id": baseline["release_id"] if baseline else None,
            "baseline_version": baseline["package_version"] if baseline else None,
            "changes": {
                "added": added,
                "modified": modified,
                "removed": removed,
                "count": len(changed_paths),
            },
            "impact": {
                "experts": sorted(changed_experts),
                "routes": sorted(impacted_routes),
                "active_tasks": active_impacts,
                "unknown_paths": sorted(set(unknown_impact)),
                "requires_manual_review": bool(unknown_impact),
            },
        }

    def register_artifact(self, request: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "command_id",
            "idempotency_key",
            "task_id",
            "artifact_id",
            "revision_no",
            "kind",
            "file_path",
            "mime_type",
            "metadata",
            "source_refs",
        }
        self._reject_unknown(request, allowed)
        for field in ("command_id", "task_id", "artifact_id", "kind", "file_path"):
            if not isinstance(request.get(field), str) or not request[field].strip():
                raise GovernanceError("INVALID_REQUEST", f"{field} is required.")
        revision_no = request.get("revision_no")
        if not isinstance(revision_no, int) or revision_no < 1:
            raise GovernanceError("INVALID_REQUEST", "revision_no must be >= 1.")
        source_refs = request.get("source_refs", [])
        metadata = request.get("metadata", {})
        if not isinstance(source_refs, list) or any(
            not isinstance(ref, str) or not ref.strip() for ref in source_refs
        ):
            raise GovernanceError("INVALID_REQUEST", "source_refs must be strings.")
        if not isinstance(metadata, dict):
            raise GovernanceError("INVALID_REQUEST", "metadata must be an object.")

        with self.database.read() as connection:
            task = connection.execute(
                "SELECT brand_id, workspace_path FROM tasks WHERE task_id = ?",
                (request["task_id"],),
            ).fetchone()
        if not task:
            raise GovernanceError("TASK_NOT_FOUND", "Task not found.")
        workspace = Path(task["workspace_path"]).resolve()
        path = Path(os.path.abspath(Path(request["file_path"]).expanduser()))
        self._require_safe_file(path, workspace)
        digest = self._sha256(path)
        byte_length = path.stat().st_size
        mime_type = request.get("mime_type") or mimetypes.guess_type(path.name)[0]
        if not mime_type:
            mime_type = "application/octet-stream"
        artifact_revision_id = f"{request['artifact_id']}:r{revision_no}"
        now = utc_now()

        def work(connection: Any) -> dict[str, Any]:
            current = connection.execute(
                """
                SELECT COALESCE(MAX(revision_no), 0) AS revision_no
                FROM artifacts WHERE artifact_id = ? AND task_id = ?
                """,
                (request["artifact_id"], request["task_id"]),
            ).fetchone()["revision_no"]
            if revision_no != current + 1:
                raise GovernanceError(
                    "ARTIFACT_REVISION_CONFLICT",
                    "Artifact revisions must be appended sequentially.",
                    {"expected_revision_no": current + 1},
                )
            connection.execute(
                """
                INSERT INTO artifacts(
                    artifact_revision_id, artifact_id, revision_no, task_id, kind,
                    local_path, sha256, byte_length, mime_type, metadata_json,
                    source_refs_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    artifact_revision_id,
                    request["artifact_id"],
                    revision_no,
                    request["task_id"],
                    request["kind"],
                    str(path),
                    digest,
                    byte_length,
                    mime_type,
                    canonical_json(metadata),
                    canonical_json(source_refs),
                    now,
                ),
            )
            old_revision, new_revision = self._bump_event(
                connection,
                request["task_id"],
                request["command_id"],
                "artifact.registered",
                {
                    "artifact_revision_id": artifact_revision_id,
                    "kind": request["kind"],
                    "sha256": digest,
                },
            )
            return {
                "artifact_revision_id": artifact_revision_id,
                "task_id": request["task_id"],
                "revision_no": revision_no,
                "sha256": digest,
                "byte_length": byte_length,
                "mime_type": mime_type,
                "contract_artifact": self._artifact_contract(
                    {
                        "artifact_revision_id": artifact_revision_id,
                        "artifact_id": request["artifact_id"],
                        "revision_no": revision_no,
                        "task_id": request["task_id"],
                        "kind": request["kind"],
                        "sha256": digest,
                        "byte_length": byte_length,
                        "mime_type": mime_type,
                        "source_refs_json": canonical_json(source_refs),
                    },
                    task["brand_id"],
                    path,
                    available=True,
                ),
                "task_revision": new_revision,
            }

        return self._idempotent(
            f"task:{request['task_id']}:artifact.register",
            request["idempotency_key"],
            request,
            work,
        )

    def execute_command(self, command: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "schema_version",
            "command_id",
            "idempotency_key",
            "task_id",
            "expected_revision",
            "action",
            "payload",
        }
        self._reject_unknown(command, allowed)
        if command.get("schema_version") != "1.0.0":
            raise GovernanceError("INVALID_SCHEMA", "schema_version must be 1.0.0.")
        for field in ("command_id", "idempotency_key", "task_id", "action"):
            if not isinstance(command.get(field), str) or not command[field].strip():
                raise GovernanceError("INVALID_REQUEST", f"{field} is required.")
        if not isinstance(command.get("expected_revision"), int):
            raise GovernanceError("INVALID_REQUEST", "expected_revision must be an integer.")
        payload = command.get("payload")
        if not isinstance(payload, dict):
            raise GovernanceError("INVALID_REQUEST", "payload must be an object.")
        handlers = {
            "claim_stage": self._claim_stage,
            "submit_stage": self._submit_stage,
            "evaluate_stage": self._evaluate_stage,
            "record_approval": self._record_approval,
            "request_change": self._request_change,
            "pause": self._pause_task,
            "cancel": self._cancel_task,
            "resume": self._resume_task,
            "close_task": self._close_task,
        }
        handler = handlers.get(command["action"])
        if not handler:
            raise GovernanceError(
                "UNSUPPORTED_ACTION", f"Unsupported local action: {command['action']}."
            )
        payload_fields = {
            "claim_stage": {"stage_run_id", "client_id", "executor_id"},
            "submit_stage": {
                "stage_run_id",
                "attempt_id",
                "lease_id",
                "fencing_token",
                "input_revision",
                "artifact_revision_ids",
            },
            "evaluate_stage": {"stage_run_id", "assessment_ref"},
            "record_approval": {
                "stage_run_id",
                "artifact_revision_ids",
                "scope",
                "decision",
                "evidence_ref",
            },
            "request_change": {
                "reason",
                "scope",
                "affected_artifact_revision_ids",
                "instructions",
            },
            "pause": {"reason"},
            "cancel": {"reason"},
            "resume": {"reason"},
            "close_task": {"delivery_artifact_revision_ids"},
        }[command["action"]]
        if set(payload) != payload_fields:
            raise GovernanceError(
                "INVALID_REQUEST",
                "payload fields must match the shared command schema.",
                {
                    "missing": sorted(payload_fields - set(payload)),
                    "unexpected": sorted(set(payload) - payload_fields),
                },
            )
        return self._idempotent(
            f"task:{command['task_id']}:command",
            command["idempotency_key"],
            command,
            lambda connection: handler(connection, command),
        )

    def _claim_stage(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        if task["status"] in ("paused", "cancelled", "completed", "failed"):
            raise GovernanceError(
                "INVALID_TASK_STATE",
                f"A task with status {task['status']} cannot claim a stage.",
            )
        stage = self._stage(connection, command["task_id"], command["payload"])
        executor_id = command["payload"].get("executor_id")
        client_id = command["payload"].get("client_id")
        if not isinstance(client_id, str) or not client_id.strip():
            raise GovernanceError("INVALID_REQUEST", "client_id is required.")
        self._assert_executor(task, stage["owner_expert_id"], executor_id)
        now = utc_now()
        connection.execute(
            """
            UPDATE execution_leases SET revoked_at = ?
            WHERE stage_run_id = ? AND revoked_at IS NULL
              AND expires_at <= ?
            """,
            (now, stage["stage_run_id"], now),
        )
        active = connection.execute(
            """
            SELECT lease_id FROM execution_leases
            WHERE stage_run_id = ? AND revoked_at IS NULL AND expires_at > ?
            """,
            (stage["stage_run_id"], now),
        ).fetchone()
        if active:
            raise GovernanceError("STAGE_ALREADY_CLAIMED", "Stage has an active lease.")
        if stage["status"] != "ready":
            raise GovernanceError("STAGE_NOT_READY", "Only a ready stage can be claimed.")
        if stage["work_mode"] == "user_approval":
            raise GovernanceError(
                "USER_APPROVAL_REQUIRED", "This stage waits for user approval, not execution."
            )
        self._assert_dependencies_accepted(connection, stage, command["task_id"])
        expires = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z")
        previous = connection.execute(
            """
            SELECT COALESCE(MAX(attempt_no), 0) AS attempt_no
            FROM execution_attempts WHERE stage_run_id = ?
            """,
            (stage["stage_run_id"],),
        ).fetchone()["attempt_no"]
        attempt_id = new_id("attempt")
        lease_id = new_id("lease")
        fencing_token = stage["fencing_token"] + 1
        connection.execute(
            """
            INSERT INTO execution_attempts(
                attempt_id, stage_run_id, attempt_no, client_id, started_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (attempt_id, stage["stage_run_id"], previous + 1, client_id, now),
        )
        connection.execute(
            """
            INSERT INTO execution_leases(
                lease_id, stage_run_id, attempt_id, client_id, executor_id,
                fencing_token, acquired_at, expires_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lease_id,
                stage["stage_run_id"],
                attempt_id,
                client_id,
                executor_id,
                fencing_token,
                now,
                expires,
            ),
        )
        connection.execute(
            """
            UPDATE stage_runs SET status = 'running', lease_id = ?,
                fencing_token = ?, lease_expires_at = ?, client_id = ?,
                executor_id = ?, current_attempt_id = ?, updated_at = ?
            WHERE stage_run_id = ?
            """,
            (
                lease_id,
                fencing_token,
                expires,
                client_id,
                executor_id,
                attempt_id,
                now,
                stage["stage_run_id"],
            ),
        )
        old_revision, new_revision = self._bump_event(
            connection,
            command["task_id"],
            command["command_id"],
            "stage.claimed",
            {
                "stage_run_id": stage["stage_run_id"],
                "attempt_id": attempt_id,
                "lease_id": lease_id,
                "fencing_token": fencing_token,
            },
        )
        self._sync_task_status(connection, command["task_id"])
        return {
            "task_id": command["task_id"],
            "stage_run_id": stage["stage_run_id"],
            "attempt_id": attempt_id,
            "lease_id": lease_id,
            "fencing_token": fencing_token,
            "input_revision": stage["input_revision"],
            "expires_at": expires,
            "task_revision": new_revision,
        }

    def _submit_stage(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        payload = command["payload"]
        stage = self._stage(connection, command["task_id"], payload)
        if stage["status"] != "running":
            raise GovernanceError("STAGE_NOT_RUNNING", "Only a running stage can submit.")
        if payload.get("input_revision") != stage["input_revision"]:
            raise GovernanceError("INPUT_REVISION_CONFLICT", "Stage input revision is stale.")
        artifact_ids = payload.get("artifact_revision_ids")
        if not isinstance(artifact_ids, list) or not artifact_ids:
            raise GovernanceError("INVALID_REQUEST", "At least one artifact is required.")
        artifacts = self._artifacts_for_task(
            connection, command["task_id"], artifact_ids
        )
        if len(artifacts) != len(set(artifact_ids)):
            raise GovernanceError("ARTIFACT_NOT_FOUND", "One or more artifacts are missing.")
        lease = connection.execute(
            """
            SELECT * FROM execution_leases
            WHERE lease_id = ? AND stage_run_id = ? AND attempt_id = ?
              AND fencing_token = ? AND revoked_at IS NULL
            """,
            (
                payload.get("lease_id"),
                stage["stage_run_id"],
                payload.get("attempt_id"),
                payload.get("fencing_token"),
            ),
        ).fetchone()
        if not lease or lease["expires_at"] <= utc_now():
            raise GovernanceError("LEASE_EXPIRED", "A current stage lease is required.")
        if lease["client_id"] != stage["client_id"]:
            raise GovernanceError("LEASE_HOLDER_MISMATCH", "Lease holder does not match.")
        now = utc_now()
        next_status = "waiting_approval" if stage["approval_mode"] else "submitted"
        connection.execute(
            """
            UPDATE stage_runs SET status = ?, output_artifact_revision_ids_json = ?,
                lease_id = NULL, lease_expires_at = NULL, updated_at = ?
            WHERE stage_run_id = ?
            """,
            (
                next_status,
                canonical_json(artifact_ids),
                now,
                stage["stage_run_id"],
            ),
        )
        connection.execute(
            """
            UPDATE execution_leases SET revoked_at = ?
            WHERE lease_id = ? AND revoked_at IS NULL
            """,
            (now, lease["lease_id"]),
        )
        connection.execute(
            """
            UPDATE execution_attempts SET ended_at = ?, outcome = 'submitted'
            WHERE attempt_id = ?
            """,
            (now, lease["attempt_id"]),
        )
        _, new_revision = self._bump_event(
            connection,
            command["task_id"],
            command["command_id"],
            "stage.submitted",
            {
                "stage_run_id": stage["stage_run_id"],
                "attempt_id": lease["attempt_id"],
                "artifact_revision_ids": artifact_ids,
                "approval_required": bool(stage["approval_mode"]),
            },
        )
        self._sync_task_status(connection, command["task_id"])
        return {
            "task_id": task["task_id"],
            "stage_run_id": stage["stage_run_id"],
            "status": next_status,
            "task_revision": new_revision,
        }

    def _evaluate_stage(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        payload = command["payload"]
        stage = self._stage(connection, command["task_id"], payload)
        if stage["status"] != "submitted":
            raise GovernanceError("STAGE_NOT_SUBMITTED", "Stage must be submitted first.")
        policy_key = f"{task['route_id']}.{stage['stage_key']}"
        policy = self.gate_policy["stages"].get(policy_key)
        if not policy:
            raise GovernanceError("GATE_POLICY_MISSING", f"No gate policy for {policy_key}.")
        assessment_ref = payload.get("assessment_ref")
        if not isinstance(assessment_ref, str) or not assessment_ref:
            raise GovernanceError("INVALID_REQUEST", "assessment_ref is required.")
        assessment = self._load_assessment(connection, task["task_id"], assessment_ref)
        if policy.get("approval_required"):
            raise GovernanceError(
                "USER_APPROVAL_REQUIRED",
                "This stage can only pass after revision-bound user approval.",
            )
        score, incomplete_quality = self._validate_assessment(
            policy,
            assessment,
            stage["stage_run_id"],
            stage["input_revision"],
        )
        threshold = float(self.gate_policy["default_quality_threshold"])
        hard_pass = all(item["passed"] for item in assessment["hard_checks"])
        if not hard_pass:
            verdict = "blocked"
            stage_status = "blocked"
        elif incomplete_quality or (score is not None and score < threshold):
            verdict = "changes_requested"
            stage_status = "changes_requested"
        else:
            verdict = "accepted"
            stage_status = "accepted"
        now = utc_now()
        result_id = new_id("gate")
        connection.execute(
            """
            INSERT INTO gate_results(
                gate_result_id, task_id, stage_run_id, verdict, score, threshold,
                assessment_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result_id,
                task["task_id"],
                stage["stage_run_id"],
                verdict,
                score,
                threshold if score is not None else None,
                canonical_json(assessment),
                now,
            ),
        )
        connection.execute(
            "UPDATE stage_runs SET status = ?, updated_at = ? WHERE stage_run_id = ?",
            (stage_status, now, stage["stage_run_id"]),
        )
        _, new_revision = self._bump_event(
            connection,
            task["task_id"],
            command["command_id"],
            "stage.evaluated",
            {
                "stage_run_id": stage["stage_run_id"],
                "gate_result_id": result_id,
                "verdict": verdict,
                "score": score,
                "threshold": threshold if score is not None else None,
            },
        )
        if verdict == "accepted":
            self._advance_ready_stages(connection, task["task_id"], new_revision)
        self._sync_task_status(connection, task["task_id"])
        return {
            "task_id": task["task_id"],
            "stage_run_id": stage["stage_run_id"],
            "verdict": verdict,
            "score": score,
            "threshold": threshold if score is not None else None,
            "task_revision": new_revision,
            "evidence_truth_verified": False,
            "evaluation_basis": "Registered assessment assertions and configured gate policy; not independent fact verification.",
        }

    def _record_approval(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        payload = command["payload"]
        stage = self._stage(connection, command["task_id"], payload)
        if not stage["approval_mode"]:
            raise GovernanceError("APPROVAL_NOT_REQUIRED", "This stage has no approval gate.")
        if stage["work_mode"] == "user_approval":
            allowed_statuses = {"ready"}
        else:
            allowed_statuses = {"waiting_approval"}
        if stage["status"] not in allowed_statuses:
            raise GovernanceError(
                "APPROVAL_STAGE_NOT_READY",
                "Stage is not at its user approval point.",
            )
        decision = payload.get("decision")
        if decision not in ("approved", "rejected"):
            raise GovernanceError("INVALID_REQUEST", "decision must be approved or rejected.")
        scope = payload.get("scope")
        if not isinstance(scope, str) or not scope:
            raise GovernanceError("INVALID_REQUEST", "scope is required.")
        evidence_ref = payload.get("evidence_ref")
        if not isinstance(evidence_ref, str) or not evidence_ref.strip():
            raise GovernanceError("INVALID_REQUEST", "evidence_ref is required.")
        revision_ids = payload.get("artifact_revision_ids")
        if not isinstance(revision_ids, list) or not revision_ids:
            raise GovernanceError("INVALID_REQUEST", "approval must bind artifact revisions.")
        artifacts = self._artifacts_for_task(connection, task["task_id"], revision_ids)
        if len(artifacts) != len(set(revision_ids)):
            raise GovernanceError("ARTIFACT_NOT_FOUND", "Approval artifact was not found.")
        policy_key = f"{task['route_id']}.{stage['stage_key']}"
        policy = self.gate_policy["stages"].get(policy_key, {})
        approved_content_family = None
        if stage["stage_key"] == "topic_confirmation":
            if len(artifacts) != 1 or artifacts[0]["kind"] != "topic_candidate":
                raise GovernanceError(
                    "TOPIC_APPROVAL_REQUIRES_CANDIDATE",
                    "Topic confirmation must bind one topic_candidate revision.",
                )
            topics_stage = connection.execute(
                """
                SELECT * FROM stage_runs
                WHERE task_id = ? AND stage_key = 'topics'
                ORDER BY generation DESC LIMIT 1
                """,
                (task["task_id"],),
            ).fetchone()
            if (
                not topics_stage
                or topics_stage["status"] != "accepted"
                or artifacts[0]["artifact_revision_id"]
                not in json_value(
                    topics_stage["output_artifact_revision_ids_json"], []
                )
            ):
                raise GovernanceError(
                    "TOPIC_NOT_IN_ACCEPTED_STAGE_OUTPUT",
                    "The selected topic revision must be an output of the accepted topics stage.",
                )
            metadata = json_value(artifacts[0]["metadata_json"], {})
            if not metadata.get("content_family"):
                raise GovernanceError(
                    "CONTENT_FAMILY_REQUIRED",
                    "Topic candidate metadata must specify content_family.",
                )
            if task["content_family"] and task["content_family"] != metadata["content_family"]:
                raise GovernanceError(
                    "CONTENT_FAMILY_MISMATCH",
                    "Topic candidate family does not match the task.",
                )
            approved_content_family = metadata["content_family"]
        elif stage["stage_key"] == "production_plan":
            expected_kinds = {"design", "storyboard", "demo"}
            kinds = {artifact["kind"] for artifact in artifacts}
            latest = self._latest_artifacts_for_kinds(
                connection, task["task_id"], expected_kinds
            )
            latest_ids = {artifact["artifact_revision_id"] for artifact in latest}
            submitted_ids = set(
                json_value(stage["output_artifact_revision_ids_json"], [])
            )
            if (
                kinds != expected_kinds
                or set(revision_ids) != latest_ids
                or not latest_ids.issubset(submitted_ids)
            ):
                raise GovernanceError(
                    "PLAN_ARTIFACT_SET_MISMATCH",
                    "Approval must bind the current DESIGN, STORYBOARD, and demo revisions.",
                    {"expected_kinds": sorted(expected_kinds)},
                )
        elif policy.get("interaction_mode") != "user_approval":
            raise GovernanceError("APPROVAL_POLICY_INVALID", "Unsupported approval stage.")

        approval_id = new_id("approval")
        now = utc_now()
        connection.execute(
            """
            INSERT INTO approvals(
                approval_id, task_id, stage_run_id, scope, decision,
                artifact_revision_ids_json, evidence_ref, actor_id, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                approval_id,
                task["task_id"],
                stage["stage_run_id"],
                scope,
                decision,
                canonical_json(sorted(revision_ids)),
                evidence_ref,
                self.actor_id,
                now,
            ),
        )
        next_status = "accepted" if decision == "approved" else "changes_requested"
        connection.execute(
            """
            UPDATE stage_runs SET status = ?, output_artifact_revision_ids_json = ?,
                updated_at = ?
            WHERE stage_run_id = ?
            """,
            (
                next_status,
                canonical_json(revision_ids),
                now,
                stage["stage_run_id"],
            ),
        )
        if decision == "approved" and approved_content_family:
            connection.execute(
                "UPDATE tasks SET content_family = ? WHERE task_id = ?",
                (approved_content_family, task["task_id"]),
            )
        _, new_revision = self._bump_event(
            connection,
            task["task_id"],
            command["command_id"],
            "approval.recorded",
            {
                "approval_id": approval_id,
                "stage_run_id": stage["stage_run_id"],
                "scope": scope,
                "decision": decision,
                "artifact_revision_ids": sorted(revision_ids),
            },
        )
        if decision == "approved":
            self._advance_ready_stages(connection, task["task_id"], new_revision)
        self._sync_task_status(connection, task["task_id"])
        return {
            "approval_id": approval_id,
            "task_id": task["task_id"],
            "decision": decision,
            "task_revision": new_revision,
            "status": next_status,
        }

    def _pause_task(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        if task["status"] in ("completed", "cancelled"):
            raise GovernanceError("INVALID_TASK_STATE", "Terminal task cannot be paused.")
        reason = self._required_text(command["payload"], "reason")
        now = utc_now()
        connection.execute(
            """
            UPDATE execution_leases SET revoked_at = ?
            WHERE stage_run_id IN (
                SELECT stage_run_id FROM stage_runs
                WHERE task_id = ? AND status = 'running'
            ) AND revoked_at IS NULL
            """,
            (now, task["task_id"]),
        )
        connection.execute(
            """
            UPDATE execution_attempts SET ended_at = ?, outcome = 'interrupted'
            WHERE attempt_id IN (
                SELECT current_attempt_id FROM stage_runs
                WHERE task_id = ? AND status = 'running'
            ) AND ended_at IS NULL
            """,
            (now, task["task_id"]),
        )
        connection.execute(
            """
            UPDATE stage_runs SET status = 'ready', lease_id = NULL,
                lease_expires_at = NULL, client_id = NULL, executor_id = NULL,
                current_attempt_id = NULL, updated_at = ?
            WHERE task_id = ? AND status = 'running'
            """,
            (now, task["task_id"]),
        )
        connection.execute(
            "UPDATE tasks SET status = 'paused' WHERE task_id = ?",
            (task["task_id"],),
        )
        _, revision = self._bump_event(
            connection, task["task_id"], command["command_id"], "task.paused", {"reason": reason}
        )
        return {"task_id": task["task_id"], "status": "paused", "task_revision": revision}

    def _cancel_task(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        if task["status"] == "completed":
            raise GovernanceError("INVALID_TASK_STATE", "Completed task cannot be cancelled.")
        reason = self._required_text(command["payload"], "reason")
        now = utc_now()
        connection.execute(
            "UPDATE tasks SET status = 'cancelled' WHERE task_id = ?",
            (task["task_id"],),
        )
        connection.execute(
            """
            UPDATE execution_attempts SET ended_at = ?, outcome = 'cancelled'
            WHERE attempt_id IN (
                SELECT current_attempt_id FROM stage_runs WHERE task_id = ?
            ) AND ended_at IS NULL
            """,
            (now, task["task_id"]),
        )
        connection.execute(
            """
            UPDATE stage_runs SET status = 'cancelled', lease_id = NULL,
                lease_expires_at = NULL, client_id = NULL, executor_id = NULL,
                current_attempt_id = NULL, updated_at = ?
            WHERE task_id = ? AND status NOT IN ('accepted', 'superseded', 'cancelled')
            """,
            (now, task["task_id"]),
        )
        connection.execute(
            """
            UPDATE execution_leases SET revoked_at = ?
            WHERE stage_run_id IN (
                SELECT stage_run_id FROM stage_runs WHERE task_id = ?
            ) AND revoked_at IS NULL
            """,
            (now, task["task_id"]),
        )
        _, revision = self._bump_event(
            connection,
            task["task_id"],
            command["command_id"],
            "task.cancelled",
            {"reason": reason, "external_jobs_checked_separately": True},
        )
        return {"task_id": task["task_id"], "status": "cancelled", "task_revision": revision}

    def _resume_task(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        if task["status"] not in ("paused", "blocked", "waiting_approval"):
            raise GovernanceError("INVALID_TASK_STATE", "Task is not resumable.")
        self._required_text(command["payload"], "reason")
        _, revision = self._bump_event(
            connection,
            task["task_id"],
            command["command_id"],
            "task.resume_requested",
            {"reason": command["payload"]["reason"]},
        )
        connection.execute(
            "UPDATE tasks SET status = 'ready' WHERE task_id = ?",
            (task["task_id"],),
        )
        self._advance_ready_stages(connection, task["task_id"], revision)
        self._sync_task_status(connection, task["task_id"])
        updated = connection.execute(
            "SELECT status, revision FROM tasks WHERE task_id = ?", (task["task_id"],)
        ).fetchone()
        return {
            "task_id": task["task_id"],
            "status": updated["status"],
            "task_revision": updated["revision"],
        }

    def _close_task(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        stage_rows = connection.execute(
            """
            SELECT current.status
            FROM stage_runs current
            JOIN (
                SELECT stage_key, MAX(generation) AS generation
                FROM stage_runs
                WHERE task_id = ?
                GROUP BY stage_key
            ) latest
                ON latest.stage_key = current.stage_key
                AND latest.generation = current.generation
            WHERE current.task_id = ?
            """,
            (task["task_id"], task["task_id"]),
        ).fetchall()
        if not stage_rows or any(row["status"] != "accepted" for row in stage_rows):
            raise GovernanceError(
                "TASK_NOT_ACCEPTED",
                "Every route stage must be accepted before closing the task.",
            )
        artifact_ids = command["payload"].get("delivery_artifact_revision_ids")
        if not isinstance(artifact_ids, list) or not artifact_ids:
            raise GovernanceError(
                "INVALID_REQUEST", "delivery_artifact_revision_ids is required."
            )
        artifacts = self._artifacts_for_task(connection, task["task_id"], artifact_ids)
        if len(artifacts) != len(set(artifact_ids)):
            raise GovernanceError("ARTIFACT_NOT_FOUND", "Delivery artifact is missing.")
        for artifact in artifacts:
            if not self._artifact_matches_disk(artifact):
                raise GovernanceError(
                    "ARTIFACT_UNAVAILABLE",
                    "A delivery artifact is missing or has changed since registration.",
                    {"artifact_revision_id": artifact["artifact_revision_id"]},
                )
        connection.execute(
            "UPDATE tasks SET status = 'completed' WHERE task_id = ?",
            (task["task_id"],),
        )
        _, revision = self._bump_event(
            connection,
            task["task_id"],
            command["command_id"],
            "task.completed",
            {
                "delivery_artifact_revision_ids": sorted(artifact_ids),
                "archive_status": "pending",
            },
        )
        return {
            "task_id": task["task_id"],
            "status": "completed",
            "archive_status": "pending",
            "task_revision": revision,
        }

    def _request_change(self, connection: Any, command: dict[str, Any]) -> dict[str, Any]:
        task = self._checked_task(connection, command)
        if task["status"] in ("completed", "cancelled", "failed"):
            raise GovernanceError(
                "INVALID_TASK_STATE",
                "Create a related task to revise a terminal delivery.",
            )
        payload = command["payload"]
        reason = self._required_text(payload, "reason")
        instructions = self._required_text(payload, "instructions")
        scope = payload.get("scope")
        if scope not in ("task", "brand_profile", "shared_asset", "workflow"):
            raise GovernanceError("INVALID_REQUEST", "scope is not supported.")
        artifact_ids = payload.get("affected_artifact_revision_ids")
        if not isinstance(artifact_ids, list) or not artifact_ids:
            raise GovernanceError(
                "INVALID_REQUEST",
                "affected_artifact_revision_ids must contain at least one revision.",
            )
        artifacts = self._artifacts_for_task(connection, task["task_id"], artifact_ids)
        if len(artifacts) != len(set(artifact_ids)):
            raise GovernanceError("ARTIFACT_NOT_FOUND", "Affected artifact was not found.")

        rows = connection.execute(
            "SELECT * FROM stage_runs WHERE task_id = ? ORDER BY rowid",
            (task["task_id"],),
        ).fetchall()
        latest: dict[str, Any] = {}
        for row in rows:
            if row["stage_key"] not in latest or row["generation"] > latest[row["stage_key"]]["generation"]:
                latest[row["stage_key"]] = row
        impacted = {
            key
            for key, row in latest.items()
            if set(json_value(row["output_artifact_revision_ids_json"], []))
            & set(artifact_ids)
        }
        if not impacted:
            raise GovernanceError(
                "CHANGE_IMPACT_NOT_FOUND",
                "Affected revisions are not linked to a current stage output.",
            )
        changed = True
        while changed:
            changed = False
            for key, row in latest.items():
                dependencies = set(json_value(row["dependencies_json"], []))
                if key not in impacted and dependencies & impacted:
                    impacted.add(key)
                    changed = True

        impacted_stage_ids = {
            latest[key]["stage_run_id"] for key in impacted
        }
        invalidated_approvals = []
        for approval in connection.execute(
            "SELECT approval_id, stage_run_id, artifact_revision_ids_json FROM approvals WHERE task_id = ?",
            (task["task_id"],),
        ).fetchall():
            bound_ids = set(json_value(approval["artifact_revision_ids_json"], []))
            if (
                approval["stage_run_id"] in impacted_stage_ids
                or bound_ids & set(artifact_ids)
            ):
                invalidated_approvals.append(approval["approval_id"])

        _, revision = self._bump_event(
            connection,
            task["task_id"],
            command["command_id"],
            "task.change_requested",
            {
                "reason": reason,
                "instructions": instructions,
                "scope": scope,
                "affected_artifact_revision_ids": sorted(artifact_ids),
                "impacted_stages": sorted(impacted),
                "invalidated_approval_ids": sorted(invalidated_approvals),
            },
        )
        now = utc_now()
        new_stage_ids = []
        for key in sorted(impacted):
            current = latest[key]
            connection.execute(
                "UPDATE execution_leases SET revoked_at = ? WHERE stage_run_id = ? AND revoked_at IS NULL",
                (now, current["stage_run_id"]),
            )
            connection.execute(
                """
                UPDATE execution_attempts SET ended_at = ?, outcome = 'superseded'
                WHERE attempt_id = ? AND ended_at IS NULL
                """,
                (now, current["current_attempt_id"]),
            )
            connection.execute(
                """
                UPDATE stage_runs SET status = 'superseded', lease_id = NULL,
                    lease_expires_at = NULL, updated_at = ?
                WHERE stage_run_id = ?
                """,
                (now, current["stage_run_id"]),
            )
            dependencies = json_value(current["dependencies_json"], [])
            ready = all(
                dependency not in impacted
                and latest[dependency]["status"] == "accepted"
                for dependency in dependencies
            )
            next_generation = current["generation"] + 1
            next_id = f"{task['task_id']}:{key}:g{next_generation}"
            connection.execute(
                """
                INSERT INTO stage_runs(
                    stage_run_id, task_id, stage_key, generation, owner_expert_id,
                    status, dependencies_json, requires_json, produces_json,
                    work_mode, approval_mode, input_revision, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    next_id,
                    task["task_id"],
                    key,
                    next_generation,
                    current["owner_expert_id"],
                    "ready" if ready else "pending",
                    current["dependencies_json"],
                    current["requires_json"],
                    current["produces_json"],
                    current["work_mode"],
                    current["approval_mode"],
                    revision,
                    now,
                    now,
                ),
            )
            new_stage_ids.append(next_id)
        connection.execute(
            "UPDATE tasks SET status = 'ready' WHERE task_id = ?",
            (task["task_id"],),
        )
        self._advance_ready_stages(connection, task["task_id"], revision)
        self._sync_task_status(connection, task["task_id"])
        return {
            "task_id": task["task_id"],
            "task_revision": revision,
            "impacted_stages": sorted(impacted),
            "new_stage_run_ids": new_stage_ids,
            "invalidated_approval_ids": sorted(invalidated_approvals),
        }

    def record_version_usage(self, request: dict[str, Any]) -> dict[str, Any]:
        allowed = {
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
        }
        self._reject_unknown(request, allowed)
        if request.get("schema_version") != "1.0.0":
            raise GovernanceError("INVALID_SCHEMA", "schema_version must be 1.0.0.")
        for field in ("task_id", "release_id", "client_id", "phase"):
            if not isinstance(request.get(field), str) or not request[field].strip():
                raise GovernanceError("INVALID_REQUEST", f"{field} is required.")
        if request["phase"] not in ("start", "end", "drift"):
            raise GovernanceError("INVALID_REQUEST", "phase must be start, end, or drift.")
        desired_hash = request.get("desired_manifest_hash")
        if not isinstance(desired_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", desired_hash):
            raise GovernanceError(
                "INVALID_REQUEST", "desired_manifest_hash must be a SHA-256 digest."
            )
        if not isinstance(request.get("drift"), bool):
            raise GovernanceError("INVALID_REQUEST", "drift must be boolean.")

        states: dict[str, str] = {}
        for key in ("installed", "loaded"):
            state = request.get(key)
            if not isinstance(state, dict) or set(state) - {
                "state",
                "manifest_hash",
                "evidence_refs",
            }:
                raise GovernanceError("INVALID_REQUEST", f"{key} evidence is invalid.")
            status = state.get("state")
            refs = state.get("evidence_refs")
            if status not in ("verified", "unverified", "self_reported"):
                raise GovernanceError(
                    "INVALID_REQUEST", f"{key}.state is not supported."
                )
            if not isinstance(refs, list) or any(
                not isinstance(ref, str) or not ref.strip() for ref in refs
            ):
                raise GovernanceError(
                    "INVALID_REQUEST", f"{key}.evidence_refs must be strings."
                )
            supplied_hash = state.get("manifest_hash")
            if supplied_hash is not None and (
                not isinstance(supplied_hash, str)
                or not re.fullmatch(r"[a-f0-9]{64}", supplied_hash)
            ):
                raise GovernanceError(
                    "INVALID_REQUEST", f"{key}.manifest_hash must be a SHA-256 digest."
                )
            # Client claims are not independently verifiable in local mode.
            states[key] = (
                "unverified" if status == "unverified" else "self_reported"
            )

        idem_key = request.get("idempotency_key") or (
            f"usage:{request['task_id']}:{request['release_id']}:{request['phase']}"
        )
        command_id = request.get("command_id") or f"usage:{idem_key}"

        def work(connection: Any) -> dict[str, Any]:
            task = connection.execute(
                "SELECT task_id, revision FROM tasks WHERE task_id = ?",
                (request["task_id"],),
            ).fetchone()
            release = connection.execute(
                "SELECT * FROM version_releases WHERE release_id = ?",
                (request["release_id"],),
            ).fetchone()
            if not task:
                raise GovernanceError("TASK_NOT_FOUND", "Task not found.")
            if not release:
                raise GovernanceError("RELEASE_NOT_FOUND", "Release not found.")
            if desired_hash != release["manifest_hash"]:
                raise GovernanceError(
                    "MANIFEST_HASH_MISMATCH",
                    "desired_manifest_hash does not match the selected release.",
                )
            now = utc_now()
            existing = connection.execute(
                """
                SELECT * FROM version_usages
                WHERE task_id = ? AND release_id = ?
                """,
                (request["task_id"], request["release_id"]),
            ).fetchone()
            if request["phase"] == "start":
                if existing:
                    raise GovernanceError(
                        "USAGE_ALREADY_STARTED", "This release is already recorded for the task."
                    )
                usage_id = new_id("usage")
                connection.execute(
                    """
                    INSERT INTO version_usages(
                        usage_id, task_id, release_id, started_at, desired_revision
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        usage_id,
                        request["task_id"],
                        request["release_id"],
                        now,
                        desired_hash,
                    ),
                )
                connection.execute(
                    """
                    UPDATE version_usages
                    SET installed_status = ?, loaded_status = ?, evidence_json = ?
                    WHERE usage_id = ?
                    """,
                    (
                        states["installed"],
                        states["loaded"],
                        canonical_json(request),
                        usage_id,
                    ),
                )
                detail = {"usage_id": usage_id, "phase": "start"}
            else:
                if not existing:
                    raise GovernanceError(
                        "USAGE_NOT_STARTED", "Usage must be started before it can end."
                    )
                if request["phase"] == "end" and existing["ended_at"]:
                    raise GovernanceError("USAGE_ALREADY_ENDED", "Usage already ended.")
                connection.execute(
                    """
                    UPDATE version_usages
                    SET ended_at = CASE WHEN ? = 'end' THEN ? ELSE ended_at END,
                        installed_status = ?, loaded_status = ?, evidence_json = ?
                    WHERE usage_id = ?
                    """,
                    (
                        request["phase"],
                        now,
                        states["installed"],
                        states["loaded"],
                        canonical_json(request),
                        existing["usage_id"],
                    ),
                )
                detail = {
                    "usage_id": existing["usage_id"],
                    "phase": request["phase"],
                    "drift": request["drift"],
                }
            _, revision = self._bump_event(
                connection,
                request["task_id"],
                command_id,
                "version.usage_recorded",
                {
                    "release_id": request["release_id"],
                    "client_id": request["client_id"],
                    **detail,
                },
            )
            return {
                "task_id": request["task_id"],
                "release_id": request["release_id"],
                "task_revision": revision,
                **detail,
            }

        idempotent_request = {**request, "idempotency_key": idem_key}
        if "command_id" not in idempotent_request:
            idempotent_request["command_id"] = command_id
        return self._idempotent(
            f"task:{request['task_id']}:version.usage",
            idem_key,
            idempotent_request,
            work,
        )

    def reconcile_archive(self, request: dict[str, Any]) -> dict[str, Any]:
        allowed = {"command_id", "idempotency_key", "task_id"}
        self._reject_unknown(request, allowed)
        for field in ("command_id", "task_id"):
            if not isinstance(request.get(field), str) or not request[field].strip():
                raise GovernanceError("INVALID_REQUEST", f"{field} is required.")

        def work(connection: Any) -> dict[str, Any]:
            task = connection.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (request["task_id"],)
            ).fetchone()
            if not task:
                raise GovernanceError("TASK_NOT_FOUND", "Task not found.")
            if task["status"] != "completed":
                raise GovernanceError(
                    "TASK_NOT_COMPLETED", "Only completed tasks can be archived."
                )
            usages = connection.execute(
                "SELECT ended_at FROM version_usages WHERE task_id = ?",
                (request["task_id"],),
            ).fetchall()
            if not usages or any(not row["ended_at"] for row in usages):
                return {
                    "task_id": request["task_id"],
                    "archive_status": "pending",
                    "missing": ["completed_version_usage"],
                }
            artifacts = connection.execute(
                "SELECT * FROM artifacts WHERE task_id = ?", (request["task_id"],)
            ).fetchall()
            changed = [row["artifact_revision_id"] for row in artifacts if not self._artifact_matches_disk(row)]
            if changed:
                return {
                    "task_id": request["task_id"],
                    "archive_status": "pending",
                    "missing": ["verified_artifacts"],
                    "changed_artifact_revision_ids": changed,
                }
            connection.execute(
                "UPDATE tasks SET archive_status = 'complete' WHERE task_id = ?",
                (request["task_id"],),
            )
            _, revision = self._bump_event(
                connection,
                request["task_id"],
                request["command_id"],
                "task.archive_completed",
                {"artifact_count": len(artifacts), "version_usage_count": len(usages)},
            )
            return {
                "task_id": request["task_id"],
                "archive_status": "complete",
                "task_revision": revision,
            }

        return self._idempotent(
            f"task:{request['task_id']}:archive.reconcile",
            request["idempotency_key"],
            request,
            work,
        )

    def create_release_candidate(self, request: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "command_id",
            "idempotency_key",
            "version",
            "contract_version",
            "policy_version",
            "validation_refs",
            "compatibility",
        }
        self._reject_unknown(request, allowed)
        for field in ("command_id", "version", "contract_version", "policy_version"):
            if not isinstance(request.get(field), str) or not request[field].strip():
                raise GovernanceError("INVALID_REQUEST", f"{field} is required.")
        if not re.fullmatch(r"\d+\.\d+\.\d+", request["version"]):
            raise GovernanceError("INVALID_REQUEST", "version must use MAJOR.MINOR.PATCH.")
        validation_refs = request.get("validation_refs")
        if not isinstance(validation_refs, list) or any(
            not isinstance(item, str) or not item.strip() for item in validation_refs
        ):
            raise GovernanceError("INVALID_REQUEST", "validation_refs must be strings.")
        compatibility = request.get("compatibility")
        required_compatibility = {
            "previous_release_id",
            "level",
            "migration_required",
            "reason",
        }
        if (
            not isinstance(compatibility, dict)
            or set(compatibility) != required_compatibility
            or compatibility.get("level") not in {"PATCH", "MINOR", "MAJOR"}
            or not isinstance(compatibility.get("migration_required"), bool)
            or not isinstance(compatibility.get("reason"), str)
            or not compatibility["reason"].strip()
            or (
                compatibility.get("previous_release_id") is not None
                and not isinstance(compatibility["previous_release_id"], str)
            )
        ):
            raise GovernanceError("INVALID_REQUEST", "compatibility is invalid.")

        assets = self._package_assets()
        if not assets:
            raise GovernanceError("PACKAGE_EMPTY", "No eligible package assets were found.")
        route_version = self.routes.get("schema_version", "unknown")
        manifest = {
            "schema_version": "1.0.0",
            "release_id": "",
            "package_id": "douyin-fullflow-ops",
            "version": request["version"],
            "route_version": f"routes/{route_version}",
            "contract_version": request["contract_version"],
            "policy_version": request["policy_version"],
            "assets": assets,
            "validation_refs": validation_refs,
            "compatibility": compatibility,
        }
        manifest_hash = request_hash(manifest)
        release_id = f"release_{manifest_hash[:24]}"
        manifest["release_id"] = release_id
        manifest_hash = request_hash(manifest)
        release_id = f"release_{manifest_hash[:24]}"
        manifest["release_id"] = release_id
        manifest_json = canonical_json(manifest)
        manifest_hash = hashlib.sha256(manifest_json.encode("utf-8")).hexdigest()
        snapshot_path = self.database.releases_path / manifest_hash

        def work(connection: Any) -> dict[str, Any]:
            previous_id = compatibility["previous_release_id"]
            if previous_id and not connection.execute(
                "SELECT 1 FROM version_releases WHERE release_id = ?", (previous_id,)
            ).fetchone():
                raise GovernanceError("RELEASE_NOT_FOUND", "previous_release_id not found.")
            existing = connection.execute(
                "SELECT * FROM version_releases WHERE manifest_hash = ?",
                (manifest_hash,),
            ).fetchone()
            if existing:
                return self._release_summary(existing)

            self._write_release_snapshot(snapshot_path, manifest, manifest_hash)
            connection.execute(
                """
                INSERT INTO version_releases(
                    release_id, package_version, manifest_hash, snapshot_path,
                    manifest_json, status, created_at
                ) VALUES (?, ?, ?, ?, ?, 'candidate', ?)
                """,
                (
                    release_id,
                    request["version"],
                    manifest_hash,
                    str(snapshot_path),
                    manifest_json,
                    utc_now(),
                ),
            )
            return {
                "release_id": release_id,
                "version": request["version"],
                "manifest_hash": manifest_hash,
                "snapshot_path": str(snapshot_path),
                "status": "candidate",
                "asset_count": len(assets),
            }

        return self._idempotent(
            "version.release.create",
            request.get("idempotency_key"),
            request,
            work,
        )

    def verify_release(self, release_id: str) -> dict[str, Any]:
        with self.database.read() as connection:
            release = connection.execute(
                "SELECT * FROM version_releases WHERE release_id = ?", (release_id,)
            ).fetchone()
        if not release:
            raise GovernanceError("RELEASE_NOT_FOUND", "Release not found.")
        manifest = json.loads(release["manifest_json"])
        errors: list[str] = []
        snapshot = Path(release["snapshot_path"]).resolve()
        try:
            snapshot.relative_to(self.database.releases_path.resolve())
        except ValueError:
            errors.append("snapshot_path_outside_release_store")
        manifest_hash = hashlib.sha256(
            canonical_json(manifest).encode("utf-8")
        ).hexdigest()
        if manifest_hash != release["manifest_hash"]:
            errors.append("manifest_hash_mismatch")
        manifest_file = snapshot / "manifest.json"
        try:
            stored_manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            if canonical_json(stored_manifest) != canonical_json(manifest):
                errors.append("manifest_file_mismatch")
        except (OSError, json.JSONDecodeError):
            errors.append("manifest_file_unavailable")

        package_root = snapshot / "package"
        for asset in manifest.get("assets", []):
            asset_path = package_root / Path(asset["path"])
            try:
                self._require_safe_file(asset_path, package_root)
                if self._sha256(asset_path) != asset["sha256"]:
                    errors.append(f"asset_hash_mismatch:{asset['path']}")
            except (GovernanceError, OSError):
                errors.append(f"asset_unavailable:{asset['path']}")
        return {
            "release_id": release_id,
            "manifest_hash": release["manifest_hash"],
            "status": release["status"],
            "valid": not errors,
            "errors": errors,
            "asset_count": len(manifest.get("assets", [])),
        }

    def backup_to(self, destination: Path) -> dict[str, Any]:
        with self.database.exclusive():
            return self._backup_to_locked(destination)

    def _backup_to_locked(self, destination: Path) -> dict[str, Any]:
        destination = destination.expanduser().resolve()
        if destination == self.database.database_path.resolve():
            raise GovernanceError("INVALID_BACKUP_PATH", "Backup cannot overwrite the database.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name + ".tmp")
        if temporary.exists():
            temporary.unlink()
        try:
            with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
                with self.database.read() as source:
                    database_bytes = self._sqlite_backup_bytes(source)
                archive.writestr("governance.sqlite", database_bytes)
                for path in sorted(self.database.releases_path.rglob("*")):
                    if path.is_file() and not path.is_symlink():
                        archive.write(
                            path,
                            Path("releases") / path.relative_to(self.database.releases_path),
                        )
            temporary.replace(destination)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        return {
            "backup_path": str(destination),
            "byte_length": destination.stat().st_size,
            "sha256": self._sha256(destination),
        }

    def restore_from(self, source: Path) -> dict[str, Any]:
        with self.database.exclusive():
            return self._restore_from_locked(source)

    def _restore_from_locked(self, source: Path) -> dict[str, Any]:
        source = source.expanduser().resolve()
        if not source.is_file():
            raise GovernanceError("BACKUP_NOT_FOUND", "Backup file does not exist.")
        stage = self.database.data_root / f".restore-{uuid.uuid4().hex}"
        stage.mkdir(parents=True)
        restore_store = self.database.releases_path / f"restore-{uuid.uuid4().hex}"
        installed = False
        try:
            with zipfile.ZipFile(source, "r") as archive:
                members = archive.infolist()
                for member in members:
                    member_path = Path(member.filename)
                    if member_path.is_absolute() or ".." in member_path.parts:
                        raise GovernanceError("INVALID_BACKUP", "Backup contains an unsafe path.")
                    if member.filename != "governance.sqlite" and not member.filename.startswith(
                        "releases/"
                    ):
                        raise GovernanceError(
                            "INVALID_BACKUP", "Backup contains an unsupported entry."
                        )
                archive.extractall(stage)
            restored_db = stage / "governance.sqlite"
            if not restored_db.is_file():
                raise GovernanceError("INVALID_BACKUP", "Backup database is missing.")
            try:
                Database(stage)
            except (sqlite3.DatabaseError, RuntimeError) as exc:
                raise GovernanceError("INVALID_BACKUP", "Backup schema cannot be migrated.") from exc
            check = sqlite3.connect(restored_db)
            try:
                integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
                version = check.execute(
                    "SELECT COALESCE(MAX(version), 0) FROM schema_migrations"
                ).fetchone()[0]
                if integrity == "ok" and version == SCHEMA_VERSION:
                    release_rows = check.execute(
                        "SELECT release_id, manifest_hash FROM version_releases"
                    ).fetchall()
                    for release_row in release_rows:
                        check.execute(
                            "UPDATE version_releases SET snapshot_path = ? WHERE release_id = ?",
                            (
                                str(restore_store / release_row[1]),
                                release_row[0],
                            ),
                        )
                    check.commit()
            except sqlite3.DatabaseError as exc:
                raise GovernanceError("INVALID_BACKUP", "Backup database is invalid.") from exc
            finally:
                check.close()
            if integrity != "ok" or version != SCHEMA_VERSION:
                raise GovernanceError(
                    "INVALID_BACKUP",
                    "Backup database failed integrity or schema-version checks.",
                    {"integrity": integrity, "schema_version": version},
                )

            staged_releases = stage / "releases"
            for release_row in release_rows:
                snapshot = staged_releases / release_row[1]
                if not (snapshot / "manifest.json").is_file():
                    raise GovernanceError(
                        "INVALID_BACKUP",
                        "Backup is missing a registered release snapshot.",
                        {"release_id": release_row[0]},
                    )
            if staged_releases.exists():
                staged_releases.replace(restore_store)
            self._install_database_snapshot(restored_db)
            installed = True
            return {
                "restored": True,
                "database_path": str(self.database.database_path),
                "release_snapshots_restored": restore_store.exists(),
            }
        except zipfile.BadZipFile as exc:
            raise GovernanceError("INVALID_BACKUP", "Backup is not a valid ZIP archive.") from exc
        finally:
            shutil.rmtree(stage, ignore_errors=True)
            if not installed:
                shutil.rmtree(restore_store, ignore_errors=True)

    def _install_database_snapshot(self, snapshot_path: Path) -> None:
        destination = self.database.database_path
        temporary = self.database.data_root / f".restore-db-{uuid.uuid4().hex}.sqlite"
        try:
            self._copy_database_snapshot(snapshot_path, temporary)
            check = sqlite3.connect(temporary)
            try:
                integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                check.close()
            if integrity != "ok":
                raise GovernanceError(
                    "INVALID_BACKUP",
                    "Staged database failed its integrity check.",
                    {"integrity": integrity},
                )
            for suffix in ("-wal", "-shm"):
                Path(f"{destination}{suffix}").unlink(missing_ok=True)
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
            Path(f"{temporary}-wal").unlink(missing_ok=True)
            Path(f"{temporary}-shm").unlink(missing_ok=True)

    @staticmethod
    def _copy_database_snapshot(snapshot_path: Path, destination: Path) -> None:
        source = sqlite3.connect(snapshot_path)
        target = sqlite3.connect(destination)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()

    @staticmethod
    def _sqlite_backup_bytes(connection: Any) -> bytes:
        with tempfile.TemporaryDirectory() as temporary_directory:
            backup_path = Path(temporary_directory) / "governance.sqlite"
            target = sqlite3.connect(backup_path)
            try:
                connection.backup(target)
            finally:
                target.close()
            return backup_path.read_bytes()

    def _package_assets(self) -> list[dict[str, str]]:
        allowed_roots = ("agents", "skills", "references", "governance", "tooling")
        allowed_files = {
            ".codebuddy-plugin/plugin.json",
            "README.md",
            "VERSION.md",
            "CHANGELOG.md",
            "UPGRADE-GUIDE.md",
            "settings.json",
            ".mcp.json",
        }
        files: set[Path] = set()
        for root_name in allowed_roots:
            root = self.package_root / root_name
            if root.exists():
                files.update(path for path in root.rglob("*") if path.is_file())
        files.update(self.package_root / item for item in allowed_files)
        excluded_parts = {
            "__pycache__",
            ".git",
            "node_modules",
            "releases",
            "tests",
            "workbench",
        }
        assets: list[dict[str, str]] = []
        for path in sorted(files):
            if not path.exists() or path.is_symlink():
                continue
            relative = path.relative_to(self.package_root)
            if any(part in excluded_parts for part in relative.parts):
                continue
            if path.name.lower() in {".env", "credentials.json", "secrets.json"}:
                continue
            if path.suffix.lower() not in {".md", ".json", ".py", ".html", ".css", ".js", ".txt"}:
                continue
            kind = (
                "agent" if relative.parts[0] == "agents"
                else "skill" if relative.parts[0] == "skills"
                else "reference" if relative.parts[0] == "references"
                else "script" if relative.parts[0] == "tooling"
                else "config"
            )
            digest = self._sha256(path)
            assets.append(
                {
                    "asset_id": relative.as_posix(),
                    "path": relative.as_posix(),
                    "sha256": digest,
                    "kind": kind,
                    "revision": digest,
                }
            )
        return assets

    def _write_release_snapshot(
        self, snapshot_path: Path, manifest: dict[str, Any], manifest_hash: str
    ) -> None:
        if snapshot_path.exists():
            if self._snapshot_directory_matches(snapshot_path, manifest):
                return
            if snapshot_path.is_dir() and not snapshot_path.is_symlink():
                shutil.rmtree(snapshot_path)
            else:
                snapshot_path.unlink()
        temporary = snapshot_path.with_name(snapshot_path.name + f".tmp-{uuid.uuid4().hex}")
        package_root = temporary / "package"
        try:
            package_root.mkdir(parents=True)
            for asset in manifest["assets"]:
                source = self.package_root / Path(asset["path"])
                destination = package_root / Path(asset["path"])
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, destination)
                if self._sha256(destination) != asset["sha256"]:
                    raise GovernanceError(
                        "SNAPSHOT_CHANGED_DURING_COPY",
                        f"Package asset changed while snapshotting: {asset['path']}.",
                    )
            (temporary / "manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            snapshot_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                temporary.replace(snapshot_path)
            except PermissionError:
                if snapshot_path.exists() and self._snapshot_directory_matches(
                    snapshot_path, manifest
                ):
                    return
                try:
                    shutil.copytree(temporary, snapshot_path)
                except Exception:
                    if snapshot_path.is_dir():
                        shutil.rmtree(snapshot_path, ignore_errors=True)
                    raise
            if not self._snapshot_directory_matches(snapshot_path, manifest):
                raise GovernanceError(
                    "SNAPSHOT_VALIDATION_FAILED",
                    f"Snapshot validation failed for {manifest_hash}.",
                )
        finally:
            shutil.rmtree(temporary, ignore_errors=True)

    def _snapshot_directory_matches(
        self, snapshot_path: Path, manifest: dict[str, Any]
    ) -> bool:
        try:
            stored_manifest = json.loads(
                (snapshot_path / "manifest.json").read_text(encoding="utf-8")
            )
            if canonical_json(stored_manifest) != canonical_json(manifest):
                return False
            package_root = snapshot_path / "package"
            for asset in manifest["assets"]:
                path = package_root / Path(asset["path"])
                self._require_safe_file(path, package_root)
                if self._sha256(path) != asset["sha256"]:
                    return False
            return True
        except (OSError, KeyError, TypeError, json.JSONDecodeError, GovernanceError):
            return False

    @staticmethod
    def _release_summary(release: Any) -> dict[str, Any]:
        manifest = json.loads(release["manifest_json"])
        return {
            "release_id": release["release_id"],
            "version": release["package_version"],
            "manifest_hash": release["manifest_hash"],
            "snapshot_path": release["snapshot_path"],
            "status": release["status"],
            "asset_count": len(manifest.get("assets", [])),
        }

    def _checked_task(self, connection: Any, command: dict[str, Any]) -> Any:
        task = connection.execute(
            "SELECT * FROM tasks WHERE task_id = ?", (command["task_id"],)
        ).fetchone()
        if not task:
            raise GovernanceError("TASK_NOT_FOUND", "Task not found.")
        if task["authority"] != "local":
            raise GovernanceError(
                "AUTHORITY_MISMATCH",
                "This local recorder cannot mutate a server-authoritative task.",
            )
        expected = command["expected_revision"]
        if expected != task["revision"]:
            raise GovernanceError(
                "REVISION_CONFLICT",
                "Task revision changed; refresh context before retrying.",
                {"expected_revision": task["revision"]},
            )
        return task

    def _stage(self, connection: Any, task_id: str, payload: dict[str, Any]) -> Any:
        stage_id = payload.get("stage_run_id")
        if not isinstance(stage_id, str) or not stage_id:
            raise GovernanceError("INVALID_REQUEST", "stage_run_id is required.")
        row = connection.execute(
            "SELECT * FROM stage_runs WHERE task_id = ? AND stage_run_id = ?",
            (task_id, stage_id),
        ).fetchone()
        if not row:
            raise GovernanceError("STAGE_NOT_FOUND", "Stage run not found.")
        return row

    def _assert_executor(
        self, task: Any, owner: str, executor_id: Any
    ) -> None:
        if not isinstance(executor_id, str) or executor_id not in self.experts:
            raise GovernanceError("INVALID_EXECUTOR", "executor_id is not a registered expert.")
        expected = owner
        if owner == "selected_video_expert":
            family_owner = {
                "digital_human": "douyin-digital-human-video-expert",
                "drama": "douyin-drama-video-expert",
                "brand_promo": "douyin-brand-promo-video-expert",
                "explainer": "douyin-explainer-video-expert",
                "creative": "douyin-creative-video-expert",
            }.get(task["content_family"])
            if family_owner:
                expected = family_owner
        if owner in ("responsible_artifact_expert", "owners_from_impact_map", "selected_capable_expert"):
            return
        if executor_id != expected:
            raise GovernanceError(
                "EXECUTOR_MISMATCH",
                "Executor does not own this route stage.",
                {"expected_expert_id": expected},
            )

    def _assert_dependencies_accepted(
        self, connection: Any, stage: Any, task_id: str
    ) -> None:
        for dependency in json_value(stage["dependencies_json"], []):
            row = connection.execute(
                """
                SELECT status FROM stage_runs
                WHERE task_id = ? AND stage_key = ?
                ORDER BY generation DESC LIMIT 1
                """,
                (task_id, dependency),
            ).fetchone()
            if not row or row["status"] != "accepted":
                raise GovernanceError(
                    "PRECONDITION_MISSING",
                    f"Dependency {dependency} is not accepted.",
                    {"dependency": dependency},
                )

    def _advance_ready_stages(
        self, connection: Any, task_id: str, input_revision: int
    ) -> None:
        rows = connection.execute(
            "SELECT * FROM stage_runs WHERE task_id = ? ORDER BY rowid",
            (task_id,),
        ).fetchall()
        status_by_key = {
            row["stage_key"]: row["status"]
            for row in rows
            if row["generation"] == max(
                item["generation"] for item in rows if item["stage_key"] == row["stage_key"]
            )
        }
        for row in rows:
            if row["generation"] != max(
                item["generation"] for item in rows if item["stage_key"] == row["stage_key"]
            ):
                continue
            if row["status"] != "pending":
                continue
            dependencies = json_value(row["dependencies_json"], [])
            if all(status_by_key.get(dependency) == "accepted" for dependency in dependencies):
                connection.execute(
                    """
                    UPDATE stage_runs SET status = 'ready', input_revision = ?, updated_at = ?
                    WHERE stage_run_id = ?
                    """,
                    (input_revision, utc_now(), row["stage_run_id"]),
                )
                status_by_key[row["stage_key"]] = "ready"

    def _sync_task_status(self, connection: Any, task_id: str) -> None:
        task = connection.execute(
            "SELECT status FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if not task or task["status"] in ("paused", "cancelled", "completed", "failed"):
            return
        statuses = [
            row["status"]
            for row in connection.execute(
                "SELECT status FROM stage_runs WHERE task_id = ?", (task_id,)
            ).fetchall()
        ]
        if "blocked" in statuses:
            next_status = "blocked"
        elif "waiting_approval" in statuses:
            next_status = "waiting_approval"
        elif any(status in ("running", "submitted") for status in statuses):
            next_status = "running"
        elif "ready" in statuses:
            next_status = "ready" if not any(status == "accepted" for status in statuses) else "running"
        else:
            next_status = "running"
        connection.execute(
            "UPDATE tasks SET status = ? WHERE task_id = ?", (next_status, task_id)
        )

    def _bump_event(
        self,
        connection: Any,
        task_id: str,
        command_id: str,
        kind: str,
        payload: dict[str, Any],
    ) -> tuple[int, int]:
        task = connection.execute(
            "SELECT revision FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        if not task:
            raise GovernanceError("TASK_NOT_FOUND", "Task not found.")
        old_revision = task["revision"]
        new_revision = old_revision + 1
        now = utc_now()
        connection.execute(
            "UPDATE tasks SET revision = ?, updated_at = ? WHERE task_id = ?",
            (new_revision, now, task_id),
        )
        self._insert_event(
            connection,
            task_id,
            command_id,
            kind,
            old_revision,
            new_revision,
            payload,
        )
        return old_revision, new_revision

    def _insert_event(
        self,
        connection: Any,
        task_id: str,
        command_id: str,
        kind: str,
        from_revision: int,
        to_revision: int,
        payload: dict[str, Any],
    ) -> None:
        connection.execute(
            """
            INSERT INTO domain_events(
                event_id, task_id, command_id, kind, from_revision, to_revision,
                actor_id, payload_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id("event"),
                task_id,
                command_id,
                kind,
                from_revision,
                to_revision,
                self.actor_id,
                canonical_json(payload),
                utc_now(),
            ),
        )

    def _load_assessment(
        self, connection: Any, task_id: str, artifact_revision_id: str
    ) -> dict[str, Any]:
        artifact = connection.execute(
            """
            SELECT * FROM artifacts
            WHERE task_id = ? AND artifact_revision_id = ?
            """,
            (task_id, artifact_revision_id),
        ).fetchone()
        if not artifact or artifact["kind"] != "gate_assessment":
            raise GovernanceError(
                "ASSESSMENT_NOT_FOUND",
                "assessment_ref must reference a registered gate_assessment artifact.",
            )
        if not self._artifact_matches_disk(artifact):
            raise GovernanceError("ARTIFACT_UNAVAILABLE", "Assessment file changed or is missing.")
        try:
            assessment = json.loads(Path(artifact["local_path"]).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise GovernanceError("ASSESSMENT_INVALID", "Assessment must be valid JSON.") from exc
        if not isinstance(assessment, dict):
            raise GovernanceError("ASSESSMENT_INVALID", "Assessment must be a JSON object.")
        return assessment

    def _validate_assessment(
        self,
        policy: dict[str, Any],
        assessment: dict[str, Any],
        stage_run_id: str,
        input_revision: int,
    ) -> tuple[float | None, bool]:
        from .assessment_contract import SCHEMA, shape_errors
        required_fields = set(SCHEMA["required"])
        keys = set(assessment) if isinstance(assessment, dict) else set()
        issues = shape_errors(assessment)
        if issues:
            # region debug-point A:assessment-contract
            import os
            import urllib.request
            debug_url = os.environ.get("DOUYIN_DEBUG_URL", "")
            if debug_url.startswith("http://127.0.0.1:"):
                try:
                    urllib.request.urlopen(urllib.request.Request(
                        debug_url, data=json.dumps({
                            "sessionId": "topic-mcp-schema",
                            "runId": os.environ.get("DOUYIN_DEBUG_RUN", "gate-pre"),
                            "hypothesisId": "A", "msg": "[DEBUG] gate contract mismatch",
                            "data": {"missing": sorted(required_fields - keys),
                                     "unexpected": sorted(keys - required_fields),
                                     "paths": [item["path"] for item in issues]},
                        }).encode(), headers={"Content-Type": "application/json"},
                    ), timeout=0.5).close()
                except Exception:
                    pass
            # endregion
            raise GovernanceError(
                "ASSESSMENT_INVALID",
                "Assessment fields must match the shared gate-assessment contract.",
                {"missing": sorted(required_fields - keys),
                 "unexpected": sorted(keys - required_fields),
                 "errors": issues,
                 "contract_tool": "ops_stage_contract",
                 "preflight_tool": "ops_assessment_check"},
            )
        if assessment["schema_version"] != "1.0.0":
            raise GovernanceError("ASSESSMENT_INVALID", "Unsupported assessment schema.")
        if assessment["stage_run_id"] != stage_run_id:
            raise GovernanceError("ASSESSMENT_STAGE_MISMATCH", "Assessment stage does not match.")
        if assessment["input_revision"] != input_revision:
            raise GovernanceError(
                "ASSESSMENT_INPUT_REVISION_MISMATCH",
                "Assessment must target the submitted stage input revision.",
            )
        if assessment["policy_version"] != self.gate_policy["policy_version"]:
            raise GovernanceError("ASSESSMENT_POLICY_MISMATCH", "Assessment policy is stale.")
        threshold = assessment["threshold"]
        if (
            not isinstance(threshold, (int, float))
            or isinstance(threshold, bool)
            or float(threshold) != float(self.gate_policy["default_quality_threshold"])
        ):
            raise GovernanceError("ASSESSMENT_POLICY_MISMATCH", "Assessment threshold is stale.")
        if assessment["empty_quality_mode"] not in {"hard_only", "manual_review"}:
            raise GovernanceError("ASSESSMENT_INVALID", "Invalid empty_quality_mode.")
        if assessment["evaluator_kind"] not in {
            "deterministic",
            "expert_assessment",
            "human",
        }:
            raise GovernanceError("ASSESSMENT_INVALID", "Invalid evaluator_kind.")
        if not isinstance(assessment["assessment_ref"], str) or not assessment[
            "assessment_ref"
        ].strip():
            raise GovernanceError("ASSESSMENT_INVALID", "assessment_ref is required.")

        hard_checks = assessment.get("hard_checks")
        if not isinstance(hard_checks, list):
            raise GovernanceError("ASSESSMENT_INVALID", "hard_checks must be an array.")
        hard_map: dict[str, dict[str, Any]] = {}
        for item in hard_checks:
            if not isinstance(item, dict) or set(item) != {
                "key",
                "applicable",
                "passed",
                "evidence_ref",
            }:
                raise GovernanceError(
                    "ASSESSMENT_INVALID", "Each hard check must match the shared schema."
                )
            if not isinstance(item.get("key"), str) or not item["key"]:
                raise GovernanceError("ASSESSMENT_INVALID", "Each hard check needs a key.")
            if item["key"] in hard_map:
                raise GovernanceError("ASSESSMENT_INVALID", "Duplicate hard check key.")
            if item.get("applicable") is not True:
                raise GovernanceError(
                    "ASSESSMENT_INVALID",
                    "Applicability is fixed by the local policy for this stage.",
                )
            if not isinstance(item.get("passed"), bool):
                raise GovernanceError("ASSESSMENT_INVALID", "Hard check passed must be boolean.")
            if not isinstance(item.get("evidence_ref"), str) or not item["evidence_ref"]:
                raise GovernanceError("ASSESSMENT_INVALID", "Hard check evidence_ref is required.")
            hard_map[item["key"]] = item
        required_hard = set(policy.get("required_hard_checks", []))
        if set(hard_map) != required_hard:
            raise GovernanceError(
                "ASSESSMENT_HARD_CHECK_SET_MISMATCH",
                "Assessment must include exactly the hard checks configured for this stage.",
                {
                    "missing": sorted(required_hard - set(hard_map)),
                    "unexpected": sorted(set(hard_map) - required_hard),
                },
            )

        expected_quality = {
            item["id"]: float(item["weight"])
            for item in policy.get("quality_checks", [])
        }
        quality_checks = assessment.get("quality_checks", [])
        if not isinstance(quality_checks, list):
            raise GovernanceError("ASSESSMENT_INVALID", "quality_checks must be an array.")
        quality_map: dict[str, dict[str, Any]] = {}
        for item in quality_checks:
            if not isinstance(item, dict) or set(item) != {
                "key",
                "applicable",
                "weight",
                "achieved",
                "evidence_ref",
            }:
                raise GovernanceError(
                    "ASSESSMENT_INVALID", "Each quality check must match the shared schema."
                )
            if not isinstance(item.get("key"), str) or not item["key"]:
                raise GovernanceError("ASSESSMENT_INVALID", "Each quality check needs a key.")
            if item["key"] in quality_map:
                raise GovernanceError("ASSESSMENT_INVALID", "Duplicate quality check key.")
            if item.get("applicable") is not True:
                raise GovernanceError(
                    "ASSESSMENT_INVALID",
                    "Applicability is fixed by the local policy for this stage.",
                )
            weight = item.get("weight")
            if (
                not isinstance(weight, (int, float))
                or isinstance(weight, bool)
                or weight <= 0
                or float(weight) != expected_quality.get(item["key"])
            ):
                raise GovernanceError(
                    "ASSESSMENT_POLICY_MISMATCH", "Quality weight differs from local policy."
                )
            score = item.get("achieved")
            if score is not None and (
                not isinstance(score, (int, float))
                or isinstance(score, bool)
                or not 0 <= score <= 1
            ):
                raise GovernanceError(
                    "ASSESSMENT_INVALID", "Quality achieved must be null or between 0 and 1."
                )
            if not isinstance(item.get("evidence_ref"), str) or not item["evidence_ref"]:
                raise GovernanceError("ASSESSMENT_INVALID", "Quality evidence_ref is required.")
            quality_map[item["key"]] = item
        if set(quality_map) != set(expected_quality):
            if expected_quality or quality_map:
                raise GovernanceError(
                    "ASSESSMENT_QUALITY_CHECK_SET_MISMATCH",
                    "Assessment must include exactly the quality checks configured for this stage.",
                    {
                        "missing": sorted(set(expected_quality) - set(quality_map)),
                        "unexpected": sorted(set(quality_map) - set(expected_quality)),
                    },
                )
        if not expected_quality:
            if assessment["empty_quality_mode"] != "hard_only":
                raise GovernanceError(
                    "QUALITY_MODE_REQUIRED",
                    "This local gate requires hard_only when no quality criteria apply.",
                )
            return None, False
        denominator = sum(expected_quality.values())
        if denominator <= 0:
            raise GovernanceError("INVALID_GATE_POLICY", "Quality weights must sum above zero.")
        incomplete_quality = any(quality_map[key]["achieved"] is None for key in expected_quality)
        return sum(
            expected_quality[key] * float(quality_map[key]["achieved"] or 0)
            for key in expected_quality
        ) / denominator, incomplete_quality

    def _artifacts_for_task(
        self, connection: Any, task_id: str, artifact_ids: list[str]
    ) -> list[Any]:
        if not all(isinstance(value, str) and value for value in artifact_ids):
            raise GovernanceError("INVALID_REQUEST", "Artifact revision IDs must be strings.")
        placeholders = ",".join("?" for _ in set(artifact_ids))
        if not placeholders:
            return []
        return connection.execute(
            f"""
            SELECT * FROM artifacts
            WHERE task_id = ? AND artifact_revision_id IN ({placeholders})
            """,
            (task_id, *set(artifact_ids)),
        ).fetchall()

    def _latest_artifacts_for_kinds(
        self, connection: Any, task_id: str, kinds: set[str]
    ) -> list[Any]:
        if not kinds:
            return []
        placeholders = ",".join("?" for _ in kinds)
        return connection.execute(
            f"""
            SELECT a.* FROM artifacts a
            JOIN (
                SELECT kind, MAX(created_at) AS latest
                FROM artifacts
                WHERE task_id = ? AND kind IN ({placeholders})
                GROUP BY kind
            ) latest_by_kind ON latest_by_kind.kind = a.kind
                AND latest_by_kind.latest = a.created_at
            WHERE a.task_id = ?
            """,
            (task_id, *sorted(kinds), task_id),
        ).fetchall()

    def _task_summary(self, connection: Any, task_id: str) -> dict[str, Any]:
        row = connection.execute(
            "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()
        return {
            "task_id": row["task_id"],
            "brand_id": row["brand_id"],
            "goal": row["goal"],
            "scope_end": row["scope_end"],
            "route_id": row["route_id"],
            "route_version": row["route_version"],
            "content_family": row["content_family"],
            "status": row["status"],
            "revision": row["revision"],
            "archive_status": row["archive_status"],
            "parent_id": row["parent_id"],
            "workspace_path": row["workspace_path"],
            "current_stage": connection.execute(
                """
                SELECT stage_key, status FROM stage_runs
                WHERE task_id = ? AND status IN (
                    'ready', 'running', 'submitted', 'waiting_approval'
                )
                ORDER BY rowid LIMIT 1
                """,
                (task_id,),
            ).fetchone()["stage_key"],
        }

    @staticmethod
    def _stage_dict(row: Any) -> dict[str, Any]:
        value = dict(row)
        for source, destination, fallback in (
            ("dependencies_json", "depends_on", []),
            ("requires_json", "requires", []),
            ("produces_json", "produces", []),
            ("output_artifact_revision_ids_json", "output_artifact_revision_ids", []),
        ):
            value[destination] = json_value(value.pop(source), fallback)
        return value

    @staticmethod
    def _artifact_dict(row: Any) -> dict[str, Any]:
        value = dict(row)
        value["metadata"] = json_value(value.pop("metadata_json"), {})
        value["source_refs"] = json_value(value.pop("source_refs_json"), [])
        return value

    @staticmethod
    def _artifact_contract(
        artifact: Any,
        brand_id: str,
        path: Path,
        available: bool,
    ) -> dict[str, Any]:
        return {
            "schema_version": "1.0.0",
            "artifact_revision_id": artifact["artifact_revision_id"],
            "artifact_id": artifact["artifact_id"],
            "revision_no": artifact["revision_no"],
            "task_id": artifact["task_id"],
            "brand_id": brand_id,
            "kind": artifact["kind"],
            "files": [
                {
                    "file_id": f"{artifact['artifact_id']}:file:{artifact['revision_no']}",
                    "filename": path.name,
                    "sha256": artifact["sha256"],
                    "bytes": artifact["byte_length"],
                    "mime": artifact["mime_type"],
                    "locator": {
                        "kind": "local",
                        "client_id": "local-workspace",
                        "path": str(path),
                    },
                    "availability": "available" if available else "unavailable",
                }
            ],
            "source_refs": json_value(artifact["source_refs_json"], []),
        }

    @staticmethod
    def _required_text(payload: dict[str, Any], field: str) -> str:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise GovernanceError("INVALID_REQUEST", f"{field} is required.")
        return value.strip()

    @staticmethod
    def _reject_unknown(value: dict[str, Any], allowed: set[str]) -> None:
        if not isinstance(value, dict):
            raise GovernanceError("INVALID_REQUEST", "Request must be a JSON object.")
        unknown = set(value) - allowed
        if unknown:
            raise GovernanceError(
                "UNKNOWN_FIELDS",
                "Request contains unsupported fields.",
                {"fields": sorted(unknown)},
            )

    @staticmethod
    def _require_safe_file(path: Path, workspace: Path) -> None:
        path = Path(os.path.abspath(path))
        workspace = workspace.resolve()
        try:
            path.relative_to(workspace)
        except ValueError as exc:
            raise GovernanceError(
                "PATH_OUTSIDE_WORKSPACE",
                "Artifact files must be inside the task workspace.",
            ) from exc
        current = path
        while current != workspace:
            if current.is_symlink():
                raise GovernanceError(
                    "SYMLINK_NOT_ALLOWED", "Artifact paths cannot traverse symlinks."
                )
            current = current.parent
        try:
            path.resolve(strict=True).relative_to(workspace)
        except (OSError, ValueError) as exc:
            raise GovernanceError(
                "PATH_OUTSIDE_WORKSPACE",
                "Artifact resolves outside the task workspace.",
            ) from exc
        if not path.is_file():
            raise GovernanceError("ARTIFACT_UNAVAILABLE", "Artifact file does not exist.")

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def _artifact_matches_disk(self, artifact: Any) -> bool:
        with self.database.read() as connection:
            task = connection.execute(
                "SELECT workspace_path FROM tasks WHERE task_id = ?",
                (artifact["task_id"],),
            ).fetchone()
        if not task:
            return False
        path = Path(artifact["local_path"])
        try:
            self._require_safe_file(path, Path(task["workspace_path"]))
        except GovernanceError:
            return False
        if not path.is_file():
            return False
        return (
            self._sha256(path) == artifact["sha256"]
            and path.stat().st_size == artifact["byte_length"]
        )
