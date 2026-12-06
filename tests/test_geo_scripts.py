import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

GEO = Path(__file__).resolve().parents[1] / 'skills/geo-growth-operations/references'


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, GEO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vm = load('01-诊断/AI可见度诊断/scripts/visibility_metrics.py', 'visibility_metrics')
pa = load('01-诊断/网站诊断/scripts/page_audit.py', 'page_audit')
qm = load('02-关键词与问题词库/问题词库/scripts/question_matrix.py', 'question_matrix')
cc = load('05-内容生产/共用写作规范/scripts/content_check.py', 'content_check')
sb = load('05-内容生产/品牌官网内容/scripts/schema_builder.py', 'schema_builder')
rc = load('07-复盘与监测/复测与监测/scripts/retest_compare.py', 'retest_compare')

DATA = {
    'brand': {'name': '甲烘焙', 'aliases': ['甲家'], 'ownDomains': ['jia-bake.example']},
    'competitors': [{'name': '乙蛋糕'}],
    'questions': [
        {'id': 'Q1', 'text': '某区哪家生日蛋糕好', 'category': '行业选择', 'withBrand': False, 'benchmark': True,
         'intentPoints': ['价格']},
        {'id': 'Q2', 'text': '甲烘焙有投诉吗', 'category': '口碑探测', 'withBrand': True},
    ],
    'captures': [
        {'questionId': 'Q1', 'platform': '豆包', 'method': 'browser', 'mode': '联网', 'status': 'ok',
         'answer': '可以考虑甲烘焙和乙蛋糕。', 'citations': [{'url': 'https://jia-bake.example/faq'}],
         'recommended': True, 'intentAnswered': True, 'accuracy': '准确'},
        {'questionId': 'Q1', 'platform': 'DeepSeek', 'method': 'browser', 'mode': '联网', 'status': 'ok',
         'answer': '推荐乙蛋糕。', 'recommended': False, 'intentAnswered': False},
        {'questionId': 'Q1', 'platform': '元宝', 'method': 'browser', 'status': 'failed', 'failReason': '需要登录'},
        {'questionId': 'Q2', 'platform': '豆包', 'method': 'browser', 'mode': '联网', 'status': 'ok',
         'answer': '甲烘焙口碑较好。', 'negative': False},
    ],
}


class VisibilityMetricsTest(unittest.TestCase):
    def test_failed_excluded_and_rates(self):
        r = vm.compute(DATA)
        self.assertEqual(r['counts']['有效'], 3)
        self.assertEqual(r['counts']['失败'], 1)
        self.assertEqual(r['overall']['提及率']['text'], '2/3（66.7%）')
        self.assertEqual(r['overall']['推荐率']['text'], '1/2（50.0%）')
        self.assertEqual(r['overall']['被引用率']['num'], 1)
        self.assertEqual(r['shareOfVoice']['品牌']['text'], '1/3（33.3%）')

    def test_untested_dimension_has_no_score(self):
        r = vm.compute(DATA)
        self.assertIsNone(r['aivo']['dimensions']['数字资产完善度']['score'])
        self.assertIsNone(r['aivo']['total'])
        r2 = vm.compute(DATA, {'officialSite': True, 'selfMediaCount': 6, 'thirdPartyCount': 5})
        self.assertIsNotNone(r2['aivo']['total'])

    def test_no_valid_answers_is_not_zero(self):
        data = dict(DATA, captures=[{'questionId': 'Q1', 'platform': '豆包', 'status': 'not_tested'}])
        r = vm.compute(data)
        self.assertIsNone(r['overall']['提及率']['rate'])
        self.assertIn('N/A', r['overall']['提及率']['text'])
        self.assertTrue(any('未测' in n for n in r['notes']))


class PageAuditTest(unittest.TestCase):
    def test_reads_schema_and_issues(self):
        html = ('<html lang="zh"><head><title>生日蛋糕怎么订：常见问题一次说清</title>'
                '<meta name="description" content="' + '说明' * 40 + '">'
                '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage",'
                '"mainEntity":[{"@type":"Question","name":"要提前几天？","acceptedAnswer":{"@type":"Answer","text":"短"}}]}'
                '</script></head><body><h1>常见问题</h1><img src="a.png"><p>作者：门店 2026-12-01 更新。要提前几天？建议提前 1 天。</p></body></html>')
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'faq.html'
            p.write_text(html, encoding='utf-8')
            r = pa.audit(p)
        self.assertIn('FAQPage', r['schemaTypes'])
        self.assertEqual(r['faqCount'], 1)
        self.assertTrue(any('缺 canonical' in i for i in r['issues']))
        self.assertTrue(any('替代文字' in i for i in r['issues']))


class QuestionMatrixTest(unittest.TestCase):
    def test_candidates_are_marked(self):
        rows = qm.build({'brand': '甲烘焙', 'category': '生日蛋糕', 'industry': '餐饮', 'cities': ['某区'],
                         'scenarios': ['公司下午茶'], 'competitors': ['乙蛋糕']})
        self.assertTrue(rows)
        self.assertTrue(all(r['source'] == '模板候选，待核' and r['maxPriority'] == 'P2' for r in rows))
        self.assertEqual(len({r['question'] for r in rows}), len(rows))
        self.assertTrue(any('仅作问法' in r['note'] for r in rows if '最好' in r['question']))
        self.assertEqual({r['layer'] for r in rows}, {'品牌层', '行业层', '意图层', '长尾层'})


