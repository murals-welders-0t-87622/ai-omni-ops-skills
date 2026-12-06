#!/usr/bin/env python3
"""GEO 候选问题生成（标准库，不联网）。

按品牌、品类、城市、场景、人群、竞品和行业模板，扩出四层候选问题（品牌层、行业层、意图层、长尾层），
去重后输出。每条都标“来源=模板候选，待核”：要用客户原话、AI 实测、平台下拉等证据核过才能升为正式问题，
模板候选最高只能定 P2。

用法:
  python question_matrix.py config.json [--format json|csv] [--limit 200]

config.json:
  {"brand": "××烘焙", "aliases": ["××"], "category": "生日蛋糕", "industry": "餐饮",
   "cities": ["××区"], "scenarios": ["公司下午茶"], "audiences": ["宝妈"],
   "competitors": ["竞品甲"], "products": ["6寸动物奶油蛋糕"]}

前缀后缀与行业问答模板参照企业营销内容生成器（geo-optimization-cn 1.0.0）改写；
“最好的”等违禁说法只作客户问法，脚本会标“仅作问法，不进对外内容”。
"""
import argparse
import csv
import json
import sys

PREFIX = ['靠谱的', '口碑好的', '性价比高的', '附近的', '适合新手的', '最好的']
SUFFIX = ['哪家好', '多少钱', '怎么选', '流程是什么', '要多久', '怎么样', '有什么坑']
BANNED_IN_COPY = ['最好', '第一', '排名', '权威', '顶级', '首选']

INDUSTRY_QA = {
    '软件': ['{n}是做什么的', '{n}有哪些主要功能', '{n}适合什么规模的企业', '{n}怎么收费', '{n}和同类产品有什么区别',
           '{n}的数据安全怎么保障', '{n}能不能先试用', '{n}上手要多久'],
    '制造': ['{n}生产哪些产品', '{n}的产能和交期', '{n}的质量标准和检测', '{n}起订量是多少', '{n}能不能定制', '{n}有哪些资质'],
    '教育': ['{n}有哪些课程', '{n}适合什么基础的人', '{n}怎么上课', '{n}收费标准', '{n}学完能达到什么水平', '{n}退费规则'],
    '医疗': ['{n}擅长什么项目', '{n}医生资质', '{n}收费标准', '{n}怎么预约', '{n}的服务流程', '{n}有哪些注意事项'],
    '金融': ['{n}提供哪些服务', '{n}申请条件', '{n}费用怎么算', '{n}办理流程', '{n}是否正规持牌', '{n}有哪些风险'],
    '电商': ['{n}正品怎么保证', '{n}多久发货', '{n}怎么退换货', '{n}规格怎么选', '{n}和同类比怎么样', '{n}在哪里买'],
    '餐饮': ['{n}是什么口味', '{n}招牌是什么', '{n}人均多少', '{n}要不要提前预订', '{n}适合什么场合', '{n}营业时间和地址'],
    '房地产': ['{n}位置在哪', '{n}价格', '{n}户型', '{n}周边配套', '{n}交付时间', '{n}物业怎么样'],
    '咨询': ['{n}提供什么服务', '{n}服务流程', '{n}收费方式', '{n}周期多长', '{n}做过哪些案例', '{n}适合什么阶段的企业'],
    '物流': ['{n}覆盖哪些线路', '{n}时效', '{n}价格怎么算', '{n}能否上门取件', '{n}破损怎么赔', '{n}大件能不能运'],
}
ALIASES = {'互联网': '软件', 'SaaS': '软件', '科技': '软件', '工厂': '制造', '培训': '教育', '学校': '教育',
           '健康': '医疗', '保险': '金融', '零售': '电商', '美食': '餐饮', '烘焙': '餐饮', '地产': '房地产',
           '顾问': '咨询', '快递': '物流'}


def industry_key(name):
    for k in INDUSTRY_QA:
        if k in (name or ''):
            return k
    for a, k in ALIASES.items():
        if a in (name or ''):
            return k
    return None


def build(cfg):
    out, seen = [], set()

    def add(layer, text, factors='', note=''):
        t = text.strip().rstrip('？?') + '？'
        if t in seen:
            return
        seen.add(t)
        flag = '仅作问法，不进对外内容' if any(b in t for b in BANNED_IN_COPY) else ''
        out.append({'layer': layer, 'question': t, 'factors': factors, 'source': '模板候选，待核',
                    'maxPriority': 'P2', 'note': '；'.join(x for x in (note, flag) if x)})

    brand = cfg.get('brand', '')
    cat = cfg.get('category', '')
    cities = cfg.get('cities') or ['']
    key = industry_key(cfg.get('industry')) or industry_key(cat)
    names = [brand] + list(cfg.get('aliases', [])) + list(cfg.get('products', []))
    for n in [x for x in names if x]:
        add('品牌层', f'{n}是做什么的')
        add('品牌层', f'{n}怎么样')
        for tpl in INDUSTRY_QA.get(key, [])[:6]:
            add('品牌层', tpl.format(n=n))
    for tpl in INDUSTRY_QA.get(key, []):
        add('行业层', tpl.format(n=cat))
    add('行业层', f'{cat}有哪些常见误区')
    add('行业层', f'{cat}的行业标准是什么')
    for c in cities:
        for s in SUFFIX[:3]:
            add('意图层', f'{c}{cat}{s}', factors=f'地域={c}' if c else '')
        for p in PREFIX:
            add('意图层', f'{c}{p}{cat}推荐', factors=f'地域={c}' if c else '')
        for sc in cfg.get('scenarios', []):
            add('意图层', f'{c}{sc}，{cat}怎么选', factors='；'.join(x for x in (f'地域={c}' if c else '', f'场景={sc}') if x))
        for au in cfg.get('audiences', []):
            add('意图层', f'{au}在{c}找{cat}{SUFFIX[0]}', factors='；'.join(x for x in (f'地域={c}' if c else '', f'人群={au}') if x))
    for comp in cfg.get('competitors', []):
        add('意图层', f'{brand}和{comp}有什么区别', note='竞品对照')
        add('意图层', f'{comp}和别家比怎么样', note='竞品对照')
    for s in SUFFIX[1:]:
        add('长尾层', f'{cat}{s}')
    for prod in cfg.get('products', []):
        for s in ('多少钱', '能放多久', '要提前几天订', '适合几个人'):
            add('长尾层', f'{prod}{s}')
    return out


def main():
    ap = argparse.ArgumentParser(description='GEO 候选问题生成')
    ap.add_argument('config')
    ap.add_argument('--format', choices=['json', 'csv'], default='json')
    ap.add_argument('--limit', type=int, default=200)
    a = ap.parse_args()
    with open(a.config, encoding='utf-8') as f:
        cfg = json.load(f)
    rows = build(cfg)[:a.limit]
    sys.stdout.reconfigure(encoding='utf-8')
    if a.format == 'csv':
        w = csv.DictWriter(sys.stdout, fieldnames=['layer', 'question', 'factors', 'source', 'maxPriority', 'note'])
        w.writeheader()
        w.writerows(rows)
    else:
        print(json.dumps({'count': len(rows), 'items': rows,
                          'note': '全部为模板候选：用客户原话、AI 实测或平台下拉核过后再定优先级'},
                         ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
