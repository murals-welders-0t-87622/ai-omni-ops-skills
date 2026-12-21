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
cal = load('04-优化方案/营销日历/scripts/calendar_check.py', 'calendar_check')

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

    def test_source_rate_and_domain_rank(self):
        data = {
            'brand': {'name': '甲', 'ownDomains': ['jia.example']},
            'competitors': [{'name': '乙', 'domains': ['yi.example']}],
            'questions': [{'id': 'Q1', 'text': '哪家好', 'category': '行业选择'},
                          {'id': 'Q2', 'text': '是什么', 'category': '行业选择'}],
            'captures': [
                {'questionId': 'Q1', 'platform': '豆包', 'status': 'ok', 'answer': '甲',
                 'citations': [{'url': 'https://www.jia.example/a'}, {'url': 'https://jia.example/b'},
                               {'url': 'https://media.example/x'}],
                 'searchQueries': ['某地 推荐', '甲 乙 对比']},
                {'questionId': 'Q1', 'platform': 'DeepSeek', 'status': 'ok', 'answer': '乙',
                 'citations': ['https://yi.example/p', 'https://media.example/y']},
                {'questionId': 'Q2', 'platform': '豆包', 'status': 'ok', 'answer': '定义', 'citations': []},
                {'questionId': 'Q2', 'platform': '元宝', 'status': 'failed', 'failReason': '需要登录'},
            ],
        }
        src = vm.compute(data)['sources']
        self.assertEqual(src['信源率']['text'], '2/3（66.7%）')
        self.assertEqual(src['分题信源率']['Q2']['rate'], 0.0)
        self.assertEqual([x['questionId'] for x in src['低信源问题']], ['Q2'])
        rank = {r['域名']: r for r in src['信源排行']}
        self.assertEqual(rank['jia.example']['被引用回答数'], 1)  # 同一回答同一域名只计一次
        self.assertTrue(rank['jia.example']['自有'])
        self.assertEqual(rank['media.example']['被引用回答数'], 2)
        self.assertEqual(rank['yi.example']['竞品'], '乙')
        self.assertEqual(src['引用竞品域名的回答'], {'乙': 1})
        self.assertEqual(src['检索词']['DeepSeek｜browser'], '不展示或未记录')
        self.assertEqual(src['检索词']['豆包｜browser']['展示检索词的回答'], 1)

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


def calendar(**over):
    base = {
        'period': {'startDate': '2026-12-14', 'endDate': '2026-12-20'},
        'weeklyBudget': 1000,
        'focusQuestions': ['I03'],
        'items': [
            {'id': 'g1', 'date': '2026-12-14', 'kind': 'self_media', 'channel': '公众号', 'questionIds': ['I03'],
             'title': '生日蛋糕怎么选', 'points': ['先看价格区间'], 'knowledgeRefs': ['KB-1'],
             'answerSnippet': '甲烘焙的六寸生日蛋糕建议至少提前一天预订，节假日提前三天；当天急需可以选门店现货款，但图案不能定制。',
             'slot': '20:00'},
            {'id': 'g2', 'date': '2026-12-15', 'kind': 'third_party', 'mediaName': '某行业网', 'column': '行业稿',
             'price': 600, 'quotedAt': '2026-12-12', 'questionIds': ['I03'], 'expectedTarget': '两周内收录',
             'status': '建议下单'},
        ],
    }
    base.update(over)
    return base


