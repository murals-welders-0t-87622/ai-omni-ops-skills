#!/usr/bin/env python3
"""官网页面 GEO 体检（只读，标准库，不联网）。

读本地保存的 HTML 文件（或目录下全部 .html/.htm），逐页输出：
  标题与长度、描述与长度、H1 数量、H2/H3 数量、canonical、lang、Open Graph、
  结构化数据类型与解析错误、FAQPage 问答条数与答案长度、图片缺替代文字比例、
  站内／站外链接数、作者与日期迹象、可读性四项（营销词、平均句长、问句、数字）。

用法:
  python page_audit.py 页面.html [更多.html|目录 ...] [--site 官网域名] [--format json|md]

可读性四项参照 GEO AI 搜索优化全流程技能（geo-optimizer 1.0.0，MIT）的 readability_checker 改写；
结论是机器检查，速度、手机端体验和事实是否准确需人工另测。
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

BUZZWORDS = ['创新', '领先', '卓越', '全方位', '一站式', '极致', '颠覆', '最佳', '最优质', '革命性',
             '顶级', '独一无二', '首屈一指', '无与伦比', '领跑', '标杆', '龙头', '赋能', '最好', '第一']


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.meta, self.links, self.imgs = '', {}, [], []
        self.h = {'h1': 0, 'h2': 0, 'h3': 0}
        self.ld, self.canonical, self.lang = [], None, None
        self._in, self._buf, self._skip = None, [], 0
        self.text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.lang = a.get('lang')
        if tag in ('script', 'style', 'noscript'):
            if tag == 'script' and (a.get('type') or '').lower() == 'application/ld+json':
                self._in, self._buf = 'ld', []
            else:
                self._skip += 1
            return
        if tag == 'title':
            self._in, self._buf = 'title', []
        if tag in self.h:
            self.h[tag] += 1
        if tag == 'meta':
            key = (a.get('name') or a.get('property') or '').lower()
            if key:
                self.meta[key] = a.get('content') or ''
        if tag == 'link' and (a.get('rel') or '').lower() == 'canonical':
            self.canonical = a.get('href')
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if tag == 'img':
            self.imgs.append(a.get('alt'))

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript'):
            if self._in == 'ld' and tag == 'script':
                self.ld.append(''.join(self._buf))
                self._in = None
            elif self._skip:
                self._skip -= 1
            return
        if tag == 'title' and self._in == 'title':
            self.title = ''.join(self._buf).strip()
            self._in = None

    def handle_data(self, data):
        if self._in in ('ld', 'title'):
            self._buf.append(data)
        elif not self._skip:
            self.text.append(data)


def ld_types(obj, out):
    if isinstance(obj, list):
        for x in obj:
            ld_types(x, out)
    elif isinstance(obj, dict):
        t = obj.get('@type')
        if t:
            out.extend(t if isinstance(t, list) else [t])
        if '@graph' in obj:
            ld_types(obj['@graph'], out)
    return out


def faq_stats(objs):
    answers = []
    for o in objs:
        stack = [o]
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, dict):
                if x.get('@type') == 'FAQPage':
                    for q in x.get('mainEntity') or []:
                        ans = ((q or {}).get('acceptedAnswer') or {}).get('text', '')
                        answers.append(len(re.sub(r'<[^>]+>', '', ans)))
                stack.extend(v for v in x.values() if isinstance(v, (list, dict)))
    return answers


def readability(text):
    sents = [s.strip() for s in re.split(r'[。！？!?\n]', text) if len(s.strip()) > 5]
    avg = sum(len(s) for s in sents) / len(sents) if sents else 0
    buzz = [w for w in BUZZWORDS if w in text]
    q = bool(re.search(r'[？?]', text))
    nums = len(re.findall(r'\d+', text))
    score = (2 if 15 <= avg <= 25 else 1 if avg <= 35 else 0) + int(q) + (2 if nums >= 3 else 1 if nums else 0) \
        + (2 if not buzz else 1 if len(buzz) <= 2 else 0)
    return {'sentences': len(sents), 'avgLen': round(avg, 1), 'buzzwords': buzz, 'hasQuestion': q,
            'numbers': nums, 'score': score, 'rating': '高' if score >= 6 else '中' if score >= 4 else '低'}


def audit(path, site=None):
    raw = Path(path).read_text(encoding='utf-8', errors='replace')
    p = Page()
    p.feed(raw)
    text = re.sub(r'\s+', '\n', '\n'.join(p.text)).strip()
    objs, errors = [], []
    for block in p.ld:
        try:
            objs.append(json.loads(block))
        except json.JSONDecodeError as e:
            errors.append(f'JSON 解析失败：{e.msg}（第 {e.lineno} 行）')
    types = []
    for o in objs:
        ld_types(o, types)
    faq = faq_stats(objs)
    internal = [h for h in p.links if h.startswith('/') or (site and site in h)]
    external = [h for h in p.links if h.startswith('http') and not (site and site in h)]
    missing_alt = sum(1 for a in p.imgs if not (a or '').strip())
    desc = p.meta.get('description', '')
    issues = []
    if not p.title:
        issues.append('缺标题')
    elif not 10 <= len(p.title) <= 40:
        issues.append(f'标题长度 {len(p.title)}，建议 15～30 字')
    if not desc:
        issues.append('缺描述')
    elif not 40 <= len(desc) <= 160:
        issues.append(f'描述长度 {len(desc)}，建议 60～120 字')
    if p.h['h1'] != 1:
        issues.append(f"H1 有 {p.h['h1']} 个，应为 1 个")
    if not p.canonical:
        issues.append('缺 canonical')
    if not p.lang:
        issues.append('html 未写 lang')
    if not types:
        issues.append('无结构化数据')
    issues.extend(errors)
    if faq and len(faq) < 10 and 'FAQPage' in types:
        issues.append(f'FAQPage 只有 {len(faq)} 条，建议 10 条以上真实问题')
    short = [n for n in faq if n < 50]
    long_ = [n for n in faq if n > 160]
    if short or long_:
        issues.append(f'FAQ 答案长度不在 50～160 字：短 {len(short)} 条，长 {len(long_)} 条')
    if p.imgs and missing_alt:
        issues.append(f'{missing_alt}/{len(p.imgs)} 张图片缺替代文字')
    author = bool(re.search(r'作者|撰文|文\s*[|｜/]|author', raw, re.I))
    date = bool(re.search(r'20\d{2}[-/.年]\d{1,2}', text)) or 'datePublished' in raw
    if not author:
        issues.append('看不到作者')
    if not date:
        issues.append('看不到日期')
    if re.search(r'aggregateRating|"review"', raw):
        issues.append('含评分或评论标记：核对是否有真实来源')
    return {'file': str(path), 'title': p.title, 'titleLen': len(p.title), 'description': desc,
            'h': p.h, 'canonical': p.canonical, 'lang': p.lang,
            'og': {k: v for k, v in p.meta.items() if k.startswith('og:')},
            'schemaTypes': sorted(set(map(str, types))), 'schemaErrors': errors,
            'faqCount': len(faq), 'links': {'internal': len(internal), 'external': len(external)},
            'images': {'total': len(p.imgs), 'missingAlt': missing_alt},
            'authorSignal': author, 'dateSignal': date, 'textLen': len(text.replace('\n', '')),
            'readability': readability(text), 'issues': issues}


def main():
    ap = argparse.ArgumentParser(description='官网页面 GEO 体检（本地 HTML）')
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--site', help='官网域名，用于区分站内外链接')
    ap.add_argument('--format', choices=['json', 'md'], default='json')
    a = ap.parse_args()
    files = []
    for x in a.paths:
        pth = Path(x)
        files += sorted([*pth.glob('*.html'), *pth.glob('*.htm')]) if pth.is_dir() else [pth]
    rows = [audit(f, a.site) for f in files]
    sys.stdout.reconfigure(encoding='utf-8')
    if a.format == 'json':
        print(json.dumps({'pages': rows, 'note': '机器检查；速度、手机端与事实准确需人工另测'}, ensure_ascii=False, indent=2))
    else:
        print('| 页面 | 标题字数 | H1 | 结构化数据 | FAQ 条数 | 可读性 | 问题 |')
        print('|---|---|---|---|---|---|---|')
        for r in rows:
            print(f"| {Path(r['file']).name} | {r['titleLen']} | {r['h']['h1']} | {'、'.join(r['schemaTypes']) or '无'} | "
                  f"{r['faqCount']} | {r['readability']['rating']} | {'；'.join(r['issues']) or '无'} |")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