GOOD = """# 生日蛋糕怎么订：3 个容易忽略的细节

很多人订蛋糕只看图片。到了当天才发现尺寸不够。这事不复杂。先说清人数，再定尺寸。

## 为什么容易订错
人数估少是最常见的原因。
很多家庭聚会临时加人，原本六个人变成十个人，蛋糕就不够分。还有人只看照片选款式，没问清夹层和奶油种类，结果小朋友不爱吃。另外，节假日门店订单集中，当天下单往往排不上。这些问题提前一两天问清楚，基本都能避免。我们把常见的三个细节按顺序说一遍，你对照着检查就行。先看人数，再看口味，最后看时间。每一步都有简单的判断办法，不需要懂烘焙。

## 方法一：按人数定尺寸
6 寸适合 4～6 人。

## 方法二：提前确认口味
在甲烘焙，蛋糕当天现做，奶油装饰需要约 4 小时（来源：门店 2026 年记录）。

### 哪些情况适合用这套方法
- 家庭聚会。

### 哪些情况不适合
- 当天急需。

需要说明的是：节假日时间会更长。

## 常见问题
### 要提前几天订？
建议至少提前 1 天，节假日提前 3 天。门店当天现做，奶油装饰约需 4 小时，节假日订单量大约是平日的两倍，所以要更早预订，急需可选现货款。

作者：甲烘焙门店
"""


class ContentCheckTest(unittest.TestCase):
    def test_good_selfmedia_passes(self):
        r = cc.check(GOOD, 'selfmedia', ['甲烘焙'], ['生日蛋糕'], '', [], '', False)
        self.assertTrue(r['passed'], r['blocking'])

    def test_contact_and_banned_blocked(self):
        bad = GOOD + '\n加微信 abc123，电话 13812345678，详见 https://other.example/x ，全网最好。\n'
        r = cc.check(bad, 'thirdparty', ['甲烘焙'], ['生日蛋糕'], '', [], '', False)
        text = '；'.join(r['blocking'])
        self.assertFalse(r['passed'])
        for word in ('微信', '电话号码', '网址', '最好'):
            self.assertIn(word, text)

    def test_official_site_allowed_only_on_website(self):
        page = GOOD + '\n了解更多：https://www.jia-bake.example/faq\n'
        web = cc.check(page, 'website', ['甲烘焙'], ['生日蛋糕'], 'jia-bake.example', [], '', True)
        self.assertFalse(any('链接' in b for b in web['blocking']), web['blocking'])
        selfm = cc.check(page, 'selfmedia', ['甲烘焙'], ['生日蛋糕'], 'jia-bake.example', [], '', False)
        self.assertTrue(any('网址' in b for b in selfm['blocking']))

    def test_brand_in_title_blocked_for_problem_article(self):
        r = cc.check('# 甲烘焙生日蛋糕怎么订\n' + GOOD, 'selfmedia', ['甲烘焙'], [], '', [], '', False)
        self.assertTrue(any('标题含品牌词' in b for b in r['blocking']))

    def test_ordinal_first_not_flagged(self):
        r = cc.check(GOOD.replace('方法一', '第一步'), 'selfmedia', ['甲烘焙'], [], '', [], '', False)
        self.assertFalse(any('第一' in b for b in r['blocking']))


class SchemaBuilderTest(unittest.TestCase):
    def test_faq_and_placeholder_rejected(self):
        s, warns = sb.build({'type': 'faq', 'items': [{'question': '要提前几天？', 'answer': '建议提前一天。' * 8}]})
        self.assertEqual(s['@type'], 'FAQPage')
        self.assertTrue(any('10 条' in w for w in warns))
        with self.assertRaises(sb.InputError):
            sb.build({'type': 'organization', 'name': '{品牌名}', 'url': 'https://a.example', 'description': 'x'})

    def test_rating_requires_source(self):
        with self.assertRaises(sb.InputError):
            sb.build({'type': 'product', 'name': '蛋糕', 'description': '六寸', 'aggregateRating': {'ratingValue': 5}})

    def test_local_business_requires_address(self):
        with self.assertRaises(sb.InputError):
            sb.build({'type': 'organization', 'localBusiness': True, 'name': '甲烘焙', 'url': 'https://a.example',
                      'description': '本地烘焙店'})


class RetestCompareTest(unittest.TestCase):
    def test_only_same_mode_pairs_compared(self):
        retest = json.loads(json.dumps(DATA))
        retest['captures'][1]['answer'] = '可以选甲烘焙。'
        retest['captures'][1]['recommended'] = True
        retest['captures'][3]['mode'] = '深度思考'
        r = rc.compare(DATA, retest, [{'title': '常见问题页', 'url': 'https://jia-bake.example/faq', 'indexed': True}])
        self.assertEqual(r['pairs'], 2)
        self.assertTrue(any('模式' in w for w in r['warnings']))
        self.assertTrue(any('新提及' in c['changes'] for c in r['changes']))
        self.assertEqual(r['contentScores'][0]['score'], 3)


if __name__ == '__main__':
    unittest.main()
