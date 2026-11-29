from __future__ import annotations

import json
import re
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tooling.governance.service import GovernanceService
from tooling.workbench.server import PACKAGE_ROOT, WorkbenchServer


class WorkbenchHttpTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        root = Path(self.temporary_directory.name)
        service = GovernanceService(
            data_root=root / "data",
            workspace_root=root / "workspace",
            package_root=PACKAGE_ROOT,
        )
        self.server = WorkbenchServer(("127.0.0.1", 0), service)
        self.port = self.server.server_address[1]
        self.origin = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        with urlopen(self.origin + "/", timeout=5) as response:
            html = response.read().decode("utf-8")
            self.cookie = response.headers["Set-Cookie"].split(";", 1)[0]
        self.csrf = re.search(r'<meta name="csrf-token" content="([^"]+)"', html).group(1)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.temporary_directory.cleanup()

    def _post(self, path: str, payload: dict, origin: str | None = None) -> dict:
        request = Request(
            self.origin + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Origin": origin or self.origin,
                "X-CSRF-Token": self.csrf,
                "Cookie": self.cookie,
            },
            method="POST",
        )
        with urlopen(request, timeout=5) as response:
            return json.loads(response.read())

    def test_same_origin_session_and_task_api(self) -> None:
        with urlopen(self.origin + "/api/catalog", timeout=5) as response:
            catalog = json.loads(response.read())
        self.assertTrue(catalog["ok"])
        self.assertEqual(catalog["result"]["authority"], "local")
        self.assertEqual(catalog["result"]["policy_status"], "draft_local")
        with urlopen(self.origin + "/api/source-diff", timeout=10) as response:
            source_diff = json.loads(response.read())
        self.assertIn("source_revision", source_diff["result"])

        with self.assertRaises(HTTPError) as rejected:
            self._post(
                "/api/tasks",
                {"schema_version": "1.0.0"},
                origin="https://untrusted.example",
            )
        self.assertEqual(rejected.exception.code, 403)

        task = self._post(
            "/api/tasks",
            {
                "schema_version": "1.0.0",
                "command_id": "workbench-create",
                "idempotency_key": "workbench-create",
                "brand_id": "web-brand",
                "goal": "Validate the local workbench.",
                "scope_end": "A visible task record",
                "route_hint": "brand_to_plan",
                "source_refs": [],
            },
        )
        self.assertTrue(task["ok"])
        task_id = task["result"]["task_id"]
        with urlopen(self.origin + f"/api/tasks/{task_id}", timeout=5) as response:
            detail = json.loads(response.read())
        self.assertEqual(detail["result"]["task_id"], task_id)

    def test_execution_overview_and_task_timeline(self) -> None:
        task = self._post(
            "/api/tasks",
            {
                "schema_version": "1.0.0",
                "command_id": "create-timeline",
                "idempotency_key": "create-timeline",
                "brand_id": "timeline-test",
                "goal": "Show expert and skill reporting.",
                "scope_end": "A visible timeline.",
                "route_hint": "bounded_ad_hoc",
                "source_refs": [],
            },
        )["result"]
        self.server.service.record_execution_event({
            "schema_version": "1.0.0",
            "command_id": "expert-start",
            "idempotency_key": "expert-start",
            "task_id": task["task_id"],
            "invocation_id": "expert-attempt-one",
            "subject_kind": "expert",
            "subject_id": "douyin-strategy-expert",
            "event_type": "started",
            "attempt_no": 1,
            "evidence_refs": [],
        }, source_level="workbuddy_tool_reported")
        with urlopen(self.origin + "/api/execution-overview", timeout=5) as response:
            overview = json.loads(response.read())
        self.assertTrue(overview["ok"])
        self.assertEqual(overview["result"][0]["unreported"], 1)
        with urlopen(self.origin + f"/api/tasks/{task['task_id']}", timeout=5) as response:
            detail = json.loads(response.read())
        self.assertEqual(
            detail["result"]["execution_traces"][0]["status"], "running_unverified"
        )


if __name__ == "__main__":
    unittest.main()
