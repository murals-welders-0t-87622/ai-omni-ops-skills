#!/usr/bin/env python3
"""官网结构化数据生成（标准库，不联网）。

按 JSON 输入生成 JSON-LD：organization（可设 localBusiness）、faq、article、howto、product、person、breadcrumb。
只描述页面上看得到的事实：缺必填字段、含占位符或“示例”字样、出现评分评论字段而没有写明真实来源时，拒绝生成。

用法:
  python schema_builder.py input.json [--no-wrap]

输入示例:
  {"type": "faq", "items": [{"question": "…", "answer": "…"}]}
  {"type": "organization", "localBusiness": true, "name": "…", "url": "https://…", "description": "…",
   "logo": "https://…", "address": {"region": "…", "locality": "…", "street": "…"},
   "telephone": "…", "openingHours": "Mo-Su 09:00-21:00", "areaServed": "…", "knowsAbout": ["…"], "sameAs": ["…"]}
  {"type": "article", "headline": "…", "description": "…", "author": "…", "authorUrl": "…",
   "datePublished": "2026-12-08", "dateModified": "2026-12-08", "publisher": "…", "publisherLogo": "…", "url": "…",
   "keywords": ["…"], "citations": [{"name": "…", "url": "…", "publisher": "…"}]}
  {"type": "howto", "name": "…", "description": "…", "steps": [{"name": "…", "text": "…"}]}
  {"type": "product", "name": "…", "description": "…", "brand": "…", "price": "可选，页面有公开价格才填", "currency": "CNY"}
  {"type": "person", "name": "…", "jobTitle": "…", "knowsAbout": ["…"], "url": "…", "sameAs": ["…"]}
  {"type": "breadcrumb", "items": [{"name": "首页", "url": "https://…"}, {"name": "…"}]}

参照 GEO AI 搜索优化全流程技能（geo-optimizer 1.0.0，MIT）的 schema_generator 与模板改写，
FAQ 答案长度规则参照 GEO 内容引擎（geo-content-engine，MIT）。
"""
import argparse
import json
import re
import sys

PLACEHOLDER = re.compile(r'\{[^}]*\}|示例|待填|XXX|xxx|TODO')


class InputError(ValueError):
    pass


def need(d, *keys):
    miss = [k for k in keys if not d.get(k)]
    if miss:
        raise InputError('缺必填字段：' + '、'.join(miss))


