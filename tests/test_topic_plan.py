import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOPIC = Path(__file__).resolve().parents[1] / "skills" / "brand-topic-library"
SCRIPT = TOPIC / "scripts" / "check_topic_plan.py"
review = runpy.run_path(str(SCRIPT))["review"]


def fixture():
    rows = []
    for i, (role, says, visual, action, proof) in enumerate([
        ("钩子", "空房门能开，铺上垫子呢？", "同一门口两次开门", "验收时还没搬家，先把拟用地垫放回门后试开。", "样片首镜显示有垫时门停在一半。借首段的并列结果，换成门下沿。"),
        ("痛点共鸣", "只量关门时的缝，容易漏掉这里。", "侧面拍垫边卷起", "怕量了还会碰，指出中途首次接触点。", "侧拍第二镜可见卷边。借局部特写，换成接触点。"),
        ("解决方案", "让门走完整条弧线。", "俯拍推门路线", "验收员沿实际开启方向推门，遇阻就停并贴标，比单点量缝多查了中途。", "验收表第三栏要填开启范围。自有设计，方便复验。"),
        ("演示证据", "移走再放回，看看在哪停。", "固定机位展示两次", "排除地垫影响，移开仍卡就检查门体和地面。", "样片尾镜只改变有无垫子，不能据此推断所有户型。借对照再加复验。"),
    ], 1):
        row = dict(role=role, says=says, visual=visual, solutionPoint=action, evidenceRef=proof,
                   painIds=["P"], needType="使用问题")
        if role == "解决方案":
            row["productId"] = "验收服务"
        else:
            row["benchmarkRef"] = dict(recordId="sample", segment=i)
        rows.append(row)
    return dict(segment="验房时尚未入住的住户", solutionAngle="用铺垫前后验一遍门，比只看空房多查一个情况",
                productIds=["验收服务"], painIds=["P"], benchmarks=[dict(recordId="sample")], segments=rows)


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.card = fixture()
        self.rows = self.card["segments"]

    def test_complete_plan(self):
        self.assertEqual(review(self.card), {"需修改": [], "需核实": []})

    def test_not_just_urls(self):
        for evidence in ("https://example.org/help", "参考链接：https://example.org/help", "opaque_id_0123456789", {"gap": "资料已核，画面尚未制作。"}, "待补", {}, None):
            with self.subTest(evidence=evidence):
                self.rows[0]["evidenceRef"] = evidence
                self.assertTrue(review(self.card)["需修改"])

    def test_proof_can_include_link(self):
        self.rows[0]["evidenceRef"] += " https://example.org/manual"
        self.assertFalse(review(self.card)["需修改"])

    def test_reference_location(self):
        for ref in (dict(atSec=0), dict(segment=1), dict(anchor="首次关门")):
            self.rows[0]["benchmarkRef"] = dict(recordId="sample", **ref)
            self.assertFalse(review(self.card)["需修改"])
        for ref in (dict(segment=0), dict(segment=True), dict(atSec=-1), dict(atSec=float("nan")), dict(anchor=" ")):
            self.rows[0]["benchmarkRef"] = dict(recordId="sample", **ref)
            self.assertTrue(review(self.card)["需修改"])

    def test_wrong_benchmark(self):
        self.rows[0]["benchmarkRef"]["recordId"] = "unrelated"
        self.assertTrue(review(self.card)["需修改"])

    def test_specific_gap_is_not_proof(self):
        self.rows[-1]["evidenceRef"] = {"gap": "验收员在样门复拍，要求同处再现，不能复现就删去归因"}
        result = review(self.card)
        self.assertTrue(result["需核实"])
        self.assertFalse(result["需修改"])

    def test_preserve_structured_proof(self):
        for ref in ({"material": {"recordId": "clip"}}, {"ledgerId": "ledger"}, {"workId": "sample"}):
            self.rows[-1]["evidenceRef"] = ref
            result = review(self.card)
            self.assertTrue(result["需核实"])
            self.assertFalse(result["需修改"])

    def test_repeated_action(self):
        self.rows[1]["solutionPoint"] = self.rows[0]["solutionPoint"] + " ！"
        self.assertTrue(review(self.card)["需修改"])

    def test_mismatch_and_placeholder(self):
        self.rows[2]["productId"] = "other"
        self.rows[1]["painIds"] = ["other"]
        self.rows[0]["visual"] = "待拍"
        self.assertGreaterEqual(len(review(self.card)["需修改"]), 3)

    def test_no_fake_benchmark(self):
        for row in self.rows:
            row.pop("benchmarkRef", None)
        self.assertTrue(review(self.card)["需修改"])

    def test_wrong_structure(self):
        for card in (None, {}, {"segments": ["?"]}, {"segments": "bad"}):
            self.assertTrue(review(card)["需修改"])

    def test_cli_is_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "card.json"
            for value, code in (({"item": self.card}, 0), ({"segment": "private text"}, 1)):
                raw = json.dumps(value).encode()
                f.write_bytes(raw)
                proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(SCRIPT), str(f)], capture_output=True)
                self.assertEqual(proc.returncode, code)
                self.assertNotIn(b"private text", proc.stdout + proc.stderr)
                self.assertEqual(raw, f.read_bytes())


if __name__ == "__main__":
    unittest.main()
