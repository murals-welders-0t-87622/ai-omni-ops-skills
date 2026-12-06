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


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def norm(u):
    u = (u or '').lower().split('#')[0].split('?')[0].rstrip('/')
    for pre in ('https://', 'http://'):
        if u.startswith(pre):
            u = u[len(pre):]
    return u[4:] if u.startswith('www.') else u


def names(data):
    b = data.get('brand', {})
    return [n for n in [b.get('name')] + list(b.get('aliases', [])) if n], b.get('ownDomains', [])


def flags(cap, brand_names, domains):
    ans = cap.get('answer', '')
    mentioned = cap.get('mentioned')
    if mentioned is None:
        mentioned = any(n.lower() in ans.lower() for n in brand_names)
    cites = [norm(c.get('url') if isinstance(c, dict) else c) for c in cap.get('citations') or []]
    cited = any(d and norm(d) in c for c in cites for d in domains)
    return {'mentioned': bool(mentioned), 'recommended': cap.get('recommended'),
            'intent': cap.get('intentAnswered'), 'cited': cited, 'accuracy': cap.get('accuracy', '未知'), 'cites': cites}


def key(c):
    return (c.get('questionId'), c.get('platform'), c.get('method', 'browser'))


def valid(caps):
    return {key(c): c for c in caps if c.get('status', 'ok') == 'ok' and (c.get('answer') or '').strip()}


def rate(rows, field):
    vals = [r[field] for r in rows if r[field] is not None]
    if not vals:
        return 'N/A（有效样本 0）'
    n = sum(1 for v in vals if v)
    return f'{n}/{len(vals)}（{n / len(vals) * 100:.1f}%）'


def compare(base, re_, content=None):
    bn, bd = names(base)
    warnings = []
    if names(re_)[0] != bn:
        warnings.append('两次的品牌名称或别名不同，判定口径可能不一致')
    bq = {q['id']: q.get('text') for q in base.get('questions', [])}
    rq = {q['id']: q.get('text') for q in re_.get('questions', [])}
    changed_q = [i for i in bq if i in rq and bq[i] != rq[i]]
    if changed_q:
        warnings.append(f'问题原文被改动，已排除：{changed_q}')
    bv, rv = valid(base.get('captures', [])), valid(re_.get('captures', []))
    modes = {}
    for k, c in bv.items():
        modes[k] = c.get('mode')
    pairs = [k for k in bv if k in rv and k[0] not in changed_q]
    mode_diff = [k for k in pairs if (bv[k].get('mode') or '') != (rv[k].get('mode') or '')]
    if mode_diff:
        warnings.append(f'{len(mode_diff)} 对记录的模式或设置不同，已排除')
        pairs = [k for k in pairs if k not in mode_diff]
    if len(pairs) < 10:
        warnings.append(f'可比较的记录对只有 {len(pairs)} 对，只看逐题变化，不下趋势结论')
    B = [flags(bv[k], bn, bd) for k in pairs]
    R = [flags(rv[k], bn, bd) for k in pairs]
    metrics = {f: {'基线': rate(B, f2), '复测': rate(R, f2)}
               for f, f2 in (('提及率', 'mentioned'), ('推荐率', 'recommended'), ('意图回答率', 'intent'), ('被引用率', 'cited'))}
    changes = []
    for k, b, r in zip(pairs, B, R):
        ev = []
        if not b['mentioned'] and r['mentioned']:
            ev.append('新提及')
        if b['mentioned'] and not r['mentioned']:
            ev.append('丢失提及')
        if b['recommended'] is False and r['recommended'] is True:
            ev.append('新推荐')
        if b['recommended'] is True and r['recommended'] is False:
            ev.append('丢失推荐')
        if not b['cited'] and r['cited']:
            ev.append('新被引用')
        if b['accuracy'] != r['accuracy'] and '未知' not in (b['accuracy'], r['accuracy']):
            ev.append(f"描述 {b['accuracy']}→{r['accuracy']}")
        if ev:
            changes.append({'questionId': k[0], 'platform': k[1], 'method': k[2], 'changes': ev})
    unmatched_base = [list(k) for k in bv if k not in rv]
    result = {'pairs': len(pairs), 'metrics': metrics, 'changes': changes,
              'notRetested': unmatched_base, 'warnings': warnings,
              'note': '只比较同题同平台同方式都有效的记录；AI 回答有波动，单题单次变化不算结论'}
    if content is not None:
        per = []
        all_r = [flags(c, bn, bd) | {'platform': c.get('platform')} for c in rv.values()]
        for item in content:
            u = norm(item.get('url'))
            plats = sorted({x['platform'] for x in all_r if u and any(u in c or c in u for c in x['cites'] if c)})
            if len(plats) >= 3:
                s = 5
            elif len(plats) == 2:
                s = 4
            elif len(plats) == 1:
                s = 3
            elif item.get('indexed') is True:
                s = 2
            elif item.get('indexed') is False:
                s = 1
            else:
                s = '未被引用，待查收录（2 或 1）'
            per.append({'title': item.get('title'), 'url': item.get('url'), 'citedBy': plats, 'score': s})
        result['contentScores'] = per
    return result


def to_md(r):
    out = [f"可比较记录对：{r['pairs']}", '', '| 指标 | 基线 | 复测 |', '|---|---|---|']
    for k, v in r['metrics'].items():
        out.append(f"| {k} | {v['基线']} | {v['复测']} |")
    if r['changes']:
        out += ['', '| 题 | 平台｜方式 | 变化 |', '|---|---|---|']
        for c in r['changes']:
            out.append(f"| {c['questionId']} | {c['platform']}｜{c['method']} | {'、'.join(c['changes'])} |")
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