def scan(obj, path='输入'):
    if isinstance(obj, dict):
        for k, v in obj.items():
            scan(v, f'{path}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            scan(v, f'{path}[{i}]')
    elif isinstance(obj, str) and PLACEHOLDER.search(obj):
        raise InputError(f'{path} 含占位符或示例字样：“{obj[:40]}”，填真实值或删掉该字段')


def organization(d):
    need(d, 'name', 'url', 'description')
    s = {'@context': 'https://schema.org', '@type': 'LocalBusiness' if d.get('localBusiness') else 'Organization',
         'name': d['name'], 'url': d['url'], 'description': d['description']}
    for k in ('logo', 'foundingDate', 'telephone', 'openingHours', 'areaServed', 'knowsAbout', 'sameAs'):
        if d.get(k):
            s[k] = d[k]
    a = d.get('address')
    if a:
        s['address'] = {'@type': 'PostalAddress', 'addressRegion': a.get('region', ''),
                        'addressLocality': a.get('locality', ''), 'streetAddress': a.get('street', '')}
    if d.get('localBusiness'):
        need(d, 'address', 'telephone')
    return s, []


def faq(d):
    items = d.get('items') or []
    if not items:
        raise InputError('FAQ 没有问答')
    warns = []
    ents = []
    for i, q in enumerate(items, 1):
        need(q, 'question', 'answer')
        n = len(re.sub(r'\s', '', q['answer']))
        if not 50 <= n <= 160:
            warns.append(f'第 {i} 条答案 {n} 字，建议 50～160 字')
        ents.append({'@type': 'Question', 'name': q['question'],
                     'acceptedAnswer': {'@type': 'Answer', 'text': q['answer']}})
    if len(items) < 10:
        warns.append(f'只有 {len(items)} 条，常见问题页建议 10 条以上')
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': ents}, warns


def article(d):
    need(d, 'headline', 'author', 'datePublished', 'publisher')
    s = {'@context': 'https://schema.org', '@type': d.get('articleType', 'Article'), 'headline': d['headline'],
         'author': {'@type': 'Person', 'name': d['author']}, 'datePublished': d['datePublished'],
         'dateModified': d.get('dateModified', d['datePublished']),
         'publisher': {'@type': 'Organization', 'name': d['publisher']}}
    warns = []
    if d.get('authorUrl'):
        s['author']['url'] = d['authorUrl']
    if d.get('publisherLogo'):
        s['publisher']['logo'] = {'@type': 'ImageObject', 'url': d['publisherLogo']}
    if d.get('description'):
        s['description'] = d['description'][:160]
    if d.get('url'):
        s['mainEntityOfPage'] = d['url']
    if d.get('image'):
        s['image'] = d['image']
    if d.get('keywords'):
        s['keywords'] = ', '.join(d['keywords'][:7])
    if d.get('citations'):
        s['citation'] = [{'@type': 'CreativeWork', 'name': c['name'], 'url': c['url'],
                          **({'publisher': {'@type': 'Organization', 'name': c['publisher']}} if c.get('publisher') else {})}
                         for c in d['citations'] if c.get('name') and c.get('url')]
    if d['author'] in ('佚名', '本站编辑', '小编', 'admin'):
        warns.append('作者不要写佚名或本站编辑，用真实作者或“××编辑部”加负责人')
    return s, warns


def howto(d):
    need(d, 'name', 'steps')
    if len(d['steps']) < 3:
        raise InputError('操作指南至少 3 步')
    for st in d['steps']:
        need(st, 'name', 'text')
    s = {'@context': 'https://schema.org', '@type': 'HowTo', 'name': d['name'],
         'step': [{'@type': 'HowToStep', 'position': i, 'name': st['name'], 'text': st['text']}
                  for i, st in enumerate(d['steps'], 1)]}
    if d.get('description'):
        s['description'] = d['description']
    return s, []


def product(d):
    need(d, 'name', 'description')
    s = {'@context': 'https://schema.org', '@type': d.get('productType', 'Product'), 'name': d['name'],
         'description': d['description']}
    if d.get('brand'):
        s['brand'] = {'@type': 'Brand', 'name': d['brand']}
    if d.get('price'):
        s['offers'] = {'@type': 'Offer', 'price': str(d['price']), 'priceCurrency': d.get('currency', 'CNY')}
    return s, ([] if d.get('price') else ['没有填价格：页面无公开价格时保持不填'])


def person(d):
    need(d, 'name')
    s = {'@context': 'https://schema.org', '@type': 'Person', 'name': d['name']}
    for k in ('jobTitle', 'knowsAbout', 'url', 'sameAs', 'hasCredential'):
        if d.get(k):
            s[k] = d[k]
    return s, []


def breadcrumb(d):
    items = d.get('items') or []
    if len(items) < 2:
        raise InputError('面包屑至少 2 级')
    els = []
    for i, it in enumerate(items, 1):
        need(it, 'name')
        e = {'@type': 'ListItem', 'position': i, 'name': it['name']}
        if it.get('url'):
            e['item'] = it['url']
        els.append(e)
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': els}, []


BUILDERS = {'organization': organization, 'faq': faq, 'article': article, 'howto': howto,
            'product': product, 'person': person, 'breadcrumb': breadcrumb}


def build(d):
    scan(d)
    raw = json.dumps(d, ensure_ascii=False)
    if re.search(r'aggregateRating|"rating"|"review"', raw) and not d.get('ratingSource'):
        raise InputError('输入含评分或评论：没有写明真实来源（ratingSource）不能加')
    t = d.get('type')
    if t not in BUILDERS:
        raise InputError('type 只能是：' + '、'.join(BUILDERS))
    return BUILDERS[t](d)


def main():
    ap = argparse.ArgumentParser(description='官网结构化数据生成')
    ap.add_argument('input')
    ap.add_argument('--no-wrap', action='store_true', help='只输出 JSON，不包 script 标签')
    a = ap.parse_args()
    with open(a.input, encoding='utf-8') as f:
        d = json.load(f)
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        schema, warns = build(d)
    except InputError as e:
        print(json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False))
        return 2
    js = json.dumps(schema, ensure_ascii=False, indent=2)
    out = js if a.no_wrap else ('<!-- SCHEMA_START -->\n<script type="application/ld+json">\n' + js + '\n</script>\n<!-- SCHEMA_END -->')
    print(out)
    for w in warns:
        print('提醒：' + w, file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
