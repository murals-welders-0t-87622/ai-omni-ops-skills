import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/douyin-operations/references/03-创作/创作包/检查/scripts/precheck_scan.py'
spec = importlib.util.spec_from_file_location('precheck_scan', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
TERMS = mod.load_terms()


def terms_of(result):
    return {h['term'] for h in result['hits']}


class PrecheckScanTests(unittest.TestCase):
    def test_term_data_is_our_schema(self):
        self.assertEqual(TERMS['schemaVersion'], 1)
        ids = [t['id'] for t in TERMS['terms']]
        self.assertEqual(len(ids), len(set(ids)))
        for t in TERMS['terms']:
            self.assertIn(t['level'], ('必改候选', '复核', '提示'))
            self.assertIn(t['scope'], ('all', 'commercial'))

    def test_absolute_claim_hits_in_commercial_content(self):
        r = mod.scan('这款锅是全网最低价，销量第一。', commercial=True, terms=TERMS)
        self.assertIn('销量第一', terms_of(r))
        self.assertTrue(any(h['rule'] == 'SY-01' and h['level'] == '必改候选' for h in r['hits']))

    def test_non_commercial_skips_commercial_scope(self):
        r = mod.scan('这是我心里最强的一部电影。', commercial=False, terms=TERMS)
        self.assertNotIn('最强', terms_of(r))

    def test_ordinal_first_is_not_absolute_claim(self):
        r = mod.scan('第一次用的时候，第一步先烧锅。', commercial=True, terms=TERMS)
        self.assertNotIn('第一', terms_of(r))

    def test_industry_gating(self):
        text = '这门课包过，学完就去考。'
        off = mod.scan(text, commercial=True, terms=TERMS, auto_industry=False)
        on = mod.scan(text, commercial=True, industries=('education',), terms=TERMS, auto_industry=False)
        self.assertNotIn('包过', terms_of(off))
        self.assertIn('包过', terms_of(on))

    def test_industry_signals_from_content(self):
        r = mod.scan('这只股票我看好，基金也在买，跟我买就行。', commercial=True, terms=TERMS)
        self.assertIn('finance', r['summary']['industry_signals'])
        self.assertIn('跟我买', terms_of(r))

    def test_platform_gating(self):
        text = '想要清单的去小绿书搜我。'
        dy = mod.scan(text, platforms=('douyin',), terms=TERMS)
        xhs = mod.scan(text, platforms=('xiaohongshu',), terms=TERMS)
        self.assertNotIn('小绿书', terms_of(dy))
        self.assertIn('小绿书', terms_of(xhs))

    def test_brand_blacklist_and_whitelist(self):
        md = ('## 黑名单\n\n| 词或正则 | 为什么 | 平台 | 级别 | 判法 |\n|---|---|---|---|---|\n'
              '| 秒出图 | 法务要求不用 | 全部 | 必改 | 见词即报 |\n'
              '| re:七天(交付\\|上线) | 交付周期不承诺 | 抖音 | 建议改 | 语境判 |\n\n'
              '## 白名单\n\n| 词 | 情境说明 |\n|---|---|\n| 账号诊断治疗 | 本品牌服务名，与医疗无关 |\n')
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'rules.md'
            p.write_text(md, encoding='utf-8')
            rules = mod.load_brand_rules(p)
        self.assertEqual(rules['blacklist'][0]['mode'], '见词即报')
        self.assertTrue(rules['blacklist'][1]['regex'])
        r = mod.scan('我们秒出图，七天上线，还提供账号诊断治疗。', platforms=('douyin',), brand_rules=rules, terms=TERMS)
        self.assertEqual({h['term'] for h in r['brand_hits']}, {'秒出图', '七天上线'})
        self.assertNotIn('治疗', terms_of(r))
        self.assertTrue(any(h['term'] == '治疗' for h in r['suppressed']))

    def test_myth_hint(self):
        r = mod.scan('这个月赚米不少。', terms=TERMS)
        self.assertTrue(r['myths'])

    def test_contact_regex(self):
        r = mod.scan('有问题打13812345678。', terms=TERMS)
        self.assertTrue(any(h['category'] == '站外导流' for h in r['hits']))

    def test_merged_source_term_hits(self):
        merged = [t for t in TERMS['terms'] if t.get('from') == 'self-media-precheck']
        self.assertTrue(merged)
        r = mod.scan('这套方法0基础变现，你也能复制。', commercial=True, terms=TERMS)
        hit = next(h for h in r['hits'] if h['term'] == '0基础变现')
        self.assertEqual(hit['rule'], 'SY-07')
        self.assertEqual(hit['source'], '发布前审词条')

    def test_regex_myth_and_industry_alias(self):
        r = mod.scan('有事找我薇信。', terms=TERMS)
        self.assertTrue(any(m.get('myth') for m in r['myths']))
        a = mod.scan('这支水光针效果很好。', industries=('medical_beauty',), terms=TERMS, auto_industry=False)
        self.assertIn('medical', a['summary']['industries_applied'])
        self.assertIn('水光针', terms_of(a))

    def test_wordlist_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'words.md'
            p.write_text('# 品牌词表\n速成|不承诺学习速度\n', encoding='utf-8')
            words = mod.load_wordlist(p)
        r = mod.scan('三天速成。', brand_rules={'blacklist': words, 'whitelist': []}, terms=TERMS)
        self.assertEqual([h['term'] for h in r['brand_hits']], ['速成'])

    def test_cli_json_smoke(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'draft.txt'
            p.write_text('加我微信领资料，效果100%。', encoding='utf-8')
            out = subprocess.run([sys.executable, str(SCRIPT), '--file', str(p), '--json', '--platform', 'douyin'],
                                 capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(out.returncode, 0)
        data = json.loads(out.stdout)
        self.assertGreaterEqual(data['summary']['hits'], 2)


if __name__ == '__main__':
    unittest.main()
