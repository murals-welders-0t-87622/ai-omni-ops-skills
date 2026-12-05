import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/douyin-operations/references/03-创作/创作包/文案/scripts/copy_check.py'
spec = importlib.util.spec_from_file_location('copy_check', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

GOOD = """**口播正文**
[0-3s] 你炒菜粘锅，八成不是锅的问题。
[3-10s] 是锅没烧热就倒油了。冷锅冷油，什么锅都粘。
[10-22s] 我现在固定三步。空锅烧 40 秒。滴一滴水进去，水珠能在锅面滚起来。
[结尾] 先别急着换锅，今晚就试一次热锅冷油。

**话题标签**
#厨房技巧 #铁锅 #做饭 #生活小妙招
"""

BAD = """**口播正文**
大家好，今天给大家分享一款全网最低价的锅，因此特别好用，100%不粘，加微信领取优惠。
"""


def run(text, *args):
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as f:
        f.write(text)
        path = f.name
    try:
        out = subprocess.run([sys.executable, str(SCRIPT), path, '--json', *args],
                             capture_output=True, text=True, encoding='utf-8')
        return out.returncode, json.loads(out.stdout)
    finally:
        Path(path).unlink()


class CopyCheckTests(unittest.TestCase):
    def test_body_extraction_skips_labels_and_tags(self):
        lines = mod.extract_body(GOOD)
        self.assertTrue(lines[0].startswith('你炒菜粘锅'))
        self.assertFalse(any(line.startswith('#') for line in lines))

    def test_clean_script_passes_delivery_line(self):
        code, result = run(GOOD)
        self.assertEqual(code, 0)
        self.assertGreaterEqual(result['total'], 85)
        self.assertEqual(result['hard_hits'], [])

    def test_bad_script_fails_and_reports_reasons(self):
        code, result = run(BAD)
        self.assertEqual(code, 1)
        words = {h['word'] for h in result['hard_hits']}
        self.assertIn('100%', words)
        self.assertTrue(any('微信' in w for w in words))
        self.assertTrue(any('大家好' in n for n in result['hook_notes']))

    def test_precheck_terms_are_used_when_available(self):
        _, result = run(GOOD)
        self.assertTrue(result['precheck_terms'])

    def test_platform_changes_tag_expectation(self):
        _, douyin = run(GOOD)
        _, xhs = run(GOOD, '--platform', 'xiaohongshu')
        self.assertEqual(douyin['tag_score'], 10)
        self.assertLess(xhs['tag_score'], 10)
        self.assertEqual(xhs['platform'], 'xiaohongshu')

    def test_voiceover_uses_slower_rate(self):
        _, spoken = run(GOOD)
        _, voice = run(GOOD, '--voiceover')
        self.assertGreater(voice['duration'], spoken['duration'])


if __name__ == '__main__':
    unittest.main()