class CalendarCheckTest(unittest.TestCase):
    def test_within_budget_passes(self):
        r = cal.check(calendar())
        self.assertTrue(r['ok'], r['errors'])
        self.assertEqual(r['summary']['预算状态'], '未超出')
        self.assertEqual(r['summary']['第三方报价合计（元）'], 600)

    def test_over_budget_is_blocked_with_amount(self):
        items = calendar()['items'] + [
            {'id': 'g3', 'date': '2026-12-18', 'kind': 'third_party', 'mediaName': '另一家', 'column': '新闻稿',
             'price': 700, 'quotedAt': '2026-12-12', 'questionIds': ['I03'], 'expectedTarget': '收录'}]
        r = cal.check(calendar(items=items))
        self.assertFalse(r['ok'])
        self.assertEqual(r['summary']['预算状态'], '超出')
        self.assertEqual(r['summary']['超出（元）'], 300)

    def test_unset_budget_blocks_third_party_items(self):
        r = cal.check(calendar(weeklyBudget=None))
        self.assertEqual(r['summary']['预算状态'], '未设置')
        self.assertTrue(any('先请用户' in e for e in r['errors']))
        only_self = [i for i in calendar()['items'] if i['kind'] == 'self_media']
        r2 = cal.check(calendar(weeklyBudget=None, items=only_self))
        self.assertTrue(r2['ok'], r2['errors'])

    def test_server_shape_from_save_geo_marketing_calendar(self):
        snippet = '甲烘焙的六寸生日蛋糕建议至少提前一天预订，节假日提前三天；当天急需可以选门店现货款，但图案不能定制。'
        data = {
            'period': {'startDate': '2026-12-14', 'endDate': '2026-12-20'}, 'weeklyBudget': 500,
            'focusQuestions': ['I03'],
            'items': [
                {'date': '2026-12-14', 'contents': [
                    {'platform': 'geo', 'title': '生日蛋糕怎么选', 'publishSlot': '20:00',
                     'geoPlan': {'kind': 'self_media', 'channel': '公众号', 'targetQuestions': ['I03'],
                                 'keyPoints': ['先看价格区间'], 'knowledgeRefs': [{'fileId': 'f1'}],
                                 'answerSnippet': snippet}}]},
                {'date': '2026-12-15', 'contents': [
                    {'platform': 'geo', 'title': '行业稿',
                     'geoPlan': {'kind': 'third_party', 'mediaResourceId': 'm1', 'mediaName': '某行业网',
                                 'mediaColumn': '行业稿', 'price': 800, 'targetQuestions': ['I03'],
                                 'indexTarget': '两周内收录'}}]},
            ],
        }
        r = cal.check(data)
        self.assertEqual(r['summary']['自媒体条目'], 1)
        self.assertEqual(r['summary']['第三方条目'], 1)
        self.assertEqual(r['summary']['预算状态'], '超出')
        self.assertEqual(r['summary']['超出（元）'], 300)
        self.assertTrue(any('报价日期' in w for w in r['warnings']))

    def test_same_media_gap_and_missing_fields(self):
        items = calendar()['items'] + [
            {'id': 'g4', 'date': '2026-12-16', 'kind': 'third_party', 'mediaName': '某行业网', 'column': '行业稿',
             'price': 100, 'quotedAt': '2026-12-12', 'questionIds': ['I03'], 'expectedTarget': '收录'},
            {'id': 'g5', 'date': '2026-12-22', 'kind': 'self_media', 'channel': '知乎', 'questionIds': ['I03']}]
        r = cal.check(calendar(items=items, weeklyBudget=5000))
        text = ' | '.join(r['errors'])
        self.assertIn('间隔不足 3 天', text)
        self.assertIn('不在本期', text)
        self.assertIn('缺标准答案片段', text)

    def test_period_must_be_seven_days(self):
        r = cal.check(calendar(period={'startDate': '2026-12-14', 'endDate': '2026-12-21'}))
        self.assertTrue(any('7 天' in e for e in r['errors']))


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


planner = load('06-投放与发布/自有渠道发布/scripts/article_plan.py', 'article_plan')


def sample(work='w', count=3):
    return {'workId':work, 'view':{
        'source':{'kind':'article', 'revision':'r', 'title':'顾客该找谁', 'body':'<p>查签收单。</p>'},
        'catalog':[{'platform':str(k), 'trial':k > 0} for k in range(count+1)],
        'accounts':[{'id':'a'+str(k), 'platform':str(k), 'loginCheck':'on_submit'} for k in range(count)],
        'history':[]}}


