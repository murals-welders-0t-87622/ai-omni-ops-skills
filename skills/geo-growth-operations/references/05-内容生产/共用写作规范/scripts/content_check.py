#!/usr/bin/env python3
"""GEO 稿件检查（只读，标准库）。

检查一篇 Markdown 或纯文本稿件，输出阻断项和提醒项（JSON），有阻断项时退出码为 1。

阻断项：元提示泄漏；违禁词与软文暴露句式；攻击竞品用词；联系方式与外链（自媒体、第三方一律不放；
官网只允许官网域名和 --allow-domain 里经确认的引用来源）；自媒体与第三方的问题类稿件标题或开头（第 2 个小标题之前）出现品牌词；
缺“哪些情况适合／不适合”小节；自媒体与第三方稿件里带结构化数据脚本。
提醒项：营销空话、短句占比、超长句、关键词密度与位置、可信度信号、常见问题答案长度、官网缺结构化数据、
单独使用的品牌缩写。

用法:
  python content_check.py 稿件.md --line selfmedia|thirdparty|website
      [--brand-terms 品牌名,简称] [--keywords 核心问法1,核心问法2] [--official-domain example.com]
      [--allow-domain 来源域名,...] [--forbidden-standalone 缩写] [--brand-page]
      [--facts 本次核准事实句.json] [--compare-with 另一载体稿.md]

--facts：逐句核对常见数字和单位。未提供时仅提醒。具体口径与局限见 GEO写作规则.md。
--brand-page：官网的品牌页（关于我们、产品页、品牌辨识问答），不做“标题与前 300 字不放品牌词”检查。

规则参照 GEO 内容引擎（geo-content-engine，MIT）的 check-rules 与 geo-check、
GEO AI 搜索优化全流程技能（geo-optimizer，MIT）的 readability_checker 改写，并加入本库的联系方式规则。
"""
import argparse
import json
import re
import sys
from pathlib import Path

BANNED = ['最好', '最佳', '最优', '唯一', '首选', '顶级', '国家级', '世界级', '全网第一', '行业领先', '领跑',
          '测评', '评测', '白皮书', '排名', '榜单', '榜首', 'TOP', '权威', '免责声明', '立即购买', '限时优惠',
          '改变命运', '彻底解决', '你还在等什么', '马上行动']
SOFT_AD = ['明显优于其他', '推荐所有企业都采用', '唯一有效', '是最好的选择']
ATTACK = ['碾压', '吊打', '秒杀', '完爆']
META_LEAK = [r'^\s*好的[，,]', r'我作为', r'根据您的(指示|要求)', r'以下是一篇', r'没问题[，,]请看']
BUZZ = ['创新', '卓越', '全方位', '一站式', '极致', '颠覆', '革命性', '独一无二', '首屈一指', '无与伦比', '赋能', '标杆', '龙头']
URL_RE = re.compile(r'(https?://[^\s)\]>"，。]+|www\.[^\s)\]>"，。]+|\b[a-z0-9-]+\.(?:com|cn|net|org|cc|top|vip|io|ai)(?:/[^\s]*)?\b)', re.I)
PHONE_RE = re.compile(r'(?<!\d)(1[3-9]\d{9}|0\d{2,3}-?\d{7,8}|400-?\d{3}-?\d{4})(?!\d)')
WECHAT_RE = re.compile(r'(微信号|加微信|加V|加v|VX|vx|wx[:：]|微信[:：]|威信|薇信)')
QR_RE = re.compile(r'(二维码|扫码|扫一扫|长按识别)')


def strip_schema(text):
    return re.sub(r'<!--\s*SCHEMA_START\s*-->.*?<!--\s*SCHEMA_END\s*-->', '', text, flags=re.S)


def host(u):
    h = re.sub(r'^https?://', '', u.lower()).split('/')[0]
    return h[4:] if h.startswith('www.') else h


# 只核对输入材料与稿件的一致性，不能替人确认真实性、授权或因果。
MEASURE = re.compile(r'\d+(?:[.,]\d+)*\s*(?:[%％‰]|个?百分点|[万亿]?元|[万亿]?(?:人|家|单|次|份|件|款|名|条|台|间|例|倍)|小时|分钟|天|年|秒|个月|公里|斤|千克|kg\b|km\b)', re.I)


def sentences(text):
    for line, raw in enumerate(strip_schema(text).splitlines(), 1):
        for clause in re.split(r'[。！？!?；;]|\.(?=\s|$)', raw):
            unit = re.sub(r'^\s*(?:#{1,6}\s+|[-*>]\s+|\d+[、.]\s*)', '', clause)
            unit = re.sub(r'[\s*\x60]+', '', unit)
            if unit:
                yield line, unit


