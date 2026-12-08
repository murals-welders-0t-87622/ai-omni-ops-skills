#!/usr/bin/env python3
"""GEO 七日营销日历检查（只读，标准库）。

读一份 GEO 日历 JSON，检查：
  周期是否正好 7 天、条目日期是否在周期内；
  自媒体条目必填：发布渠道、目标问题、标题、要点、知识库条目、标准答案片段（40～160 字）、发布时段；
  第三方条目必填：媒体（名称或媒大大编号）、栏目或形式、报价（元）、对应问题、预计收录或引用目标；
  同一媒体间隔不少于 3 天；攻坚问题不超过 3 个；
  第三方报价合计对照每周 GEO 投放预算：未设置（有第三方条目即阻断：先请用户设定）／未超出／超出（写超出多少）。
输出阻断项（errors）、提醒（warnings）和预算汇总。不下单、不发布、不改任何数据。

用法:
  python calendar_check.py calendar.json [--format json|md]

calendar.json 用系统 1.0.94 `save_geo_marketing_calendar` 的 items 形状，外加三项检查用字段：
  {"period": {"startDate": "2026-12-14", "endDate": "2026-12-20"},
   "weeklyBudget": 3000,                      # get_geo_weekly_budget 读到的元；未设置写 null
   "focusQuestions": ["I03", "L02"],           # 本期攻坚问题
   "items": [
     {"date": "2026-12-14", "contents": [
       {"platform": "geo", "title": "…", "publishSlot": "20:00",
        "geoPlan": {"kind": "self_media", "channel": "公众号", "targetQuestions": ["I03"],
                    "keyPoints": ["…"], "knowledgeRefs": [{"fileId": "…"}], "answerSnippet": "…"}}]},
     {"date": "2026-12-15", "contents": [
       {"platform": "geo", "title": "…",
        "geoPlan": {"kind": "third_party", "mediaResourceId": "…", "mediaName": "某行业网",
                    "mediaColumn": "行业稿", "price": 800, "targetQuestions": ["I03"],
                    "indexTarget": "两周内被收录，四周内出现在豆包 I03 回答引用里",
                    "quotedAt": "2026-12-12"}}]}
   ]}
也接受扁平写法（每条直接写 date、kind、channel、questionIds、points、slot、column、expectedTarget 等）。
"""
import argparse
import json
import sys
from datetime import date, timedelta

SELF_REQUIRED = ['channel', 'questionIds', 'title', 'points', 'knowledgeRefs', 'answerSnippet', 'slot']
THIRD_REQUIRED = ['media', 'column', 'price', 'questionIds', 'expectedTarget']
LABELS = {'channel': '发布渠道', 'questionIds': '目标问题', 'title': '标题', 'points': '要点',
          'knowledgeRefs': '知识库条目', 'answerSnippet': '标准答案片段', 'slot': '发布时段',
          'media': '媒体名称或媒大大编号', 'column': '栏目或形式', 'price': '报价',
          'expectedTarget': '预计收录或引用目标'}
CHANNELS = {'公众号', '知乎', '头条号', '小红书', '百家号', '官网/博客', '其他'}
CONTACT_HINTS = ['http://', 'https://', 'www.', '微信', '加v', '手机号', '电话', '二维码']


def parse_day(text):
    try:
        return date.fromisoformat(str(text)[:10])
    except (TypeError, ValueError):
        return None


def empty(v):
    return v is None or v == '' or v == [] or v == {}


def normalize(cal):
    """把 save_geo_marketing_calendar 的 items 形状或扁平写法统一成内部条目。"""
    out = []
    for i, it in enumerate(cal.get('items') or []):
        if 'contents' in it:
            for j, c in enumerate(it.get('contents') or []):
                g = c.get('geoPlan') or {}
                out.append({
                    'id': c.get('id') or f"{it.get('date')}#{j + 1}", 'date': it.get('date'),
                    'platform': c.get('platform', 'geo'), 'kind': g.get('kind'),
                    'channel': g.get('channel'), 'questionIds': g.get('targetQuestions'),
                    'title': c.get('title'), 'points': g.get('keyPoints'),
                    'knowledgeRefs': g.get('knowledgeRefs'), 'answerSnippet': g.get('answerSnippet'),
                    'slot': c.get('publishSlot'),
                    'media': g.get('mediaResourceId') or g.get('mediaName'),
                    'mediaName': g.get('mediaName') or g.get('mediaResourceId'),
                    'column': g.get('mediaColumn'), 'price': g.get('price'),
                    'expectedTarget': g.get('indexTarget'), 'quotedAt': g.get('quotedAt'),
                    'status': c.get('status') or g.get('status'), 'serverShape': True,
                })
        else:
            row = dict(it)
            row.setdefault('id', f'item{i + 1}')
            row.setdefault('platform', 'geo')
            row['media'] = it.get('mediaResourceId') or it.get('mediaName')
            out.append(row)
    return out


