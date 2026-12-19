import json,unittest,runpy,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class VisualDirection(unittest.TestCase):
    def test_nodes(self):
        rows=json.loads((ROOT/'registry/skill-nodes.json').read_text(encoding="utf-8"))["nodes"]
        found={r["id"]:r for r in rows}
        for suffix in ["visual-art-direction","visual-motion-review","visual-layout-library"]:
            self.assertIn("brand-omni-growth-expert/"+suffix,found)
        for node in ("douyin-operations/content-task-film-spec","douyin-operations/douyin-dh-dynamic-video"):
            text=(ROOT/"skills"/found[node]["path"]).read_text(encoding="utf-8")
            self.assertNotIn("不少于 40%",text)
            self.assertNotIn("不少于全片 40%",text)
    def test_workspace_upgrade(self):
        cfg=runpy.run_path(str(ROOT/"skills/00-omni-system-setup/scripts/configure-workspace.py"))
        with tempfile.TemporaryDirectory() as home:
            p=Path(home)/"AGENTS.md"
            p.write_text("before\n"+cfg["BLOCK_2_21_4"]+"\nafter",encoding="utf-8")
            self.assertEqual(cfg["configure"](home)[0],"updated")
            text=p.read_text(encoding="utf-8")
            self.assertIn("visual-art-direction",text)
            self.assertIn("纯 AI 视频",text)
            self.assertTrue(text.startswith("before") and text.endswith("after"))
            self.assertEqual(cfg["configure"](home)[0],"existing")
