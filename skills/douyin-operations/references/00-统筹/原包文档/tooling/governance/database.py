from __future__ import annotations

import os
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


PACKAGE_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_VERSION = 3


def default_data_root() -> Path:
    configured = os.environ.get("DOUYIN_GOVERNANCE_HOME")
    if configured:
        return Path(configured).expanduser().resolve()

    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "douyin-fullflow-ops" / "governance"

    return Path.home() / ".local" / "share" / "douyin-fullflow-ops" / "governance"


class Database:
    def __init__(self, data_root: Path | None = None) -> None:
        self.data_root = (data_root or default_data_root()).expanduser().resolve()
        self.data_root.mkdir(parents=True, exist_ok=True)
        self.database_path = self.data_root / "governance.sqlite"
        self.releases_path = self.data_root / "releases"
        self.releases_path.mkdir(parents=True, exist_ok=True)
        self._operation_lock = threading.RLock()
        self._migrate()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.database_path,
            timeout=10,
            isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._operation_lock:
            connection = self.connect()
            try:
                connection.execute("BEGIN IMMEDIATE")
                yield connection
                connection.commit()
            except Exception:
                connection.rollback()
                raise
            finally:
                connection.close()

    @contextmanager
    def read(self) -> Iterator[sqlite3.Connection]:
        with self._operation_lock:
            connection = self.connect()
            try:
                yield connection
            finally:
                connection.close()

    @contextmanager
    def exclusive(self) -> Iterator[None]:
        with self._operation_lock:
            yield

    def _migrate(self) -> None:
        connection = self.connect()
        try:
            for attempt in range(10):
                try:
                    connection.execute("PRAGMA journal_mode = WAL")
                    break
                except sqlite3.OperationalError as error:
                    if "locked" not in str(error).lower() or attempt == 9:
                        raise
                    time.sleep(0.05 * (attempt + 1))
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
                """
            )
            current = connection.execute(
                "SELECT COALESCE(MAX(version), 0) AS version FROM schema_migrations"
            ).fetchone()["version"]
        finally:
            connection.close()

        if current > SCHEMA_VERSION:
            raise RuntimeError(
                f"Database schema {current} is newer than this tool supports "
                f"({SCHEMA_VERSION})."
            )
        if current == SCHEMA_VERSION:
            return
        if current == 1:
            self._migrate_execution_events()
            self._migrate_tool_calls()
            return
        if current == 2:
            self._migrate_tool_calls()
            return

        connection = self.connect()
        try:
            connection.executescript(
                """
                BEGIN IMMEDIATE;

                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    brand_id TEXT NOT NULL,
                    goal TEXT NOT NULL,
                    scope_end TEXT NOT NULL,
                    route_id TEXT NOT NULL,
                    route_version TEXT NOT NULL,
                    content_family TEXT,
                    status TEXT NOT NULL CHECK (
                        status IN (
                            'ready', 'running', 'waiting_approval', 'blocked',
                            'paused', 'cancelled', 'completed', 'failed'
                        )
                    ),
                    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision > 0),
                    archive_status TEXT NOT NULL DEFAULT 'pending' CHECK (
                        archive_status IN ('pending', 'complete')
                    ),
                    authority TEXT NOT NULL DEFAULT 'local' CHECK (
                        authority IN ('local', 'server')
                    ),
                    parent_id TEXT REFERENCES tasks(task_id),
                    workspace_path TEXT NOT NULL,
                    source_refs_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS stage_runs (
                    stage_run_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    stage_key TEXT NOT NULL,
                    generation INTEGER NOT NULL CHECK (generation > 0),
                    owner_expert_id TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (
                        status IN (
                            'pending', 'ready', 'running', 'submitted',
                            'waiting_approval', 'accepted', 'changes_requested',
                            'blocked', 'failed', 'cancelled', 'superseded'
                        )
                    ),
                    dependencies_json TEXT NOT NULL,
                    requires_json TEXT NOT NULL,
                    produces_json TEXT NOT NULL,
                    work_mode TEXT NOT NULL DEFAULT 'expert_work',
                    approval_mode TEXT,
                    input_revision INTEGER NOT NULL DEFAULT 1,
                    output_artifact_revision_ids_json TEXT NOT NULL DEFAULT '[]',
                    lease_id TEXT,
                    fencing_token INTEGER NOT NULL DEFAULT 0,
                    lease_expires_at TEXT,
                    client_id TEXT,
                    executor_id TEXT,
                    current_attempt_id TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(task_id, stage_key, generation)
                );

                CREATE TABLE IF NOT EXISTS artifacts (
                    artifact_revision_id TEXT PRIMARY KEY,
                    artifact_id TEXT NOT NULL,
                    revision_no INTEGER NOT NULL CHECK (revision_no > 0),
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    kind TEXT NOT NULL,
                    local_path TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    byte_length INTEGER NOT NULL CHECK (byte_length >= 0),
                    mime_type TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    source_refs_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(artifact_id, revision_no)
                );

                CREATE TABLE IF NOT EXISTS execution_attempts (
                    attempt_id TEXT PRIMARY KEY,
                    stage_run_id TEXT NOT NULL REFERENCES stage_runs(stage_run_id),
                    attempt_no INTEGER NOT NULL CHECK (attempt_no > 0),
                    client_id TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    outcome TEXT,
                    UNIQUE(stage_run_id, attempt_no)
                );

                CREATE TABLE IF NOT EXISTS execution_leases (
                    lease_id TEXT PRIMARY KEY,
                    stage_run_id TEXT NOT NULL REFERENCES stage_runs(stage_run_id),
                    attempt_id TEXT NOT NULL REFERENCES execution_attempts(attempt_id),
                    client_id TEXT NOT NULL,
                    executor_id TEXT NOT NULL,
                    fencing_token INTEGER NOT NULL CHECK (fencing_token > 0),
                    acquired_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    revoked_at TEXT
                );

                CREATE UNIQUE INDEX IF NOT EXISTS one_active_lease_per_stage
                ON execution_leases(stage_run_id)
                WHERE revoked_at IS NULL;

                CREATE TABLE IF NOT EXISTS approvals (
                    approval_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    stage_run_id TEXT NOT NULL REFERENCES stage_runs(stage_run_id),
                    scope TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')),
                    artifact_revision_ids_json TEXT NOT NULL,
                    evidence_ref TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS gate_results (
                    gate_result_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    stage_run_id TEXT NOT NULL REFERENCES stage_runs(stage_run_id),
                    verdict TEXT NOT NULL CHECK (
                        verdict IN ('accepted', 'changes_requested', 'blocked')
                    ),
                    score REAL,
                    threshold REAL,
                    assessment_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS version_releases (
                    release_id TEXT PRIMARY KEY,
                    package_version TEXT,
                    manifest_hash TEXT NOT NULL UNIQUE,
                    snapshot_path TEXT NOT NULL,
                    manifest_json TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (
                        status IN ('candidate', 'released', 'deprecated')
                    ),
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS version_usages (
                    usage_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    release_id TEXT NOT NULL REFERENCES version_releases(release_id),
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    desired_revision TEXT NOT NULL,
                    installed_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
                        installed_status IN (
                            'unverified', 'self_reported', 'evidence_verified'
                        )
                    ),
                    loaded_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
                        loaded_status IN (
                            'unverified', 'self_reported', 'evidence_verified'
                        )
                    ),
                    evidence_json TEXT NOT NULL DEFAULT '{}',
                    UNIQUE(task_id, release_id)
                );

                CREATE TABLE IF NOT EXISTS idempotency_records (
                    scope TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    request_hash TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(scope, idempotency_key)
                );

                CREATE TABLE IF NOT EXISTS domain_events (
                    event_seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    command_id TEXT,
                    kind TEXT NOT NULL,
                    from_revision INTEGER NOT NULL,
                    to_revision INTEGER NOT NULL,
                    actor_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TRIGGER IF NOT EXISTS artifacts_are_immutable_update
                BEFORE UPDATE ON artifacts
                BEGIN
                    SELECT RAISE(ABORT, 'artifact revisions are immutable');
                END;

                CREATE TRIGGER IF NOT EXISTS artifacts_are_immutable_delete
                BEFORE DELETE ON artifacts
                BEGIN
                    SELECT RAISE(ABORT, 'artifact revisions are immutable');
                END;

                CREATE TRIGGER IF NOT EXISTS events_are_append_only_update
                BEFORE UPDATE ON domain_events
                BEGIN
                    SELECT RAISE(ABORT, 'domain events are append-only');
                END;

                CREATE TRIGGER IF NOT EXISTS events_are_append_only_delete
                BEFORE DELETE ON domain_events
                BEGIN
                    SELECT RAISE(ABORT, 'domain events are append-only');
                END;

                CREATE TRIGGER IF NOT EXISTS approvals_are_immutable_update
                BEFORE UPDATE ON approvals
                BEGIN
                    SELECT RAISE(ABORT, 'approvals are immutable');
                END;

                CREATE TRIGGER IF NOT EXISTS approvals_are_immutable_delete
                BEFORE DELETE ON approvals
                BEGIN
                    SELECT RAISE(ABORT, 'approvals are immutable');
                END;
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                VALUES (1, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
                COMMIT;
                """
            )
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        self._migrate_execution_events()
        self._migrate_tool_calls()

    def _migrate_execution_events(self) -> None:
        connection = self.connect()
        try:
            connection.executescript(
                """
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS execution_events (
                    event_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    invocation_id TEXT NOT NULL,
                    parent_invocation_id TEXT,
                    recovery_for_invocation_id TEXT,
                    stage_run_id TEXT REFERENCES stage_runs(stage_run_id),
                    subject_kind TEXT NOT NULL CHECK (subject_kind IN ('expert', 'skill')),
                    subject_id TEXT NOT NULL,
                    event_type TEXT NOT NULL CHECK (
                        event_type IN ('started', 'succeeded', 'failed')
                    ),
                    attempt_no INTEGER NOT NULL CHECK (attempt_no > 0),
                    error_code TEXT,
                    error_message TEXT,
                    recovery_method TEXT,
                    evidence_refs_json TEXT NOT NULL,
                    source_level TEXT NOT NULL CHECK (
                        source_level IN ('workbuddy_tool_reported', 'local_manual')
                    ),
                    command_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(task_id, invocation_id, event_type)
                );
                CREATE INDEX IF NOT EXISTS execution_events_by_task
                ON execution_events(task_id, created_at);
                CREATE TRIGGER IF NOT EXISTS execution_events_append_only_update
                BEFORE UPDATE ON execution_events
                BEGIN
                    SELECT RAISE(ABORT, 'execution events are append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS execution_events_append_only_delete
                BEFORE DELETE ON execution_events
                BEGIN
                    SELECT RAISE(ABORT, 'execution events are append-only');
                END;
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                VALUES (2, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
                COMMIT;
                """
            )
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


    def _migrate_tool_calls(self) -> None:
        with self.transaction() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS guarded_tool_calls (
                    call_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    request_id TEXT NOT NULL,
                    request_hash TEXT NOT NULL,
                    content_key TEXT NOT NULL,
                    recovery_for TEXT REFERENCES guarded_tool_calls(call_id),
                    status TEXT NOT NULL CHECK(status IN (
                        'checking','sending','verified','existing','failed','unknown'
                    )),
                    tool_name TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    topic_id TEXT,
                    error_code TEXT,
                    UNIQUE(task_id, request_id)
                )
            """)
            connection.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS guarded_content_reservation
                ON guarded_tool_calls(content_key)
                WHERE status IN ('checking','sending','verified','existing','unknown')
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS guarded_tool_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    call_id TEXT NOT NULL REFERENCES guarded_tool_calls(call_id),
                    kind TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            for action in ("UPDATE", "DELETE"):
                connection.execute(f"""
                    CREATE TRIGGER IF NOT EXISTS guarded_events_no_{action.lower()}
                    BEFORE {action} ON guarded_tool_events
                    BEGIN SELECT RAISE(ABORT, 'guard events are append-only'); END
                """)
            connection.execute("""
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                VALUES (3, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            """)


def _utc_now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )
