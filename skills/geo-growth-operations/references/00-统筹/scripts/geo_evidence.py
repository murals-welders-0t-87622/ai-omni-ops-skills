"""可见度与复测共用的证据口径。只读本地记录，不请求外部服务。"""
from collections import defaultdict
from urllib.parse import urlsplit


RECOMMEND_CATEGORIES = {'行业选择', '具体场景', '对比与选型', '推荐', '场景', '对比'}


def parts(url):
    if not isinstance(url, str) or not url.strip():
        return None
    raw = url.strip()
    if any(ch.isspace() or ch == '\\' for ch in raw):
        return None
    try:
        p = urlsplit(raw if '://' in raw else 'https://' + raw)
        host = (p.hostname or '').lower().rstrip('.')
        if p.scheme not in ('http', 'https') or p.username is not None or not host:
            return None
        if '.' not in host or any(not label for label in host.split('.')):
            return None
        port = p.port
    except ValueError:
        return None
    if port == {'https': 443, 'http': 80}[p.scheme]:
        port = None
    return host, port, p.path or '/', p.query


def host(url):
    info = parts(url)
    return info[0].removeprefix('www.') if info else ''


def page(url):
    """保留路径大小写和业务参数。只忽略片段与明确的追踪参数。"""
    info = parts(url)
    if not info:
        return None
    domain, port, path, query = info
    kept = tuple(x for x in query.split('&') if x and not x.lower().startswith('utm_'))
    return (domain, port, path, kept)


def belongs(domain, sites):
    for site in sites:
        root = host(site)
        if root and (domain == root or domain.endswith('.' + root)):
            return True
    return False


def urls(row):
    items = row.get('citations')
    if not isinstance(items, list) or row.get('citationsKnown') is False:
        return []
    raw = (x.get('url') if isinstance(x, dict) else x for x in items)
    return [s for s in raw if parts(s)]


def sources_known(row):
    items = row.get('citations')
    return (isinstance(items, list) and row.get('citationsKnown') is not False
            and len(urls(row)) == len(items))


def cited(row, domains):
    if not any(host(d) for d in domains):
        return None
    if any(belongs(host(url), domains) for url in urls(row)):
        return True
    return False if sources_known(row) else None


def scope(q, names):
    text = (q.get('text') or '').strip().casefold()
    if q.get('withBrand') is True or any(n.casefold() in text for n in names if n):
        return '点名题'
    if text and q.get('withBrand') is False:
        return '自然题'
    return '待分类'


def question_map(data):
    groups = defaultdict(list)
    for q in data.get('questions', []):
        groups[q['id']].append(q)
    return {i: group[0] for i, group in groups.items()
            if i and len(group) == 1 and (group[0].get('text') or '').strip()}


def status(row):
    if (row.get('simulated') or row.get('historical')
            or str(row.get('method', '')).casefold() in ('mock', 'simulation', 'simulated', '模拟', 'historical')):
        return 'not_tested'
    if row.get('status') == 'not_tested':
        return 'not_tested'
    if row.get('status') != 'ok' or not str(row.get('platform') or '').strip():
        return 'failed'
    if not isinstance(row.get('answer'), str) or not row['answer'].strip():
        return 'failed'
    return 'ok'


CONDITIONS = ('platform', 'method', 'mode', 'region', 'model', 'surface', 'loginState', 'newSession', 'online')


def setting(row):
    return tuple(str(row.get(k) or '').strip() for k in CONDITIONS[2:7]) + (row.get('newSession'), row.get('online'))


def capture_key(row):
    return (row.get('questionId'), row.get('platform'), row.get('method', 'browser'),
            *setting(row), row.get('sampleId'))


def ranked(row, names):
    """只认复核后的明示推荐顺序。None 表示未知，0 表示有排序但未上榜。"""
    order = row.get('recommendationOrder')
    if row.get('online') is not True or not isinstance(order, list) or not order or not names:
        return None
    if not all(isinstance(s, str) and s.strip() for s in order):
        return None
    if any(s.strip().casefold() not in row['answer'].casefold() for s in order):
        return None
    allowed = {n.strip().casefold() for n in names}
    values = [s.strip().casefold() for s in order]
    hits = [i for i, s in enumerate(values, 1) if s in allowed]
    if len(set(values)) != len(values) or len(hits) > 1:
        return None
    if (not isinstance(row.get('recommended'), bool) or row['recommended'] != bool(hits)
            or (hits and row.get('mentioned') is False)):
        return None
    return hits[0] if hits else 0
