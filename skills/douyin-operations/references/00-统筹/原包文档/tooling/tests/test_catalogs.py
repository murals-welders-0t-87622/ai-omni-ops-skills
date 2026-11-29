from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
HANDOFF_ROOT = PACKAGE_ROOT.parents[1] / "A-专家团优化开发交接包"


class CatalogConsistencyTests(unittest.TestCase):
    def test_lead_declares_proactive_recording_skills_and_test_connector(self) -> None:
        lead = (PACKAGE_ROOT / "agents" / "douyin-fullflow-ops-team-lead.md").read_text(
            encoding="utf-8"
        )
        header = lead.split("---", 2)[1]
        declared = re.search(r"^skills:\s*\[([^\]]+)\]", header, re.MULTILINE)
        self.assertIsNotNone(declared)
        skill_names = {name.strip() for name in declared.group(1).split(",")}
        self.assertTrue({
            "douyin-task-records", "douyin-version-governance",
        }.issubset(skill_names))
        self.assertIn("先登记再调度", lead)
        self.assertIn("ops_task_create", lead)
        self.assertIn("ops_execution_event_record", lead)
        self.assertIn("douyin-ops-governance-test", lead)

        task_skill = (PACKAGE_ROOT / "skills" / "douyin-task-records" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        version_skill = (
            PACKAGE_ROOT / "skills" / "douyin-version-governance" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("douyin-ops-governance-test", task_skill)
        self.assertIn("douyin-ops-governance-test", version_skill)
        self.assertIn("没有匹配候选或校验失败", version_skill)

    def test_plugin_skills_and_capabilities_match(self) -> None:
        plugin = json.loads(
            (PACKAGE_ROOT / ".codebuddy-plugin" / "plugin.json").read_text(
                encoding="utf-8"
            )
        )
        catalog = json.loads(
            (PACKAGE_ROOT / "governance" / "capabilities.json").read_text(
                encoding="utf-8"
            )
        )
        internal_ids = {
            Path(item).name for item in plugin["skills"]
        }
        catalog_ids = {
            entry["skill_id"]
            for entry in catalog["entries"]
            if not entry["external_dependency"]
        }
        self.assertEqual(internal_ids, catalog_ids)
        self.assertEqual(len(catalog["entries"]), len(catalog_ids) + 1)
        self.assertEqual(len({entry["skill_id"] for entry in catalog["entries"]}), len(catalog["entries"]))
        for skill_id in internal_ids:
            self.assertTrue(
                (PACKAGE_ROOT / "skills" / skill_id / "SKILL.md").is_file(),
                f"missing Skill file: {skill_id}",
            )
        self.assertEqual(
            sum(1 for entry in catalog["entries"] if entry["external_dependency"]),
            1,
        )

        registry = (PACKAGE_ROOT / "references" / "skill-registry.md").read_text(
            encoding="utf-8"
        )
        registered_rows = set(re.findall(r"^\| `([^`]+)` \|", registry, re.MULTILINE))
        registered_rows.discard("dynamic-video-craft")
        self.assertEqual(internal_ids, registered_rows)

    def test_route_dependencies_gates_and_shared_confirmations(self) -> None:
        routes = json.loads(
            (PACKAGE_ROOT / "governance" / "routes.json").read_text(encoding="utf-8")
        )
        gates = json.loads(
            (PACKAGE_ROOT / "governance" / "gate-policies.json").read_text(
                encoding="utf-8"
            )
        )
        route_ids = {route["route_id"] for route in routes["routes"]}
        self.assertEqual(
            route_ids,
            {
                "brand_to_plan",
                "topic_to_video",
                "script_to_video",
                "revise_deliverable",
                "weekly_review",
                "bounded_ad_hoc",
            },
        )
        expected_gates = set()
        for route in routes["routes"]:
            keys = {stage["key"] for stage in route["stages"]}
            for stage in route["stages"]:
                expected_gates.add(f"{route['route_id']}.{stage['key']}")
                self.assertTrue(set(stage.get("depends_on", [])).issubset(keys))
        self.assertEqual(expected_gates, set(gates["stages"]))
        brand_route = next(route for route in routes["routes"] if route["route_id"] == "brand_to_plan")
        confirmation = next(stage for stage in brand_route["stages"] if stage["key"] == "topic_confirmation")
        self.assertEqual(confirmation["produces"], ["approved_topic"])
        self.assertEqual(confirmation["work_mode"], "user_approval")
        self.assertEqual(
            routes["shared_rules"]["full_video_plan_artifacts"],
            ["DESIGN.md", "STORYBOARD.md", "demo.html"],
        )

    def test_local_task_input_does_not_extend_shared_schema(self) -> None:
        task_schema = json.loads(
            (HANDOFF_ROOT / "shared" / "schemas" / "task-create.schema.json").read_text(
                encoding="utf-8"
            )
        )
        service_source = (
            PACKAGE_ROOT / "tooling" / "governance" / "service.py"
        ).read_text(encoding="utf-8")
        create_task_body = service_source.split(
            "    def create_task(", 1
        )[1].split("    def get_task(", 1)[0]
        self.assertIn('            "route_hint",', create_task_body)
        self.assertNotIn('            "content_family",', create_task_body)
        self.assertNotIn("content_family must be a string", create_task_body)
        self.assertIn("route_hint", task_schema["properties"])
        self.assertNotIn("route_hint", task_schema["required"])

    def test_shared_schema_fixtures_match_declared_top_level_fields(self) -> None:
        examples_root = HANDOFF_ROOT / "shared" / "examples"
        schema_root = HANDOFF_ROOT / "shared" / "schemas"
        pairs = {
            "task-create": "task-create.valid.json",
            "command": "command.valid.json",
            "artifact": "artifact.valid.json",
            "gate-assessment": "gate-assessment.valid.json",
            "version-usage": "version-usage.valid.json",
            "release-manifest": "release-manifest.valid.json",
        }
        for schema_name, fixture_name in pairs.items():
            with self.subTest(schema=schema_name):
                schema = json.loads(
                    (schema_root / f"{schema_name}.schema.json").read_text(
                        encoding="utf-8"
                    )
                )
                fixture = json.loads(
                    (examples_root / fixture_name).read_text(encoding="utf-8")
                )
                declared = set(schema["properties"])
                self.assertTrue(set(schema["required"]).issubset(fixture))
                self.assertTrue(set(fixture).issubset(declared))

        command_schema = json.loads(
            (schema_root / "command.schema.json").read_text(encoding="utf-8")
        )
        command_fixture = json.loads(
            (examples_root / "command.valid.json").read_text(encoding="utf-8")
        )
        payload_rules = next(
            rule["then"]["properties"]["payload"]
            for rule in command_schema["allOf"]
            if rule["if"]["properties"]["action"]["const"]
            == command_fixture["action"]
        )
        self.assertTrue(set(payload_rules["required"]).issubset(command_fixture["payload"]))
        self.assertTrue(
            set(command_fixture["payload"]).issubset(payload_rules["properties"])
        )
        forged = json.loads(
            (examples_root / "command.invalid-forged-actor.json").read_text(
                encoding="utf-8"
            )
        )
        missing_lease = json.loads(
            (examples_root / "command.invalid-missing-lease.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertNotIn("actor_id", command_schema["properties"])
        self.assertIn("actor_id", forged)
        submit_rule = next(
            rule["then"]["properties"]["payload"]
            for rule in command_schema["allOf"]
            if rule["if"]["properties"]["action"]["const"] == "submit_stage"
        )
        self.assertNotIn("lease_id", missing_lease["payload"])
        self.assertIn("lease_id", submit_rule["required"])

        for fixture_name in (
            "gate-assessment.valid-but-blocked.json",
            "gate-assessment.valid-but-incomplete.json",
        ):
            with self.subTest(fixture=fixture_name):
                fixture = json.loads(
                    (examples_root / fixture_name).read_text(encoding="utf-8")
                )
                schema = json.loads(
                    (schema_root / "gate-assessment.schema.json").read_text(
                        encoding="utf-8"
                    )
                )
                self.assertTrue(set(schema["required"]).issubset(fixture))


if __name__ == "__main__":
    unittest.main()
