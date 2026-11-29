"""Public structural contract; policy and evidence remain separate checks."""
from __future__ import annotations

import math


TEXT = {"type": "string", "minLength": 1}


def obj(properties):
    return {"type": "object", "required": list(properties),
            "properties": properties, "additionalProperties": False}


SCHEMA = obj({
    "schema_version": {"type": "string", "enum": ["1.0.0"]},
    "stage_run_id": TEXT,
    "policy_version": TEXT,
    "input_revision": {"type": "integer", "minimum": 1},
    "hard_checks": {"type": "array", "items": obj({
        "key": TEXT, "applicable": {"type": "boolean", "enum": [True]},
        "passed": {"type": "boolean"}, "evidence_ref": TEXT,
    })},
    "quality_checks": {"type": "array", "items": obj({
        "key": TEXT, "applicable": {"type": "boolean", "enum": [True]},
        "weight": {"type": "number", "exclusiveMinimum": 0},
        "achieved": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
        "evidence_ref": TEXT,
    })},
    "threshold": {"type": "number", "minimum": 0, "maximum": 1},
    "empty_quality_mode": {"type": "string", "enum": ["hard_only", "manual_review"]},
    "evaluator_kind": {"type": "string", "enum": ["deterministic", "expert_assessment", "human"]},
    "assessment_ref": TEXT,
})


def shape_errors(value, schema=SCHEMA, path="$"):
    errors = []
    types = {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "boolean": isinstance(value, bool),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool)
                  and (isinstance(value, int) or math.isfinite(value)),
        "null": value is None,
    }
    expected = schema["type"]
    allowed = expected if isinstance(expected, list) else [expected]
    if not any(types[t] for t in allowed):
        return [{"path": path, "expected_type": expected}]
    if "enum" in schema and value not in schema["enum"]:
        errors.append({"path": path, "allowed_values": schema["enum"]})
    if isinstance(value, dict):
        missing = set(schema["required"]) - set(value)
        unexpected = set(value) - set(schema["properties"])
        if missing or unexpected:
            errors.append({"path": path, "missing": sorted(missing), "unexpected": sorted(unexpected)})
        for key, child in schema["properties"].items():
            if key in value:
                errors.extend(shape_errors(value[key], child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors.extend(shape_errors(child, schema["items"], f"{path}[{index}]"))
    elif isinstance(value, str) and not value.strip():
        errors.append({"path": path, "constraint": "nonempty_text"})
    elif value is not None and not isinstance(value, bool) and isinstance(value, (int, float)):
        for constraint, limit in schema.items():
            invalid = ((constraint == "minimum" and value < limit)
                       or (constraint == "maximum" and value > limit)
                       or (constraint == "exclusiveMinimum" and value <= limit))
            if invalid:
                errors.append({"path": path, constraint: limit})
    return errors


def template(stage, gate_policy, policy):
    return {
        "schema_version": "1.0.0",
        "stage_run_id": stage["stage_run_id"],
        "policy_version": gate_policy["policy_version"],
        "input_revision": stage["input_revision"],
        "hard_checks": [
            {"key": key, "applicable": True, "passed": False,
             "evidence_ref": "UNASSESSED: replace with checked evidence"}
            for key in policy.get("required_hard_checks", [])
        ],
        "quality_checks": [
            {"key": item["id"], "applicable": True, "weight": item["weight"],
             "achieved": None, "evidence_ref": "UNASSESSED: replace with checked evidence"}
            for item in policy.get("quality_checks", [])
        ],
        "threshold": gate_policy["default_quality_threshold"],
        "empty_quality_mode": "manual_review" if policy.get("quality_checks") else "hard_only",
        "evaluator_kind": "expert_assessment",
        "assessment_ref": "UNASSESSED: replace with assessment document reference",
    }


BOUNDED_GUIDANCE = {
    "clarify": {
        "meaning": "明确本任务的交付目标、品牌、操作授权、验收标准；不是验收最终成稿。",
        "checks": {
            "requested_result": "要求交付什么是否明确；不是检查最终产物已完成。",
            "brand_scope": "品牌身份与本任务的数据范围是否明确；路由名称本身不是品牌证据。",
            "authority": "用户操作授权与必要的数据权限是否具备；authority=local 仅表示台账归属。",
            "acceptance_criteria": "验收标准是否明确，包括交付数量、格式、限制及需谁确认；不要求用户已经批准成稿。",
        },
    },
    "execute": {
        "meaning": "只执行或核对 scope_end 中授权的交付；入库任务可只读核对已存选题，不能扩展为视频或重复创建。",
        "checks": {
            "capability_available": "本任务所需能力实际可用；已有成功结果可作为依据，不要求为留痕重新执行历史调用。",
            "scope_respected": "本阶段所有实际动作均在当前任务授权范围内，不把 execute 等同视频创作。",
        },
    },
    "accept": {
        "meaning": "对本任务交付与限制做最终验收。仅入库任务核对保存结果；待用户确认的成稿不能自行宣布获批。",
        "checks": {
            "artifact_delivered": "真实完整的交付文件或可读回的记录已交付，而非只有声明完成的元数据。交付不等于用户批准内容。",
            "limitations_disclosed": "说明适用条件、未验证事项和后续权限边界，不把完成交付当作发布授权。",
        },
    },
}
