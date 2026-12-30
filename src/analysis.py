"""Generate the decision tables and offline explorer. Python 3.11+, stdlib only."""
import json
import random
from statistics import correlation, mean, quantiles
from collections import defaultdict
from prepare import ROOT, read, write


def orders():
    for x in read(ROOT/'data/orders.csv'):
        for name in 'revenue profit price discount source_profit'.split():
            x[name] = float(x[name])
        for name in 'units missing_units missing_price missing_discount repeated_id included'.split():
            x[name] = int(x[name])
        x['complete'] = not (x['missing_units'] or x['missing_price'] or x['missing_discount'])
        x['flag'] = x['profit'] > x['revenue']
        yield x


def summarize(rows, by):
    groups = defaultdict(list)
    for r in rows:
        groups[r[by]].append(r)
    for key, g in sorted(groups.items()):
        rev = sum(r['revenue'] for r in g)
        p = sum(r['profit'] for r in g)
        yield {by:key, 'orders':len(g), 'revenue':round(rev, 2), 'profit':round(p, 2),
               'margin_pct':round(100*p/rev, 3) if rev else '',
               'profit_per_order':round(p/len(g), 2), 'loss_orders':sum(r['profit'] < 0 for r in g),
               'observed_discounts':sum(not r['missing_discount'] for r in g),
               'complete_inputs':sum(r['complete'] for r in g), 'profit_gt_revenue':sum(r['flag'] for r in g)}


def sensitivity(data):
    base = [r for r in data if r['included']]
    cases = [
        ('Course export', base, 'profit'),
        ('Discount recorded', [r for r in base if not r['missing_discount']], 'profit'),
        ('All pricing inputs recorded', [r for r in base if r['complete']], 'profit'),
        ('Profit <= revenue', [r for r in base if not r['flag']], 'profit'),
        ('No conflicting IDs', [r for r in base if not r['repeated_id']], 'profit'),
        ('Before last exclusions, discount recorded',
         [r for r in data if not r['missing_discount']], 'source_profit')]
    for label, sample, profit in cases:
        group = [r for r in sample if r['line']=='Basketball']
        pairs = [(r['discount'], r[profit]) for r in group]
        def pearson(rows):
            return correlation(*zip(*rows))
        rng = random.Random(42)
        boot = [pearson(rng.choices(pairs, k=len(pairs))) for _ in range(5000)]
        q = quantiles(boot, n=1000, method='inclusive')
        yield dict(sample=label, all_lines=len(sample), basketball=len(group),
                   pearson_r=round(pearson(pairs), 4), lower95=round(q[24], 4), upper95=round(q[974], 4))


def build():
    data = list(orders())
    base = [r for r in data if r['included']]
    for row in base:
        row['month'] = row['date'][:7]
    for key in ['line','city','product','channel','month']:
        write(ROOT/f'results/by_{key}.csv', list(summarize(base, key)))
    checks = list(sensitivity(data))
    write(ROOT/'results/discount_checks.csv', checks)
    print(*checks, sep='\n')
    keys = 'date city channel line product units price discount revenue profit missing_units missing_price missing_discount repeated_id'.split()
    payload = { 'keys': keys, 'rows':[[row[k] for k in keys] for row in base], 'checks':checks }
    body = json.dumps(payload, separators=(',',':'), allow_nan=False).replace('<',r'\u003c')
    template = (ROOT/'src/dashboard.html').read_text(encoding='utf-8')
    assert template.count('__PAYLOAD__') == 1
    (ROOT/'dashboard.html').write_text(template.replace('__PAYLOAD__', body), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    build()
