from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .service import GovernanceError, GovernanceService


def _read_json(path: str) -> dict[str, Any]:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise GovernanceError("INVALID_INPUT", f"Unable to read JSON input: {exc}") from exc
    if not isinstance(value, dict):
        raise GovernanceError("INVALID_INPUT", "Input JSON must be an object.")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ops-governance")
    subparsers = parser.add_subparsers(dest="group", required=True)

    task = subparsers.add_parser("task")
    task_commands = task.add_subparsers(dest="action", required=True)
    create = task_commands.add_parser("create")
    create.add_argument("--input", required=True)
    context = task_commands.add_parser("context")
    context.add_argument("--id", required=True)
    task_commands.add_parser("list")

    command = subparsers.add_parser("command")
    command.add_argument("--input", required=True)
    artifact = subparsers.add_parser("artifact")
    artifact_commands = artifact.add_subparsers(dest="action", required=True)
    register = artifact_commands.add_parser("register")
    register.add_argument("--input", required=True)

    version = subparsers.add_parser("version")
    version_commands = version.add_subparsers(dest="action", required=True)
    snapshot = version_commands.add_parser("snapshot")
    snapshot.add_argument("--input", required=True)
    validate = version_commands.add_parser("validate")
    validate.add_argument("--id", required=True)
    usage = version_commands.add_parser("usage")
    usage.add_argument("--input", required=True)

    backup = subparsers.add_parser("backup")
    backup.add_argument("--output", required=True)
    restore = subparsers.add_parser("restore")
    restore.add_argument("--input", required=True)
    reconcile = subparsers.add_parser("archive-reconcile")
    reconcile.add_argument("--input", required=True)
    return parser


def dispatch(args: argparse.Namespace, service: GovernanceService) -> Any:
    if args.group == "task":
        if args.action == "create":
            return service.create_task(_read_json(args.input))
        if args.action == "context":
            return service.task_context(args.id)
        return service.list_tasks()
    if args.group == "command":
        return service.execute_command(_read_json(args.input))
    if args.group == "artifact":
        return service.register_artifact(_read_json(args.input))
    if args.group == "version":
        if args.action == "snapshot":
            return service.create_release_candidate(_read_json(args.input))
        if args.action == "validate":
            return service.verify_release(args.id)
        return service.record_version_usage(_read_json(args.input))
    if args.group == "backup":
        return service.backup_to(Path(args.output))
    if args.group == "restore":
        return service.restore_from(Path(args.input))
    if args.group == "archive-reconcile":
        return service.reconcile_archive(_read_json(args.input))
    raise GovernanceError("UNSUPPORTED_COMMAND", "Unsupported command.")


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        result = dispatch(args, GovernanceService())
        print(json.dumps({"ok": True, "result": result}, ensure_ascii=False, indent=2))
        return 0
    except GovernanceError as exc:
        print(json.dumps({"ok": False, "error": exc.as_dict()}, ensure_ascii=False), file=sys.stderr)
        return 2
    except Exception as exc:
        print(
            json.dumps(
                {"ok": False, "error": {"code": "INTERNAL_ERROR", "message": str(exc)}},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
