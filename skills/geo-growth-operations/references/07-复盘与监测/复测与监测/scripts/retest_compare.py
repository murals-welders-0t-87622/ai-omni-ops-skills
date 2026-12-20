#!/usr/bin/env python3
"""GEO 复测对比（只读，标准库）。

读基线与复测两份采集 JSON（格式见 AI回答采集规程.md），只比较“同题、同平台、同采集方式、两边都有效”的记录对，输出：
  四项指标（提及、推荐、意图回答、被引用）在记录对上的基线与复测值、逐题变化、描述准确度变化、
  口径不一致与样本不足警告；给了已发布内容清单时，按复测回答的引用来源给每篇内容打 1～5 分引用评分。

用法:
  python retest_compare.py 基线.json 复测.json [--content 已发布内容.json] [--format json|md]

已发布内容.json:
  [{"title": "…", "url": "https://…", "publishedAt": "2026-12-09", "questions": ["Q03"], "indexed": true}]
  indexed 可省略：未被 AI 引用时，indexed=true 记 2 分，false 记 1 分，省略则写“未被引用，待查收录（2 或 1）”。

评分标准与月度检测流程参照 GEO 内容引擎（geo-content-engine，MIT）的 geo-monitor，
前后对比思路参照 GEO AI 搜索优化全流程技能（geo-optimizer，MIT）的 geo_report_generator 改写。
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

evidence = SimpleNamespace(**run_path(str(
    Path(__file__).resolve().parents[3] / '00-统筹/scripts/geo_evidence.py'
)))


def load(p):
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


def names(data):
    b = data.get('brand', {})
    return [n for n in [b.get('name')] + list(b.get('aliases', [])) if n], b.get('ownDomains', [])


def flags(c, q, brand_names, domains):
    mention = c.get('mentioned')
    if not isinstance(mention, bool):
        mention = any(n.casefold() in c['answer'].casefold() for n in brand_names)
    rec, intent = c.get('recommended'), c.get('intentAnswered')
    group = evidence.scope(q, brand_names)
    eligible = group == '自然题' and q.get('category') in evidence.RECOMMEND_CATEGORIES
    return {'mentioned': mention, 'recommended': rec if eligible and isinstance(rec, bool) else None,
            'intent': intent if q.get('intentPoints') and isinstance(intent, bool) else None,
            'cited': evidence.cited(c, domains), 'accuracy': c.get('accuracy') or '未知', 'scope': group}


def valid(data, warnings, label):
    rows = defaultdict(list)
    for c in data.get('captures', []):
        if evidence.status(c) == 'ok':
            rows[evidence.capture_key(c)].append(c)
    duplicates = sum(len(group) > 1 for group in rows.values())
    if duplicates:
        warnings.append(f'{label}有 {duplicates} 组重复记录，已排除。不同轮次请标明对应的 sampleId')
    return {k: group[0] for k, group in rows.items() if len(group) == 1}


def same_question(left, right):
    return left and right and all(left.get(k) == right.get(k)
                                  for k in ('text', 'category', 'withBrand', 'intentPoints'))


def rate(values):
    if not values:
        return 'N/A（有效样本 0）'
    n = sum(values)
    return f'{n}/{len(values)}（{n / len(values) * 100:.1f}%）'


def paired_metrics(rows):
    out = {}
    for label, field in (('提及率', 'mentioned'), ('推荐率', 'recommended'),
                         ('意图回答率', 'intent'), ('被引用率', 'cited')):
        joint = [(b[field], r[field]) for b, r in rows if b[field] is not None and r[field] is not None]
        out[label] = {'基线': rate([b for b, _ in joint]), '复测': rate([r for _, r in joint]),
                      '可比较对数': len(joint)}
    return out


def score_content(item, records):
    page = evidence.page(item.get('url'))
    wanted = set(item.get('questions') or [])
    rows = [r for r in records if not wanted or r['questionId'] in wanted]
    hits = sorted({r['platform'] for r in rows if page and
                   any(page == evidence.page(u) for u in evidence.urls(r))})
    if hits:
        score = min(len(hits) + 2, 5)
    elif not page or not rows or not all(evidence.sources_known(r) for r in rows):
        score = '待查（缺可核对的链接或引用记录）'
    elif item.get('indexed') is True:
        score = 2
    elif item.get('indexed') is False:
        score = 1
    else:
        score = '未被引用，待查收录（2 或 1）'
    return {'title': item.get('title'), 'url': item.get('url'), 'citedBy': hits, 'score': score}


def compare(base, re_, content=None):
    bn, bd = names(base)
    rn, rd = names(re_)
    warnings = []
    bq, rq = evidence.question_map(base), evidence.question_map(re_)
    bv, rv = valid(base, warnings, '基线'), valid(re_, warnings, '复测')
    same_brand = (base.get('brand', {}).get('name') and re_.get('brand', {}).get('name')
                  and bn[0] == rn[0] and set(bn) == set(rn)
                  and {evidence.host(d) for d in bd} == {evidence.host(d) for d in rd})
    if not same_brand:
        warnings.append('缺品牌或两次品牌、别名、域名口径不同，请核对后重算')
    common = [k for k in bv if k in rv]
    mismatched = [k for k in common if not same_question(bq.get(k[0]), rq.get(k[0]))]
    if mismatched:
        warnings.append(f'{len(mismatched)} 对问题缺失、重复、原文或分类有变，已排除')
    unmatched = [list(k) for k in bv if k not in rv]
    added = [list(k) for k in rv if k not in bv]
    if unmatched or added:
        warnings.append(f'基线未配对 {len(unmatched)}，复测未配对 {len(added)}。核对平台、模式、地区、采集方式和样本号')
    pairs = [k for k in common if k not in mismatched] if same_brand else []
    topics = len({k[0] for k in pairs})
    if pairs and topics < len(pairs):
        warnings.append(f'{len(pairs)} 对来自 {topics} 道不同问题，重复采样不增加问题覆盖')
    if len(pairs) < 10:
        warnings.append(f'可比较的记录对只有 {len(pairs)} 对，只看逐题变化，不下趋势结论')
    rows = [(flags(bv[k], bq[k[0]], bn, bd), flags(rv[k], rq[k[0]], bn, bd)) for k in pairs]
    metrics = paired_metrics(rows)
    strata = defaultdict(list)
    for k, row in zip(pairs, rows):
        strata[k[1:-1] + (row[0]['scope'],)].append(row)
    groups = {name: paired_metrics([(b, r) for b, r in rows if b['scope'] == name])
              for name in ('自然题', '点名题', '待分类')}
    changes = []
    for k, (b, r) in zip(pairs, rows):
        events = []
        for field, gain, loss in (('mentioned', '新提及', '丢失提及'),
                                  ('recommended', '新推荐', '丢失推荐'),
                                  ('cited', '新被引用', '丢失引用')):
            if b[field] is False and r[field] is True:
                events.append(gain)
            if b[field] is True and r[field] is False:
                events.append(loss)
        if b['accuracy'] != r['accuracy'] and '未知' not in (b['accuracy'], r['accuracy']):
            events.append(f"描述 {b['accuracy']}→{r['accuracy']}")
        if events:
            changes.append({'questionId': k[0], 'platform': k[1], 'method': k[2], 'mode': k[3],
                            'region': k[4], 'sampleId': k[-1], 'scope': b['scope'], 'changes': events})
    conditions = [dict(zip(evidence.CONDITIONS + ('scope',), k), pairs=len(group), metrics=paired_metrics(group))
                  for k, group in strata.items()]
    result = {'pairs': len(pairs), 'metrics': metrics, 'byScope': groups, 'changes': changes,
              'byCondition': conditions,
              'notRetested': unmatched, 'newSamples': added, 'warnings': warnings,
              'note': '每项指标只比双方可判定的同口径记录。AI 回答有波动，单题单次变化不算结论'}
    if content is not None:
        current = [r for k, r in rv.items() if k[0] in rq] if same_brand else []
        result['contentScores'] = [score_content(item, current) for item in content]
    return result


def to_md(r):
    out = [f"可比较记录对：{r['pairs']}", '', '| 指标 | 基线 | 复测 |', '|---|---|---|']
    for k, v in r['metrics'].items():
        out.append(f"| {k} | {v['基线']} | {v['复测']} |")
    for group, items in r['byScope'].items():
        for label, values in items.items():
            if values['可比较对数']:
                out.append(f"| {group} · {label} | {values['基线']} | {values['复测']} |")
    if r['changes']:
        out += ['', '| 题 | 平台｜方式 | 变化 |', '|---|---|---|']
        for c in r['changes']:
            out.append(f"| {c['questionId']} | {c['platform']}｜{c['method']} {c['mode']} {c['region']} {c['sampleId'] or ''} | {'、'.join(c['changes'])} |")
    if r.get('contentScores'):
        out += ['', '| 内容 | 引用平台 | 评分 |', '|---|---|---|']
        for c in r['contentScores']:
            out.append(f"| {c['title']} | {'、'.join(c['citedBy']) or '无'} | {c['score']} |")
    for w in r['warnings']:
        out.append('注意：' + w)
    out.append(r['note'])
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(description='GEO 复测对比')
    ap.add_argument('baseline')
    ap.add_argument('retest')
    ap.add_argument('--content')
    ap.add_argument('--format', choices=['json', 'md'], default='json')
    a = ap.parse_args()
    r = compare(load(a.baseline), load(a.retest), load(a.content) if a.content else None)
    sys.stdout.reconfigure(encoding='utf-8')
    print(to_md(r) if a.format == 'md' else json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