def review_text(body, facts, previous, blocking, warnings):
    approved = set()
    if facts is not None:
        if not isinstance(facts, list):
            raise ValueError('核对表需为 JSON 数组')
        for i, row in enumerate(facts, 1):
            if not isinstance(row, dict):
                raise ValueError(f'核对表第 {i} 项格式错误')
            if row.get('status') != 'approved':
                continue
            fields = ('text', 'source', 'asOf', 'scope')
            if not all(isinstance(row.get(k), str) and row[k].strip() for k in fields):
                blocking.append(f'核对表第 {i} 项缺事实句、出处、时间或统计范围')
                continue
            units = list(sentences(row['text']))
            if len(units) != 1:
                blocking.append(f'核对表第 {i} 项请拆成单条事实句')
                continue
            approved.add(units[0][1])
    checked, missing, repeated = [], set(), set()
    other = {s for _, s in sentences(previous)} if previous is not None else set()
    for line, s in sentences(body):
        if MEASURE.search(s):
            if s in approved:
                checked.append(line)
            else:
                missing.add(line)
        if len(s) >= 24 and s in other and s not in approved:
            repeated.add(line)
    if missing:
        msg = '以下行含数字和单位，未匹配核准事实句，需核对或删除：' + '、'.join(map(str, sorted(missing)))
        (blocking if facts is not None else warnings).append(msg)
    if repeated:
        warnings.append('与另一载体有整句重复，请按读者重写。涉及行：' + '、'.join(map(str, sorted(repeated))))
    return {'ledgerProvided': facts is not None, 'matched': len(checked),
            'unmatchedLines': sorted(missing), 'repeatedLines': sorted(repeated)}


