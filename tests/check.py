"""Check the financial results, portable model and report bindings without Power BI."""
import base64
import json
import re
import sys
import zlib
from pathlib import Path
from statistics import correlation
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from analysis import orders, ROOT, read
from powerbi import MODEL, DEF

data = list(orders())
base = [x for x in data if x['included']]
assert len(data) == len({x['order_id'] for x in data}) == 1386
assert len(base) == 1367
assert all(abs(x['revenue'] - x['units']*x['price']*(1-x['discount'])) < 1e-6 for x in data)
assert sum(r['complete'] for r in base)==83
assert sum(r['missing_discount'] for r in base)==993
assert sum(r['flag'] for r in base)==43
assert sum(r['profit']<0 for r in base)==324
assert round(sum(x['profit'] for x in base),2)==1880038.03
assert round(sum(x['revenue'] for x in base),2)==14042822.91
for f in (ROOT/'results').glob('by_*.csv'):
    rows = read(f)
    assert sum(int(x['orders']) for x in rows)==1367
    assert abs(sum(float(x['profit']) for x in rows)-1880038.03)<0.01

model = json.loads((MODEL/'model.bim').read_text(encoding='utf8'))['model']
fields, tables = {}, {}
for t in model['tables']:
    name = t['name']
    cols = [c['name'] for c in t['columns']]
    fields[name] = set(cols+[m['name'] for m in t.get('measures',[])])
    expr = t['partitions'][0]['source']['expression']
    packed = json.loads(expr[1].split(' = ')[1].rstrip(','))
    raw = json.loads(zlib.decompress(base64.b64decode(packed),-15))
    tables[name] = [dict(zip(cols,row,strict=True)) for row in raw]
for rel in model['relationships']:
    source = [r[rel['fromColumn']] for r in tables[rel['fromTable']]]
    targets = [r[rel['toColumn']] for r in tables[rel['toTable']]]
    assert len(targets)==len(set(targets)) and set(source)==set(targets)
assert len(tables['Sales']) == 1367
lines = {r['Product']:r['Line'] for r in tables['Products']}
pairs = []
for x,r in zip(base,tables['Sales'],strict=True):
    assert x['revenue']==r['Estimated revenue'] and x['profit']==r['Reported profit']
    assert x['date']==r['Day'] and x['city']==r['City'] and x['line']==lines[r['Product']]
    if r['Known'] and x['line']=='Basketball':
        pairs.append((r['Discount'],r['Reported profit']))
assert len(pairs)==92 and round(correlation(*zip(*pairs)),4)==0.0548
visuals = list(DEF.rglob('visual.json'))
assert len(visuals)==36
for file in visuals:
    spec = json.loads(file.read_text(encoding='utf8'))
    pos = spec['position']
    assert pos['x']+pos['width']<=1280 and pos['y']+pos['height']<=760
    for role in spec['visual']['query']['queryState'].values():
        for v in role['projections']:
            table,key = v['queryRef'].split('.')
            assert key in fields[table]
ElementTree.parse(ROOT/'results/overview.svg')
for f in ROOT.glob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)',f.read_text(encoding='utf8')):
        if not target.startswith(('https://','#')):
            assert (ROOT/target.split('#')[0]).exists(),target
print('OK | Totals, quality flags, cohort sizes, Power Query rows, joins, visual bindings and local links')