def check(cal):
    errors, warnings = [], []
    period = cal.get('period') or {}
    start, end = parse_day(period.get('startDate')), parse_day(period.get('endDate'))
    if not start or not end:
        errors.append('周期缺开始日或结束日')
    elif end - start != timedelta(days=6):
        errors.append(f'周期应为 7 天（结束日 = 开始日 + 6），现为 {(end - start).days + 1} 天')

    focus = cal.get('focusQuestions') or []
    if len(focus) > 3:
        warnings.append(f'本期攻坚问题 {len(focus)} 个，超过 3 个，精力会被摊薄')
    if not focus:
        warnings.append('没有写本期攻坚问题')

    items = normalize(cal)
    counts = {'self_media': 0, 'third_party': 0}
    total, priced = 0.0, 0
    media_days, ids = {}, set()
    for it in items:
        iid = it.get('id') or '（无编号）'
        if iid in ids:
            errors.append(f'{iid}：条目编号重复')
        ids.add(iid)
        if it.get('platform') not in (None, 'geo'):
            errors.append(f'{iid}：GEO 日历条目的 platform 应为 geo')
        day = parse_day(it.get('date'))
        if not day:
            errors.append(f'{iid}：缺日期或日期格式不对')
        elif start and end and not (start <= day <= end):
            errors.append(f'{iid}：日期 {day} 不在本期 {start}～{end} 内')
        kind = it.get('kind')
        if kind == 'self_media':
            counts['self_media'] += 1
            for f in SELF_REQUIRED:
                if empty(it.get(f)):
                    errors.append(f'{iid}：自媒体条目缺{LABELS[f]}')
            if it.get('serverShape') and it.get('channel') and it['channel'] not in CHANNELS:
                warnings.append(f"{iid}：发布渠道“{it['channel']}”不在系统可选项里（公众号、知乎、头条号、小红书、百家号、官网/博客、其他）")
            snip = it.get('answerSnippet') or ''
            if snip and not (40 <= len(snip) <= 160):
                warnings.append(f'{iid}：标准答案片段 {len(snip)} 字，建议 40～160 字')
            text = ' '.join([str(it.get('title') or ''), snip] + [str(p) for p in it.get('points') or []])
            if any(h in text.lower() for h in CONTACT_HINTS):
                warnings.append(f'{iid}：标题、要点或答案片段里疑似有联系方式或网址，对外稿件不放（官网例外按规则）')
        elif kind == 'third_party':
            counts['third_party'] += 1
            for f in THIRD_REQUIRED:
                if empty(it.get(f)):
                    errors.append(f'{iid}：第三方条目缺{LABELS[f]}')
            price = it.get('price')
            if isinstance(price, (int, float)) and not isinstance(price, bool) and price >= 0:
                total += float(price)
                priced += 1
            elif not empty(price):
                errors.append(f'{iid}：报价应为数字（元）')
            q = parse_day(it.get('quotedAt'))
            if not q:
                warnings.append(f'{iid}：没写报价日期；请在回复或方案里写明，价格以下单页面为准')
            elif day and (day - q).days > 14:
                warnings.append(f'{iid}：报价日期早于发布日两周以上，先同步媒体库核对价格')
            name = str(it.get('mediaName') or '').strip()
            if name and day:
                media_days.setdefault(name, []).append((day, iid))
        else:
            errors.append(f'{iid}：geoPlan.kind 应为 self_media（自媒体）或 third_party（第三方媒体）')

    for name, rows in media_days.items():
        rows.sort()
        for (d1, a), (d2, b) in zip(rows, rows[1:]):
            if (d2 - d1).days < 3:
                errors.append(f'同一媒体“{name}”的 {a}、{b} 间隔不足 3 天')

    covered = {q for it in items for q in (it.get('questionIds') or [])}
    for q in focus:
        if q not in covered:
            warnings.append(f'攻坚问题 {q} 本期没有任何条目')

    budget = cal.get('weeklyBudget')
    over = None
    if budget is None:
        status = '未设置'
        if counts['third_party']:
            errors.append('每周 GEO 投放预算未设置：先请用户在网页设定，再把第三方媒体条目写进日历（候选只在回复里列）')
        else:
            warnings.append('每周 GEO 投放预算未设置：规划第三方媒体前先请用户设定')
    else:
        try:
            budget = float(budget)
        except (TypeError, ValueError):
            budget = None
        if budget is None or budget < 0:
            errors.append('每周预算应为非负数字（元）或 null')
            status = '无效'
        elif total > budget:
            status, over = '超出', round(total - budget, 2)
            errors.append(f'第三方报价合计 {total:.0f} 元，超出每周预算 {budget:.0f} 元 {over:.0f} 元：先问用户，给删减方案')
        else:
            status, over = '未超出', 0
    summary = {
        '自媒体条目': counts['self_media'], '第三方条目': counts['third_party'],
        '第三方报价合计（元）': round(total, 2), '已报价条目': priced,
        '每周预算（元）': budget, '预算状态': status, '超出（元）': over,
        '说明': '日历只排计划，不下单、不发布；第三方下单由用户在 GEO 第三方媒体页面逐单确认',
    }
    return {'ok': not errors, 'errors': errors, 'warnings': warnings, 'summary': summary}


def to_md(r):
    s = r['summary']
    head = (f"自媒体 {s['自媒体条目']} 条，第三方 {s['第三方条目']} 条；第三方报价合计 {s['第三方报价合计（元）']} 元，"
            f"每周预算 {s['每周预算（元）'] if s['每周预算（元）'] is not None else '未设置'}，预算状态：{s['预算状态']}")
    if s['预算状态'] == '超出':
        head += f"（超出 {s['超出（元）']} 元）"
    lines = [head, s['说明']]
    if r['errors']:
        lines += ['', '必须改：'] + [f'- {e}' for e in r['errors']]
    if r['warnings']:
        lines += ['', '提醒：'] + [f'- {w}' for w in r['warnings']]
    if r['ok'] and not r['warnings']:
        lines.append('检查通过')
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description='GEO 七日营销日历检查')
    ap.add_argument('calendar')
    ap.add_argument('--format', choices=['json', 'md'], default='md')
    a = ap.parse_args()
    with open(a.calendar, encoding='utf-8') as f:
        cal = json.load(f)
    r = check(cal)
    sys.stdout.reconfigure(encoding='utf-8')
    print(to_md(r) if a.format == 'md' else json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
