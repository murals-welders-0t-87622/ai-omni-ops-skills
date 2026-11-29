from __future__ import annotations

import argparse
import json
import secrets
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from tooling.governance.service import GovernanceError, GovernanceService


WORKBENCH_ROOT = Path(__file__).resolve().parent
PACKAGE_ROOT = WORKBENCH_ROOT.parents[1]
MAX_REQUEST_BYTES = 1_000_000


class WorkbenchServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], service: GovernanceService):
        super().__init__(address, WorkbenchHandler)
        self.service = service
        self.session_token = secrets.token_urlsafe(32)


class WorkbenchHandler(BaseHTTPRequestHandler):
    server: WorkbenchServer
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        if not self._valid_host():
            self._json(403, {"ok": False, "error": {"code": "INVALID_HOST"}})
            return
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._serve_index()
            return
        if parsed.path in ("/app.js", "/style.css"):
            self._serve_asset(parsed.path[1:])
            return
        try:
            if parsed.path == "/api/catalog":
                self._json(
                    200,
                    {
                        "ok": True,
                        "result": {
                            "routes": [
                                {
                                    "route_id": route["route_id"],
                                    "description": route["description"],
                                }
                                for route in self.server.service.routes["routes"]
                            ],
                            "quality_threshold": self.server.service.gate_policy[
                                "default_quality_threshold"
                            ],
                            "authority": "local",
                            "policy_status": self.server.service.gate_policy[
                                "policy_status"
                            ],
                        },
                    },
                )
            elif parsed.path == "/api/tasks":
                limit = parse_qs(parsed.query).get("limit", ["100"])[0]
                self._json(200, {"ok": True, "result": self.server.service.list_tasks(int(limit))})
            elif parsed.path == "/api/execution-overview":
                self._json(200, {
                    "ok": True,
                    "result": self.server.service.execution_overview(),
                })
            elif parsed.path.startswith("/api/tasks/"):
                task_id = parsed.path.removeprefix("/api/tasks/")
                self._json(200, {"ok": True, "result": self.server.service.get_task(task_id)})
            elif parsed.path == "/api/source-diff":
                self._json(
                    200,
                    {
                        "ok": True,
                        "result": self.server.service.inspect_package_changes(),
                    },
                )
            elif parsed.path == "/api/releases":
                self._json(
                    200,
                    {"ok": True, "result": self.server.service.list_releases()},
                )
            elif parsed.path.startswith("/api/releases/") and parsed.path.endswith("/verify"):
                release_id = parsed.path[len("/api/releases/") : -len("/verify")].strip("/")
                self._json(
                    200,
                    {
                        "ok": True,
                        "result": self.server.service.verify_release(release_id),
                    },
                )
            else:
                self._json(404, {"ok": False, "error": {"code": "NOT_FOUND"}})
        except GovernanceError as exc:
            self._json(404, {"ok": False, "error": exc.as_dict()})
        except (ValueError, TypeError) as exc:
            self._json(400, {"ok": False, "error": {"code": "INVALID_REQUEST", "message": str(exc)}})

    def do_POST(self) -> None:
        if not self._valid_host() or not self._valid_post_origin():
            self._json(403, {"ok": False, "error": {"code": "ORIGIN_REJECTED"}})
            return
        if not self._valid_session():
            self._json(403, {"ok": False, "error": {"code": "SESSION_REJECTED"}})
            return
        try:
            body = self._read_body()
            path = urlparse(self.path).path
            if path == "/api/tasks":
                result = self.server.service.create_task(body)
            elif path.startswith("/api/tasks/") and path.endswith("/commands"):
                task_id = path[len("/api/tasks/") : -len("/commands")].strip("/")
                if body.get("task_id") != task_id:
                    raise GovernanceError(
                        "TASK_ID_MISMATCH", "Command task_id must match the URL."
                    )
                result = self.server.service.execute_command(body)
            elif path == "/api/artifacts/register":
                result = self.server.service.register_artifact(body)
            elif path == "/api/releases":
                result = self.server.service.create_release_candidate(body)
            elif path == "/api/version-usage":
                result = self.server.service.record_version_usage(body)
            elif path == "/api/archive-reconcile":
                result = self.server.service.reconcile_archive(body)
            elif path == "/api/backup":
                backups = self.server.service.database.data_root / "backups"
                filename = datetime.now(timezone.utc).strftime(
                    "governance-%Y%m%dT%H%M%SZ.zip"
                )
                result = self.server.service.backup_to(backups / filename)
            else:
                self._json(404, {"ok": False, "error": {"code": "NOT_FOUND"}})
                return
            self._json(200, {"ok": True, "result": result})
        except GovernanceError as exc:
            status = 409 if exc.code in {"REVISION_CONFLICT", "IDEMPOTENCY_CONFLICT"} else 400
            self._json(status, {"ok": False, "error": exc.as_dict()})
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._json(400, {"ok": False, "error": {"code": "INVALID_REQUEST", "message": str(exc)}})
        except Exception as exc:
            self._json(500, {"ok": False, "error": {"code": "INTERNAL_ERROR", "message": str(exc)}})

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write(f"[workbench] {format % args}\n")

    def _serve_index(self) -> None:
        path = WORKBENCH_ROOT / "index.html"
        html = path.read_text(encoding="utf-8")
        html = html.replace("__CSRF_TOKEN__", self.server.session_token)
        self._send(
            200,
            html.encode("utf-8"),
            "text/html; charset=utf-8",
            {
                "Set-Cookie": (
                    f"ops_session={self.server.session_token}; HttpOnly; SameSite=Strict; "
                    "Path=/"
                ),
                "Content-Security-Policy": (
                    "default-src 'self'; script-src 'self'; style-src 'self'; "
                    "connect-src 'self'; img-src 'self' data:; object-src 'none'; "
                    "base-uri 'none'; frame-ancestors 'none'"
                ),
            },
        )

    def _serve_asset(self, filename: str) -> None:
        content_types = {"app.js": "text/javascript", "style.css": "text/css"}
        path = WORKBENCH_ROOT / filename
        if not path.is_file():
            self._json(404, {"ok": False, "error": {"code": "NOT_FOUND"}})
            return
        self._send(
            200,
            path.read_bytes(),
            f"{content_types[filename]}; charset=utf-8",
            {"Cache-Control": "no-store"},
        )

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length < 2 or length > MAX_REQUEST_BYTES:
            raise GovernanceError("INVALID_REQUEST", "Request body size is invalid.")
        value = json.loads(self.rfile.read(length))
        if not isinstance(value, dict):
            raise GovernanceError("INVALID_REQUEST", "Request body must be a JSON object.")
        return value

    def _valid_host(self) -> bool:
        expected = f"127.0.0.1:{self.server.server_address[1]}"
        return self.headers.get("Host", "").lower() == expected

    def _valid_post_origin(self) -> bool:
        expected = f"http://127.0.0.1:{self.server.server_address[1]}"
        return self.headers.get("Origin") == expected and (
            self.headers.get("X-CSRF-Token") == self.server.session_token
        )

    def _valid_session(self) -> bool:
        cookies = self.headers.get("Cookie", "")
        return f"ops_session={self.server.session_token}" in cookies.split("; ")

    def _json(self, status: int, value: dict) -> None:
        self._send(
            status,
            json.dumps(value, ensure_ascii=False).encode("utf-8"),
            "application/json; charset=utf-8",
            {"Cache-Control": "no-store"},
        )

    def _send(
        self,
        status: int,
        body: bytes,
        content_type: str,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the local governance workbench.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data-root", type=Path)
    parser.add_argument("--workspace-root", type=Path)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    service = GovernanceService(
        data_root=args.data_root,
        workspace_root=args.workspace_root,
        package_root=PACKAGE_ROOT,
    )
    server = WorkbenchServer(("127.0.0.1", args.port), service)
    print(f"Local workbench: http://127.0.0.1:{server.server_address[1]}/")
    print(f"Data directory: {service.database.data_root}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nWorkbench stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