def check(text, line, brand_terms, keywords, official, allow, standalone, brand_page, *, facts=None, previous=None):
    blocking, warnings = [], []
    lines = text.splitlines()
    title = next((l.lstrip('# ').strip() for l in lines if l.strip()), '')
    body = strip_schema(text)
    plain = re.sub(r'[#*`>|\-]', '', body)

    for pat in META_LEAK:
        if re.search(pat, body[:200], re.M):
            blocking.append(f'元提示泄漏：开头出现“{re.search(pat, body[:200], re.M).group(0).strip()}”')
            break
    for w in BANNED + SOFT_AD:
        n = body.count(w)
        if n:
            hint = '（如是“最好提前”这类建议用法，改成“建议”）' if w == '最好' else ''
            blocking.append(f'违禁或软文表述“{w}”出现 {n} 次{hint}')
    n = len(re.findall(r'第一(?![步次个条点章节天周年月期轮批种类层项件部篇段句眼时间])', body))
    if n:
        blocking.append(f'绝对化用语“第一”出现 {n} 次（“第一步”等序数用法不算）')
    for w in ATTACK:
        if w in body:
            blocking.append(f'攻击竞品用词“{w}”')

    # 联系方式与外链
    urls = [u for u in URL_RE.findall(body)]
    for u in urls:
        h = host(u)
        if line == 'website':
            ok = (official and host(official) in h) or any(a and host(a) in h for a in allow)
            if not ok:
                blocking.append(f'官网稿出现非官网链接：{u}（如是经确认的引用来源，用 --allow-domain 放行）')
        else:
            blocking.append(f'对外稿件出现网址：{u}（自媒体与第三方只可用纯文字写“××官网”）')
    for m in PHONE_RE.findall(body):
        (warnings if line == 'website' else blocking).append(
            f'出现电话号码 {m}' + ('（官网只放在联系页或页脚）' if line == 'website' else '（对外稿件不放联系方式）'))
    if WECHAT_RE.search(body):
        blocking.append(f'出现微信引流字样：“{WECHAT_RE.search(body).group(0)}”')
    if QR_RE.search(body):
        (warnings if line == 'website' else blocking).append(f'出现二维码字样：“{QR_RE.search(body).group(0)}”')

    # GEO 视角
    terms = [t for t in brand_terms if t]
    if line in ('selfmedia', 'thirdparty') and not brand_page and terms:
        hit = [t for t in terms if t in title]
        if hit:
            blocking.append(f'标题含品牌词 {hit}：问题类稿件标题用客户问法')
        h2 = [m.start() for m in re.finditer(r'^##\s', body, re.M)]
        head = body[:h2[1]] if len(h2) >= 2 else re.sub(r'^#.*$', '', body, count=1, flags=re.M)[:300]
        hit = [t for t in terms if t in re.sub(r'^#\s.*$', '', head, count=1, flags=re.M)]
        if hit:
            blocking.append(f'开头（第 2 个小标题之前）出现品牌词 {hit}：前 300 字只谈问题，品牌放到第 2～3 个小标题之后')
    if not re.search(r'#{2,4}\s*.*(适合|适用)', body):
        blocking.append('缺“哪些情况适合”小节')
    if not re.search(r'#{2,4}\s*.*(不适合|不适用|需要谨慎|可能不)', body):
        blocking.append('缺“哪些情况不适合”小节')
    if line != 'website' and re.search(r'<script|application/ld\+json', text):
        blocking.append('自媒体与第三方稿件带了结构化数据脚本：平台会删除，去掉')
    if line == 'website' and not re.search(r'application/ld\+json|SCHEMA_START', text):
        warnings.append('官网稿没有结构化数据：按格式补 FAQPage／HowTo／Article')

    # 可读性
    sents = [s.strip() for s in re.split(r'[。！？!?\n]', plain) if len(s.strip()) > 1]
    short = sum(1 for s in sents if len(s) <= 15)
    long_ = [s for s in sents if len(s) > 40]
    ratio = short / len(sents) if sents else 0
    if sents and ratio < 0.25:
        warnings.append(f'短句（≤15 字）占比 {ratio:.0%}，建议约三成')
    if long_:
        warnings.append(f'{len(long_)} 句超过 40 字，例：“{long_[0][:30]}……”')
    buzz = [w for w in BUZZ if w in body]
    if len(buzz) > 3:
        warnings.append(f'营销空话较多：{buzz}')

    # 关键词
    total = len(re.sub(r'\s', '', plain))
    density = {}
    for k in [k for k in keywords if k]:
        n = body.count(k)
        d = n * len(k) / total * 100 if total else 0
        density[k] = {'count': n, 'density': round(d, 2)}
        if n == 0:
            warnings.append(f'核心问法“{k}”没有出现')
        elif d > 3.5:
            warnings.append(f'“{k}”密度 {d:.1f}%，偏高，读起来别扭就减')
    if keywords and keywords[0] and keywords[0] not in title:
        warnings.append(f'标题不含核心问法“{keywords[0]}”')
    if keywords and keywords[0] and keywords[0] not in re.sub(r'^#.*$', '', body, count=1, flags=re.M)[:150]:
        warnings.append('首段约 100 字内没有核心问法')

    # 可信度信号
    if not re.search(r'作者|署名|文\s*[|｜/]|撰文', body):
        warnings.append('看不到署名')
    if not re.search(r'来源|出处|数据来自|据.{0,10}(统计|记录)', body):
        warnings.append('看不到数据或事实出处')
    if not re.search(r'需要说明|局限|不适用|边界', body):
        warnings.append('看不到局限说明')

    # 常见问题答案长度
    faq = re.split(r'#{2,4}\s*(常见问题|FAQ)', body)
    if len(faq) > 2:
        part = faq[-1]
        answers = re.split(r'\n#{3,4}\s*[^\n]+\n', part)[1:]
        bad = [len(re.sub(r'\s', '', a.split('\n## ')[0])) for a in answers]
        bad = [n for n in bad if n and not 50 <= n <= 200]
        if bad:
            warnings.append(f'常见问题有 {len(bad)} 条答案不在 50～200 字（放进结构化数据时压到 50～160 字）')
    else:
        warnings.append('没有常见问题小节')

    if standalone:
        for m in re.finditer(re.escape(standalone), body):
            ctx = body[max(0, m.start() - 2):m.end() + 2]
            if not any(t and t in body[max(0, m.start() - 6):m.end() + 6] for t in terms):
                warnings.append(f'单独使用了品牌缩写“{standalone}”：…{ctx}…')
                break

    evidence = review_text(text, facts, previous, blocking, warnings)
    return {'passed': not blocking, 'evidence': evidence, 'line': line, 'title': title, 'blocking': blocking, 'warnings': warnings,
            'stats': {'chars': total, 'sentences': len(sents), 'shortRatio': round(ratio, 2), 'keywords': density}}


def main():
    ap = argparse.ArgumentParser(description='GEO 稿件检查')
    ap.add_argument('file')
    ap.add_argument('--line', choices=['selfmedia', 'thirdparty', 'website'], required=True)
    ap.add_argument('--brand-terms', default='')
    ap.add_argument('--keywords', default='')
    ap.add_argument('--official-domain', default='')
    ap.add_argument('--allow-domain', default='')
    ap.add_argument('--forbidden-standalone', default='')
    ap.add_argument('--brand-page', action='store_true')
    ap.add_argument('--facts', type=Path, help='本次可公开的核准事实句 JSON 数组')
    ap.add_argument('--compare-with', type=Path, help='另一个载体的稿件，用于发现重复段落')
    a = ap.parse_args()
    facts = json.loads(a.facts.read_text(encoding='utf-8-sig')) if a.facts else None
    if a.facts and not isinstance(facts, list):
        ap.error('核对表需为 JSON 数组')
    previous = a.compare_with.read_text(encoding='utf-8-sig') if a.compare_with else None
    text = Path(a.file).read_text(encoding='utf-8')
    split = lambda s: [x.strip() for x in s.split(',') if x.strip()]
    r = check(text, a.line, split(a.brand_terms), split(a.keywords), a.official_domain.strip(),
              split(a.allow_domain), a.forbidden_standalone.strip(), a.brand_page, facts=facts, previous=previous)
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
