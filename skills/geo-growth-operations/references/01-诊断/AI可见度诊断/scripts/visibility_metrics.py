#!/usr/bin/env python3
"""GEO 可见度指标计算（只读，标准库）。

读 AI 回答采集记录 JSON（格式见 AI回答采集规程.md），输出：
  四项指标（提及率、推荐率、声量占比、意图回答率）＋被引用率、负面率、描述错误数，
  分平台、分采集方式、分类别明细，AIVO 可算维度，失败与未测清单，自动判定待复核清单；
  以及信源一节（2.14.0）：信源率（有引用来源的有效回答 ÷ 有效回答，分平台、分题）、
  信源排行（按域名统计，同一回答同一域名只计一次）、品牌自有域名与竞品域名被引用次数、
  平台展示的 AI 检索词清单（没展示的平台写“不展示”，不算 0 个）。

区分自然题与点名题，联网明确排序单列。信源与引用只按可判断的记录计算。
原则：只有 status=ok 的实测记录进分母；失败、未测单列；分母为 0 写 N/A，不写 0%；
没有数据的 AIVO 维度写“未测”，四维齐全才出总分。

用法:
  python visibility_metrics.py captures.json [--assets assets.json] [--format json|md]

assets.json（可选，数字资产盘点结果，只填真实查到的数）:
  {"officialSite": true, "officialSiteThin": false, "selfMediaCount": 6, "thirdPartyCount": 3}

参照 GEO 诊断报告技能（geo-diag-report 4.1.0）的 AIVO 四维锚定区间改写；不采用其虚拟收录与默认分。
信源排行的计数口径参照新榜智汇公开的 AI 信源研究说明（真实提问、按被引用次数、同一回答同源只计一次）。
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

evidence = SimpleNamespace(**run_path(str(
    Path(__file__).resolve().parents[3] / '00-统筹/scripts/geo_evidence.py'
)))

RECOMMEND_CATEGORIES = evidence.RECOMMEND_CATEGORIES
SENTIMENT_CATEGORIES = {'口碑探测', '口碑'}


def ratio(num, den):
    if not den:
        return {'num': num, 'den': 0, 'rate': None, 'text': 'N/A（有效样本 0）'}
    r = num / den
    return {'num': num, 'den': den, 'rate': round(r, 4), 'text': f'{num}/{den}（{r * 100:.1f}%）'}


def names_of(entity):
    out = [entity.get('name', '')] + list(entity.get('aliases', []))
    return [n for n in out if n]


def contains_any(text, names):
    low = (text or '').lower()
    return any(n.lower() in low for n in names)


def judge(cap, field, brand_names, review):
    """人工判定优先；只对“提及”做自动判定并列入待复核。"""
    val = cap.get(field)
    if isinstance(val, bool):
        return val
    if field == 'mentioned':
        auto = contains_any(cap.get('answer', ''), brand_names)
        review.append({'questionId': cap.get('questionId'), 'platform': cap.get('platform'),
                       'field': 'mentioned', 'auto': auto})
        return auto
    return None


cited_own = evidence.cited
domain_of = evidence.host
matches = evidence.belongs
cite_urls = evidence.urls


def source_profile(valid, questions, brand, competitors, top=20):
    """信源率、信源排行、自有与竞品域名、检索词。只看有效回答。"""
    own = brand.get('ownDomains', [])
    per_platform = defaultdict(lambda: [0, 0])
    per_question = defaultdict(lambda: [0, 0])
    rank_all = Counter()
    rank_platform = defaultdict(Counter)
    own_hits, comp_hits = 0, Counter()
    queries = defaultdict(Counter)
    shown = defaultdict(lambda: [0, 0])  # 平台: [展示了检索词的回答数, 检索词总数]
    for c in valid:
        plat = f"{c.get('platform')}｜{c.get('method', 'browser')}"
        hosts = {h for h in (domain_of(u) for u in cite_urls(c)) if h}
        has = bool(hosts)
        group_totals = (per_platform[plat], per_question[c['questionId']])
        if has or evidence.sources_known(c):
            for totals in group_totals:
                totals[1] += 1
                totals[0] += int(has)
        for h in hosts:
            rank_all[h] += 1
            rank_platform[plat][h] += 1
        if any(matches(h, own) for h in hosts):
            own_hits += 1
        for comp in competitors:
            if any(matches(h, comp.get('domains', [])) for h in hosts):
                comp_hits[comp['name']] += 1
        if 'searchQueries' in c:
            sq = [q for q in (c.get('searchQueries') or []) if q]
            shown[plat][0] += 1
            shown[plat][1] += len(sq)
            for q in sq:
                queries[plat][q] += 1
    low = []
    for qid, (n, d) in per_question.items():
        if d and n / d < 0.5:
            low.append({'questionId': qid, 'text': questions.get(qid, {}).get('text', ''), '信源率': ratio(n, d)['text']})
    search = {}
    for plat in per_platform:
        if shown[plat][0]:
            search[plat] = {'展示检索词的回答': shown[plat][0],
                            '平均检索词数': round(shown[plat][1] / shown[plat][0], 1),
                            '检索词': [{'词': q, '次数': k} for q, k in queries[plat].most_common()]}
        else:
            search[plat] = '不展示或未记录'
    return {
        '信源率': ratio(sum(v[0] for v in per_platform.values()), sum(v[1] for v in per_platform.values())),
        '分平台信源率': {p: ratio(*v) for p, v in sorted(per_platform.items())},
        '分题信源率': {str(q): ratio(*v) for q, v in sorted(per_question.items(), key=lambda x: str(x[0]))},
        '低信源问题': low,
        '信源排行': [{'域名': h, '被引用回答数': k, '自有': matches(h, own),
                  '竞品': next((cp['name'] for cp in competitors if matches(h, cp.get('domains', []))), None)}
                 for h, k in rank_all.most_common(top)],
        '分平台信源排行': {p: [{'域名': h, '被引用回答数': k} for h, k in cnt.most_common(10)]
                     for p, cnt in sorted(rank_platform.items())},
        '引用自有域名的回答': own_hits,
        '引用竞品域名的回答': dict(comp_hits),
        '检索词': search,
    }


def score_band(value, bands):
    """bands: [(下限, 区间下, 区间上)] 从高到低；返回区间中点和区间文本。"""
    for low, a, b in bands:
        if value >= low:
            return round((a + b) / 2), f'{a}～{b}'
    return None, ''


def compute(data, assets=None):
    brand = data.get('brand', {})
    brand_names = names_of(brand)
    domains = brand.get('ownDomains', [])
    competitors = data.get('competitors', [])
    questions = evidence.question_map(data)
    caps = data.get('captures', [])

    valid, failed, untested, review = [], [], [], []
    seen = Counter(evidence.capture_key(c) for c in caps if evidence.status(c) == 'ok')
    for c in caps:
        st = evidence.status(c)
        error = ''
        if st == 'ok' and c.get('questionId') not in questions:
            error = '找不到原题'
        elif st == 'ok' and seen[evidence.capture_key(c)] > 1:
            error = '同一采样记录重复，核对原回执或补充独立样本号'
        if error:
            failed.append({'questionId': c.get('questionId'), 'platform': c.get('platform'), 'reason': error})
            continue
        if st == 'ok':
            valid.append(c)
        elif st == 'not_tested':
            untested.append({'questionId': c.get('questionId'), 'platform': c.get('platform')})
        else:
            failed.append({'questionId': c.get('questionId'), 'platform': c.get('platform'),
                           'reason': c.get('failReason') or '核对采集状态、平台和回答原文'})

    def bucket(rows):
        m = {'mention': [0, 0], 'recommend': [0, 0], 'intent': [0, 0], 'cited': [0, 0],
             'negative': [0, 0], 'errors': 0}
        for c in rows:
            q = questions.get(c.get('questionId'), {})
            cat = q.get('category', '')
            mentioned = judge(c, 'mentioned', brand_names, review if rows is valid else [])
            m['mention'][1] += 1
            m['mention'][0] += int(bool(mentioned))
            hit = cited_own(c, domains)
            if hit is not None:
                m['cited'][1] += 1
                m['cited'][0] += int(hit)
            if cat in RECOMMEND_CATEGORIES and evidence.scope(q, brand_names) == '自然题':
                rec = c.get('recommended')
                if isinstance(rec, bool):
                    m['recommend'][1] += 1
                    m['recommend'][0] += int(bool(rec))
            if q.get('intentPoints') and isinstance(c.get('intentAnswered'), bool):
                m['intent'][1] += 1
                m['intent'][0] += int(bool(c['intentAnswered']))
            if cat in SENTIMENT_CATEGORIES and isinstance(c.get('negative'), bool):
                m['negative'][1] += 1
                m['negative'][0] += int(bool(c['negative']))
            if c.get('accuracy') == '错误':
                m['errors'] += 1
        return {'提及率': ratio(*m['mention']), '推荐率': ratio(*m['recommend']),
                '意图回答率': ratio(*m['intent']), '被引用率': ratio(*m['cited']),
                '负面率': ratio(*m['negative']), '描述错误数': m['errors']}

    overall = bucket(valid)
    scope_groups = {'自然题': [], '点名题': [], '待分类': []}
    by_condition = defaultdict(list)
    for c in valid:
        group = evidence.scope(questions[c['questionId']], brand_names)
        scope_groups[group].append(c)
        by_condition[(c['platform'], c.get('method', 'browser'), *evidence.setting(c), group)].append(c)

    def segment(rows, group):
        out = bucket(rows)
        ranks = [evidence.ranked(c, brand_names) for c in rows] if group == '自然题' else []
        known = [r for r in ranks if r is not None]
        out.update({'有效': len(rows), '首位推荐率': ratio(known.count(1), len(known)),
                    '前三推荐率': ratio(sum(1 <= r <= 3 for r in known), len(known))})
        return out

    by_scope = {group: segment(rows, group) for group, rows in scope_groups.items()}
    keys = evidence.CONDITIONS + ('scope',)
    conditions = [dict(zip(keys, k), metrics=segment(rows, k[-1])) for k, rows in by_condition.items()]
    by_platform = {}
    groups = defaultdict(list)
    for c in valid:
        groups[(c.get('platform'), c.get('method', 'browser'))].append(c)
    for (p, meth), rows in sorted(groups.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
        by_platform[f'{p}｜{meth}'] = bucket(rows)
    by_category = {}
    cgroups = defaultdict(list)
    for c in valid:
        cgroups[questions.get(c.get('questionId'), {}).get('category', '未分类')].append(c)
    for cat, rows in cgroups.items():
        by_category[cat] = bucket(rows)

    # 声量占比：竞品对照题，品牌与竞品被提及次数
    bench = [c for c in scope_groups['自然题'] if questions[c['questionId']].get('benchmark') is True]
    counts = {brand.get('name', '品牌'): 0}
    for comp in competitors:
        counts[comp['name']] = 0
    for c in bench:
        ans = c.get('answer', '')
        b = c.get('mentioned')
        counts[brand.get('name', '品牌')] += int(b if isinstance(b, bool) else contains_any(ans, brand_names))
        for comp in competitors:
            counts[comp['name']] += int(contains_any(ans, names_of(comp)))
    total_mentions = sum(counts.values())
    sov = ratio(counts[brand.get('name', '品牌')], total_mentions)
    comp_rates = {}
    for comp in competitors:
        comp_rates[comp['name']] = ratio(counts[comp['name']], len(bench))

    # AIVO
    dims = {}
    mr = overall['提及率']['rate']
    if mr is None:
        dims['AI搜索可见度'] = {'score': None, 'text': '未测'}
    else:
        s, band = score_band(mr, [(0.7, 80, 95), (0.5, 65, 79), (0.3, 45, 64), (0.0, 20, 44)])
        dims['AI搜索可见度'] = {'score': s, 'band': band, 'text': f"提及率 {overall['提及率']['text']}"}
    if not (isinstance(assets, dict) and isinstance(assets.get('officialSite'), bool)
            and all(type(assets.get(k)) is int and assets[k] >= 0
                    for k in ('selfMediaCount', 'thirdPartyCount'))):
        dims['数字资产完善度'] = {'score': None, 'text': '未测'}
    else:
        sm, tp = assets.get('selfMediaCount', 0), assets.get('thirdPartyCount', 0)
        if not assets.get('officialSite'):
            s, band = 27, '15～39'
        elif assets.get('officialSiteThin'):
            s, band = 50, '40～59'
        elif sm >= 10 and tp >= 10:
            s, band = 88, '80～95'
        elif sm >= 5 and tp >= 5:
            s, band = 70, '60～79'
        else:
            s, band = 50, '40～59'
        dims['数字资产完善度'] = {'score': s, 'band': band,
                            'text': f"官网{'有' if assets.get('officialSite') else '无'}，自媒体 {sm} 条，第三方 {tp} 条"}
    bench_brand_rate = (counts[brand.get('name', '品牌')] / len(bench)) if bench else None
    comp_avg = (sum(counts[c['name']] for c in competitors) / len(competitors) / len(bench)) if (bench and competitors) else None
    if bench_brand_rate is None or comp_avg is None:
        dims['竞争优势'] = {'score': None, 'text': '未测（缺竞品对照题或竞品集合）'}
    elif comp_avg == 0:
        if bench_brand_rate > 0:
            dims['竞争优势'] = {'score': 85, 'band': '75～95', 'text': '竞品对照题中竞品均未被提及，品牌被提及'}
        else:
            dims['竞争优势'] = {'score': None, 'text': '无法比较：品牌与竞品在对照题中都未被提及'}
    else:
        rel = bench_brand_rate / comp_avg
        s, band = score_band(rel, [(1.0000001, 75, 95), (0.7, 55, 74), (0.0, 25, 54)])
        dims['竞争优势'] = {'score': s, 'band': band, 'text': f'品牌提及率为竞品平均的 {rel:.2f} 倍'}
    nr = overall['负面率']['rate']
    if nr is None:
        dims['口碑健康度'] = {'score': None, 'text': '未测'}
    else:
        bands = [(0.35, 20, 49), (0.2, 50, 69), (0.1, 70, 84), (0.0, 85, 100)]
        for low, a, b in bands:
            if nr >= low:
                dims['口碑健康度'] = {'score': round((a + b) / 2), 'band': f'{a}～{b}', 'text': f"负面率 {overall['负面率']['text']}"}
                break
    scores = [d['score'] for d in dims.values()]
    total = round(sum(scores) * 0.25) if all(s is not None for s in scores) else None
    level = None
    if total is not None:
        level = '优秀' if total >= 90 else '良好' if total >= 75 else '一般' if total >= 60 else '较差'
    notes = []
    if any(not evidence.sources_known(c) for c in valid):
        notes.append('部分回答的来源信息缺失或不完整，仅计算可判定的信源与自有域名引用')
    if scope_groups['点名题'] or scope_groups['待分类']:
        notes.append('总体含点名或未分类问题，判断主动发现请单看自然题')
    if len(valid) < 10:
        notes.append('有效回答少于 10 条，分数仅供参考')
    if not valid:
        notes.append('没有有效回答：本轮记为“未测”，不能作为零基线')
    methods = sorted({c.get('method', 'browser') for c in valid})
    if len(methods) > 1:
        notes.append('含多种采集方式，分平台表已按方式分开，比较时不要混算')

    return {
        'round': data.get('round', {}),
        'counts': {'计划': len(caps), '有效': len(valid), '失败': len(failed), '未测': len(untested)},
        'overall': overall, 'shareOfVoice': {'品牌': sov, '竞品提及率': comp_rates, '竞品对照有效回答': len(bench)},
        'byPlatform': by_platform, 'byCategory': by_category,
        'byScope': by_scope, 'byCondition': conditions,
        'aivo': {'dimensions': dims, 'total': total, 'level': level,
                 'note': None if total is not None else '部分维度未测，暂不出总分'},
        'failed': failed, 'untested': untested, 'needsReview': review, 'notes': notes,
        'sources': source_profile(valid, questions, brand, competitors),
    }


def to_md(r):
    lines = [f"有效 {r['counts']['有效']} / 计划 {r['counts']['计划']}（失败 {r['counts']['失败']}，未测 {r['counts']['未测']}）", '',
             '| 指标 | 结果 |', '|---|---|']
    for k in ['提及率', '推荐率', '意图回答率', '被引用率', '负面率']:
        lines.append(f"| {k} | {r['overall'][k]['text']} |")
    lines.append(f"| 声量占比 | {r['shareOfVoice']['品牌']['text']} |")
    lines.append(f"| 描述错误数 | {r['overall']['描述错误数']} |")
    lines += ['', '| 题组 | 有效 | 提及率 | 推荐率 | 首位推荐率 | 前三推荐率 |', '|---|---|---|---|---|---|']
    for group, m in r['byScope'].items():
        lines.append(f"| {group} | {m['有效']} | {m['提及率']['text']} | {m['推荐率']['text']} | "
                     f"{m['首位推荐率']['text']} | {m['前三推荐率']['text']} |")
    lines += ['', '首位、前三只统计联网自然题中明确排序的回答。分条件明细见 JSON 的 byCondition。']
    lines += ['', '| 平台｜方式 | 提及率 | 推荐率 | 意图回答率 | 被引用率 |', '|---|---|---|---|---|']
    for p, m in r['byPlatform'].items():
        lines.append(f"| {p} | {m['提及率']['text']} | {m['推荐率']['text']} | {m['意图回答率']['text']} | {m['被引用率']['text']} |")
    lines += ['', '| AIVO 维度 | 分数 | 依据 |', '|---|---|---|']
    for k, d in r['aivo']['dimensions'].items():
        lines.append(f"| {k} | {d['score'] if d['score'] is not None else '未测'} | {d['text']} |")
    lines.append(f"| 总分 | {r['aivo']['total'] if r['aivo']['total'] is not None else '暂不出'} | {r['aivo']['level'] or r['aivo']['note']} |")
    src = r.get('sources') or {}
    if src:
        lines += ['', f"信源率 {src['信源率']['text']}；引用自有域名的回答 {src['引用自有域名的回答']} 条", '',
                  '| 平台｜方式 | 信源率 |', '|---|---|']
        for p, m in src['分平台信源率'].items():
            lines.append(f"| {p} | {m['text']} |")
        if src['信源排行']:
            lines += ['', '| 信源域名 | 被引用回答数 | 归属 |', '|---|---|---|']
            for row in src['信源排行']:
                tag = '自有' if row['自有'] else (row['竞品'] or '')
                lines.append(f"| {row['域名']} | {row['被引用回答数']} | {tag} |")
        if src['低信源问题']:
            lines += ['', '低信源问题（建议降级或改问法）：' + '；'.join(f"{x['questionId']} {x['信源率']}" for x in src['低信源问题'])]
    if r['failed']:
        lines += ['', '失败：' + '；'.join(f"{f['platform']} {f['questionId']}（{f['reason']}）" for f in r['failed'])]
    if r['needsReview']:
        lines += ['', f"自动判定待复核 {len(r['needsReview'])} 条"]
    for n in r['notes']:
        lines.append('注意：' + n)
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description='GEO 可见度指标计算')
    ap.add_argument('captures')
    ap.add_argument('--assets')
    ap.add_argument('--format', choices=['json', 'md'], default='json')
    a = ap.parse_args()
    with open(a.captures, encoding='utf-8-sig') as f:
        data = json.load(f)
    assets = None
    if a.assets:
        with open(a.assets, encoding='utf-8-sig') as f:
            assets = json.load(f)
    r = compute(data, assets)
    sys.stdout.reconfigure(encoding='utf-8')
    print(to_md(r) if a.format == 'md' else json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
