"""Read-only lookup of external style sources; entries are not installed capabilities."""
import argparse,json
from pathlib import Path

def search(query='',source='all',usable=False,category='',aspect='',kind=''):
    catalog=json.loads((Path(__file__).resolve().parents[1]/'assets/style-sources.json').read_text('utf8'))
    terms=query.casefold().split();rows=[]
    for row in catalog['entries']:
        if source!='all' and row['source']!=source:continue
        if usable and row.get('commercialUse')!='usable':continue
        if kind and row.get('kind')!=kind:continue
        if category and row.get('category')!=category:continue
        if aspect and row.get('aspect')!=aspect:continue
        haystack=' '.join(str(v) for v in row.values()).casefold()
        if all(term in haystack for term in terms):rows.append(row)
    return {'warning':'Source index only; reference-only entries may guide planning but their footage, marks, fonts and music never ship. Verify the current licence and actual implementation before use.','count':len(rows),'entries':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--query',default='');p.add_argument('--source',choices=['all','openmotion','lemo'],default='all');p.add_argument('--usable',action='store_true',help='only entries whose shipped source allows commercial use');p.add_argument('--category',default='',help='openmotion: product-demo launch brand partner event milestone talk title data explainer');p.add_argument('--kind',default='',help='studio-template local-package remix-profile original-example presenter-recipe reference-breakdown');p.add_argument('--aspect',default='');a=p.parse_args()
    print(json.dumps(search(a.query,a.source,a.usable,a.category,a.aspect,a.kind),ensure_ascii=False,indent=2))