class PlatformPlanTest(unittest.TestCase):
    def test_per_article_not_first_channel(self):
        rows = [sample('first'), sample('second')]
        rows[0]['view']['history'] = [{'platform':'0', 'status':'confirm'}]
        out = planner.plan(rows)
        self.assertEqual([len(x['previews'][0]['targets']) for x in out], [2,3])
        self.assertEqual(out[0]['coverage'][0]['state'], 'check_history')
        self.assertEqual(out[1]['coverage'][-1]['state'], 'unbound')
        self.assertNotIn('body', str(out))

    def test_selection_is_per_platform(self):
        row = sample()
        row['view']['accounts'].append({'platform':'0', 'id':'other'})
        self.assertEqual(planner.plan_article(row)['coverage'][0]['state'],'choose_account')
        row['selected'] = {'0':['other']}
        self.assertEqual(planner.plan_article(row)['previews'][0]['targets'][0],{'id':'other'})
        row['selected'] = {'0':['other','a0']}
        self.assertEqual(len(planner.plan_article(row)['previews'][0]['targets']),4)
        row['selected'] = {'1':['other']}
        with self.assertRaises(ValueError):
            planner.plan_article(row)

    def test_brand_choice_is_not_an_order_or_a_fallback(self):
        row = dict(sample(), brandId='b')
        row['view']['accounts'].append({'platform':'0', 'id':'other', 'created':'now'})
        policy = {'brandId':'b', 'accounts':{'0':{'id':'other','created':'now'}}}
        self.assertEqual(planner.plan([row],policy)[0]['previews'][0]['targets'][0],{'id':'other'})
        row['view']['accounts'][-1]['created']='later'
        self.assertEqual(planner.plan([row],policy)[0]['coverage'][0]['state'],'check_binding')
        row['view']['accounts'].pop()
        self.assertEqual(len(planner.plan([row],policy)[0]['previews'][0]['targets']),2)
        row['brandId']='foreign'
        with self.assertRaises(ValueError):
            planner.plan([row],policy)

    def test_batch_and_protected_receipts(self):
        row = sample(count=82)
        self.assertEqual([len(x['targets']) for x in planner.plan_article(row)['previews']], [40,40,2])
        for status in ('manual','pending','draft','review','unknown','failed','not_sent','preflight_failed'):
            row = sample()
            row['view']['history'] = [{'platform':'0', 'status':status}]
            row['sentPlatforms']=['1']
            row['view']['accounts'][2]['loginCheck']='required'
            self.assertEqual(len(planner.plan_article(row)['previews']), int(status in ('not_sent','preflight_failed')))

    def test_malformed_and_unreviewed(self):
        row = sample()
        row['view']['source']['body']='<header>图文待审</header><p>公开部分</p>'
        self.assertFalse(planner.plan_article(row)['previews'])
        with self.assertRaises(ValueError):
            planner.plan([row,row])
        row['view']['history']=[{'platform':'0','workId':'foreign'}]
        with self.assertRaises(ValueError):
            planner.plan_article(row)


class ContentCheckTest(unittest.TestCase):
    def test_plain_narrative_without_required_headings(self):
        phrases = ['收件人说没拿到包裹。','先核对楼栋。','配送记录和地址不一致。','请配送员确认交接点。','如果只写前台，就不能认定送错。']
        review = {k:{'quote':q, 'why':'对应读者的判断依据'+k} for k,q in zip(
            ['opening','answer','evidence','action','boundary'],phrases)}
        def check():
            return cc.check('# 包裹到哪了\n'+''.join(phrases),'selfmedia',[],[],'',[],'',False,review=review)
        result = check()
        self.assertTrue(result['passed'],result)
        self.assertEqual(len(result['editorial']['matched']),5)
        self.assertFalse(any('常见问题' in w for w in result['warnings']))
        review['action']['quote'] = '另一个版本的做法'
        self.assertFalse(check()['passed'])
        review['action'] = review['answer']
        self.assertFalse(check()['passed'])
        del review['answer']
        self.assertFalse(check()['passed'])

    def test_internal_tags_never_ship(self):
        for text in ['# 包裹到哪了','标题 · 图文待审\n正文','标题_V01（待审）\n正文','标题\n正文\n生成编号：示例']:
            self.assertFalse(cc.check(text,'selfmedia',[],[],'',[],'',False)['passed'])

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


