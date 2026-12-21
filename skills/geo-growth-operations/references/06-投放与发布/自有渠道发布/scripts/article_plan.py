"""只读规划。输入原品牌逐稿 view 数组；只输出预检清单，不接入平台。"""
import argparse
import json
from pathlib import Path
import re
import sys


def load_policy(workspace):
    root = Path(workspace)
    brand = (root / '.omni-brand-id').read_text(encoding='utf-8-sig').strip()
    path = root / '公域获客/GEO获客/长文分发偏好.json'
    if not path.is_file():
        return {'brandId':brand, 'accounts':{}}
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not brand or data.get('brandId') != brand or not isinstance(data.get('accounts'), dict):
        raise ValueError('分发偏好与当前品牌不符')
    for platform, checkpoint in data['accounts'].items():
        if not platform or not all(checkpoint.get(k) for k in ('id','created')):
            raise ValueError('请重新核对账号绑定')
    return data


def plan_article(row, policy=None):
    if policy and row.get('brandId') != policy['brandId']:
        raise ValueError('文章与本地工作空间品牌不符')
    pinned = (policy or {}).get('accounts', {})
    view = row['view']
    work = row['workId']
    source = view['source']
    if not work or source['kind'] != 'article' or not source.get('revision'):
        raise ValueError('需要长文章编号和当前版本')
    catalog = {p['platform']: p for p in view['catalog']}
    if not catalog or len(catalog) != len(view['catalog']):
        raise ValueError('目录缺失或重复，请重读')
    users = {a['id']: a for a in view['accounts']}
    if len(users) != len(view['accounts']) or any(not a or u['platform'] not in catalog for a, u in users.items()):
        raise ValueError('账号重复、缺失或不在当前目录')
    picks = row.get('selected', {})
    for platform, ids in picks.items():
        if not isinstance(ids, list) or not ids or len(ids) != len(set(ids)) or any(
                users.get(uid, {}).get('platform') != platform for uid in ids):
            raise ValueError('所选身份不属于该站或重复')
    history = view['history']
    if any(h.get('workId', work) != work or not h.get('platform') for h in history):
        raise ValueError('原单归属不完整，请核对作品')
    body = re.sub(r'<(style|script)\b[^>]*>[\s\S]*?</\1>', '', source.get('body') or '', flags=re.I)
    plain = re.sub(r'<[^>]+>', '\n', body)
    internal = re.search(r'图文待审|[（(【]待审[】)）]|[·｜|]\s*待审|_V\d+\b|^\s*(?:检查结果|问题编号|生成编号|配图来源清单)\s*[:：]',
                         source.get('title', '') + '\n' + plain, re.M | re.I)
    targets, coverage = [], []
    for key, spec in catalog.items():
        accounts = [u for u in users.values() if u['platform'] == key]
        prior = [h for h in history if h['platform'] == key and h.get('status') not in ('not_sent','preflight_failed')]
        result = {'platform': key, 'trial': bool(spec.get('trial')), 'accounts': len(accounts)}
        if key in row.get('sentPlatforms', []):
            result['state'] = 'published'
        elif prior:
            result['state'] = 'check_history'
        elif key in pinned and not any(u['id'] == pinned[key]['id'] and
                u.get('created') == pinned[key]['created'] for u in accounts):
            result['state'] = 'check_binding'
        elif not accounts:
            result['state'] = 'unbound'
        elif internal or source.get('missing') or not plain.strip() or not source.get('title','').strip():
            result['state'] = 'check_article'
        elif key in pinned and picks.get(key, [pinned[key]['id']]) != [pinned[key]['id']]:
            result['state'] = 'check_binding'
        elif len(accounts) > 1 and key not in picks and key not in pinned:
            result['state'] = 'choose_account'
        else:
            default = pinned[key]['id'] if key in pinned else accounts[0]['id']
            selected = [users[uid] for uid in picks.get(key, [default])]
            waiting = [u['id'] for u in selected if u.get('loginCheck') in ('required','checking')
                       or u.get('phase') in ('launching','uploading','login','filling')]
            ready = [u['id'] for u in selected if u['id'] not in waiting]
            result.update(state='selected' if ready else 'waiting', ids=ready, waiting=waiting)
            targets.extend({'id': uid} for uid in ready)
        coverage.append(result)
    return {'workId': work, 'revision': source['revision'], 'coverage': coverage,
            'previews': [{'action':'preview', 'workId':work, 'targets':targets[n:n+40]}
                         for n in range(0, len(targets), 40)]}


def plan(rows, policy=None):
    if not isinstance(rows, list) or not rows:
        raise ValueError('请提供逐篇 view 数组')
    if len({r['workId'] for r in rows}) != len(rows):
        raise ValueError('同一篇重复出现，请核对来源与版本')
    return [plan_article(r, policy) for r in rows]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--workspace', type=Path, help='已核对品牌身份的工作空间根目录')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    policy = load_policy(args.workspace) if args.workspace else None
    print(json.dumps(plan(json.loads(args.input.read_text(encoding='utf-8-sig')), policy), ensure_ascii=False, indent=2))
