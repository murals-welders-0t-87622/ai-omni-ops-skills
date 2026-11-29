"""Read-only audit of WorkBuddy JSONL calls, not assistant narrative.

Reports parameter shapes only. Does not replay calls, export business payloads,
or write inferred execution events into governance.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


def shape(value: Any) -> str:
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if value is None:
        return "null"
    return type(value).__name__


def audit(path: Path) -> dict[str, Any]:
    calls = []
    results = {}
    parse_errors = []
    tool_counts: Counter[str] = Counter()
    with path.open(encoding="utf-8-sig") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                parse_errors.append(line_no)
                continue
            if not isinstance(record, dict):
                parse_errors.append(line_no)
                continue
            kind = record.get("type")
            if kind == "function_call_result" and record.get("callId"):
                results[record["callId"]] = record
            elif kind == "function_call":
                tool_counts[record.get("name", "unknown")] += 1
                calls.append((line_no, record))

    topic_calls = []
    governance_calls = []
    for line_no, record in calls:
        if record.get("name") != "DeferExecuteTool":
            continue
        args = record.get("arguments")
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                parse_errors.append(line_no)
                continue
        if not isinstance(args, dict):
            parse_errors.append(line_no)
            continue
        name = args.get("toolName")
        if not isinstance(name, str):
            continue
        call_id = record.get("callId")
        if name.startswith("mcp__douyin-ops-governance"):
            governance_calls.append(
                {"line": line_no, "call_id": call_id, "tool": name}
            )
        if not name.endswith("__create_brand_growth_topic_library_item"):
            continue
        params = args.get("params")
        result = results.get(call_id, {})
        output = result.get("output", {})
        text = output.get("text", "") if isinstance(output, dict) else ""
        if not isinstance(text, str):
            text = ""
        outcome = "unverified_result" if result else "no_result"
        if "root: must be object" in text:
            outcome = "root_type_rejected"
        else:
            try:
                body = json.loads(text)
            except json.JSONDecodeError:
                body = None
            if isinstance(body, dict) and body.get("status") == "success":
                outcome = "reported_success"
        topic_calls.append(
            {
                "line": line_no,
                "call_id": call_id,
                "params_type": shape(params),
                "item_type": shape(params.get("item"))
                if isinstance(params, dict)
                else "absent",
                "outcome": outcome,
            }
        )
    return {
        "source": str(path),
        "evidence": "persisted_workbuddy_calls_not_network_capture",
        "tool_counts": dict(tool_counts),
        "topic_calls": topic_calls,
        "topic_outcomes": dict(Counter(row["outcome"] for row in topic_calls)),
        "governance_calls": governance_calls,
        "unparsed_lines": parse_errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path)
    args = parser.parse_args()
    # stdout is the CLI result; no original request content is emitted.
    print(json.dumps(audit(args.transcript), ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