class EvidenceBoundaryTest(unittest.TestCase):
    def one(self, **fields):
        return dict(DATA, captures=[dict(DATA['captures'][0], **fields)])

    def test_domain_and_article_identity(self):
        false_links = ['https://other.example/?next=jia-bake.example',
                       'https://notjia-bake.example/faq', 'https://jia-bake.example.other.example/faq']
        r = vm.compute(self.one(citations=false_links))
        self.assertEqual(r['overall']['被引用率']['num'], 0)
        self.assertEqual(r['sources']['引用自有域名的回答'], 0)
        self.assertEqual(vm.compute(self.one(citations=['https://m.jia-bake.example/post']))
                         ['overall']['被引用率']['num'], 1)
        data = self.one(citations=['https://media.example/read?id=12&utm_medium=x#abc'])
        urls = ['read?id=123', 'read?id=12', 'Read?id=12', 'read', 'read?id=1']
        scores = rc.compare(data, data, [dict(url='https://media.example/' + u) for u in urls])
        self.assertEqual([x['citedBy'] for x in scores['contentScores']], [[], ['豆包'], [], [], []])

    def test_sources_missing_vs_observed_empty(self):
        for value in (None, [{}], ['https://['], ['no link']):
            r = vm.compute(self.one(citations=value))
            self.assertIsNone(r['sources']['信源率']['rate'])
            self.assertIsNone(r['overall']['被引用率']['rate'])
        self.assertEqual(vm.compute(self.one(citations=[]))['overall']['被引用率']['rate'], 0)
        self.assertIsNone(vm.compute(self.one(citationsKnown=False))['overall']['被引用率']['rate'])
        self.assertIsNone(vm.compute(dict(DATA, brand={'name': '甲烘焙'}))['overall']['被引用率']['rate'])

    def test_rank_only_when_declared(self):
        r = vm.compute(self.one(online=True, answer='先选乙蛋糕，再选甲家。', recommendationOrder=['乙蛋糕', '甲家']))
        natural = r['byScope']['自然题']
        self.assertEqual(natural['首位推荐率']['rate'], 0)
        self.assertEqual(natural['前三推荐率']['rate'], 1)
        self.assertEqual(r['byCondition'][0]['metrics']['有效'], 1)
        only_other = vm.compute(self.one(online=True, answer='首推乙蛋糕', recommended=False,
                                         recommendationOrder=['乙蛋糕']))
        self.assertEqual(only_other['byScope']['自然题']['首位推荐率']['text'], '0/1（0.0%）')
        for values in ({}, {'online': True, 'recommendationOrder':['未出现']}, {'online': False, 'recommendationOrder': ['甲家']},
                       {'online': True, 'recommendationOrder': ['甲家', '甲烘焙']}):
            self.assertIsNone(vm.compute(self.one(**values))['byScope']['自然题']['首位推荐率']['rate'])

    def test_brand_prompt_not_natural(self):
        data = self.one(online=True, recommendationOrder=['甲家'])
        data['questions'] = [dict(DATA['questions'][0], text='甲家怎样？')]
        report = vm.compute(data)
        self.assertEqual(report['byScope']['点名题']['有效'], 1)
        self.assertEqual(report['byScope']['自然题']['有效'], 0)
        self.assertIsNone(report['overall']['推荐率']['rate'])
        self.assertIsNone(report['shareOfVoice']['品牌']['rate'])
        self.assertIsNone(report['byScope']['点名题']['前三推荐率']['rate'])

    def test_no_fake_baseline(self):
        for changes in ({'simulated': True}, {'historical': True}, {'method': 'mock'}, {'status': None},
                        {'answer': ' '}, {'status': 'not_tested'}, {'status': 'failed'}):
            data = self.one(**changes)
            self.assertEqual(vm.compute(data)['counts']['有效'], 0)
            self.assertEqual(rc.compare(data, DATA)['pairs'], 0)
        self.assertIsNone(vm.compute(DATA, {})['aivo']['total'])
        self.assertIsNone(vm.compute(DATA, {'officialSite': True})['aivo']['total'])

    def test_setting_and_question_changes(self):
        a = self.one()
        for change in ({'region': '其他'}, {'model': '另一版'}, {'surface': 'app'},
                       {'newSession': True}, {'online': False}, {'loginState': '已登录'}):
            self.assertEqual(rc.compare(a, self.one(**change))['pairs'], 0)
        for change in ({'questions': []}, {'brand': {'name':'乙'}},
                       {'questions': [dict(DATA['questions'][0], withBrand=True)]},
                       {'questions': [dict(DATA['questions'][0], text='换题')]}):
            self.assertEqual(rc.compare(a, dict(a, **change))['pairs'], 0)

    def test_same_denominator_and_lost_citation(self):
        retest = self.one(recommended=None, citations=[])
        r = rc.compare(self.one(), retest)
        self.assertEqual(r['metrics']['推荐率']['可比较对数'], 0)
        self.assertIn('N/A', r['metrics']['推荐率']['基线'])
        self.assertIn('丢失引用', r['changes'][0]['changes'])
        self.assertNotIn('丢失引用', rc.to_md(rc.compare(self.one(), self.one(citations=None))))
        self.assertEqual(rc.compare(self.one(), self.one(citations=None))['metrics']['被引用率']['可比较对数'], 0)

    def test_never_pool_modes_or_duplicate_question_ids(self):
        new = self.one()
        new['captures'].append(dict(new['captures'][0], online=True, surface='app'))
        self.assertEqual(len(rc.compare(new, new)['byCondition']), 2)
        self.assertEqual(len(vm.compute(new)['byCondition']), 2)
        dup = dict(new, questions=new['questions'] * 2)
        self.assertEqual(vm.compute(dup)['counts']['有效'], 0)
        self.assertEqual(rc.compare(dup, new)['pairs'], 0)

    def test_repeat_visits_need_ids(self):
        base = self.one()
        dup = dict(base, captures=base['captures'] * 2)
        self.assertEqual(vm.compute(dup)['counts']['有效'], 0)
        self.assertEqual(rc.compare(dup, base)['pairs'], 0)
        rows = [dict(r, sampleId=str(i)) for i, r in enumerate(dup['captures'])]
        self.assertEqual(rc.compare(dict(base, captures=rows), dict(base, captures=rows[::-1]))['pairs'], 2)

    def test_no_article_score_on_unobserved_question(self):
        result = rc.compare(self.one(), self.one(), [dict(url='https://jia-bake.example/faq', questions=['Q2'])])
        self.assertEqual(result['contentScores'][0]['citedBy'], [])
        self.assertIn('待查', result['contentScores'][0]['score'])

    def test_article_claims_and_overlap(self):
        claim = '本期试验有12家门店提交记录。'
        ledger = [dict(text=claim, source='示例表第2行', asOf='本期', scope='去重门店', status='approved')]
        def review(text, facts=None, prev=None):
            issues, notes = [], []
            stats = cc.review_text(text, facts, prev, issues, notes)
            return issues, notes, stats
        self.assertEqual(review(claim, ledger)[2]['matched'], 1)
        self.assertEqual(review(claim.replace('12', '120'), ledger)[2]['unmatchedLines'], [1])
        self.assertTrue(review(claim, [dict(ledger[0], status='pending')])[0])
        self.assertTrue(review(claim, [dict(ledger[0], source='')])[0])
        self.assertFalse(review(claim)[0])
        self.assertTrue(review(claim)[1])
        phrase = '填报的时候先把重复登记的门店去掉，保留原始编号，最后再核对总数。'
        self.assertEqual(review(phrase, [], phrase)[2]['repeatedLines'], [1])
        self.assertTrue(cc.check(GOOD + '\n' + claim, 'thirdparty', [], [], '', [], '', False,
                                 facts=[])['evidence']['unmatchedLines'])


if __name__ == '__main__':
    unittest.main()
