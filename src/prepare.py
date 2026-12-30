"""Reconstruct the course export from the original Nike sales CSV."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
CITIES = {'bengaluru': 'Bangalore', 'Hyd': 'Hyderabad', 'hyderbad': 'Hyderabad'}


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def parse_date(s):
    fmt = '%d-%m-%Y' if s[2] == '-' else ('%Y/%m/%d' if '/' in s else '%Y-%m-%d')
    return datetime.strptime(s, fmt).date().isoformat()


def reconstruct(rows):
    counts = []
    def count(label, n):
        counts.append(dict(step=label, removed=counts[-1]['remaining']-n if counts else 0, remaining=n))

    count('Source rows', len(rows))
    first, conflicts = {}, set()
    for item in rows:
        key = item['Order_ID']
        if key in first:
            conflicts.add(key)
        first.setdefault(key, item)
    count('Keep first occurrence of each ID', len(first))
    dated = [r for r in first.values() if r['Order_Date']]
    count('Require date', len(dated))

    # The median population is important for matching the submitted export.
    groups = defaultdict(list)
    for row in dated:
        for field in ['Units_Sold', 'MRP']:
            if row[field]:
                groups[row['Product_Line'], field].append(D(row[field]))
    fills = {k: median(v) for k, v in groups.items()}
    positive = [r for r in dated if not r['Units_Sold'] or D(r['Units_Sold']) > 0]
    count('Exclude nonpositive units', len(positive))
    valid = [r for r in positive if 0 <= D(r['Discount_Applied'] or 0) <= 1]
    count('Exclude out-of-range discounts', len(valid))
    data = []
    for r in valid:
        line = r['Product_Line']
        units = D(r['Units_Sold']) if r['Units_Sold'] else fills[line, 'Units_Sold']
        price = D(r['MRP']) if r['MRP'] else fills[line, 'MRP']
        discount = D(r['Discount_Applied'] or 0)
        revenue = units * price * (1-discount)
        profit = D(r['Profit'])
        # These two conventions reproduce the course file empirically.
        # Keep pre-adjustment data for a sensitivity check independent of them.
        excluded = discount >= D('0.95') and profit > 500
        adjusted = D(0) if not revenue and profit > 0 else profit
        if units != int(units) or price <= 0:
            raise ValueError('Unexpected price or quantity')
        data.append(dict(order_id=r['Order_ID'], date=parse_date(r['Order_Date']),
                         city=CITIES.get(r['Region'], r['Region']), channel=r['Sales_Channel'],
                         line=line, product=r['Product_Name'], size=r['Size'] or 'Unknown',
                         units=int(units), price=f'{price:.3f}', discount=f'{discount:.2f}',
                         revenue=f'{revenue:.5f}', profit=f'{adjusted:.2f}', source_profit=f'{profit:.2f}',
                         missing_units=int(not r['Units_Sold']), missing_price=int(not r['MRP']),
                         missing_discount=int(not r['Discount_Applied']),
                         repeated_id=int(r['Order_ID'] in conflicts), included=int(not excluded)))
    count('Match course cohort (inferred rule)', sum(row['included'] for row in data))
    return data, counts


def compare(data, reference):
    expected = {x['Order_ID']: x for x in reference}
    actual = {x['order_id']: x for x in data if x['included']}
    if len(expected) != len(reference) or expected.keys() != actual.keys():
        raise ValueError('Order IDs differ')
    for oid, x in actual.items():
        y = expected[oid]
        for col, name in [('units','Units_Sold'),('price','MRP'),('discount','Discount_Applied'),
                          ('revenue','Revenue'),('profit','Profit')]:
            if abs(D(x[col])-D(y[name])) > D('0.000001'):
                raise ValueError((oid, col))
        for col, name in [('date','Order_Date'), ('city','Region'), ('channel','Sales_Channel'),
                          ('line','Product_Line'), ('product','Product_Name')]:
            if x[col] != y[name]:
                raise ValueError((oid, col))
    print(f'Matched {len(actual)} IDs, five numeric fields and five dimensions.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('--compare', type=Path, help='Optional original cleaned course file')
    args = parser.parse_args()
    data, counts = reconstruct(read(args.source))
    if args.compare:
        compare(data, read(args.compare))
    if [x['remaining'] for x in counts] != [2500,2386,1804,1499,1386,1367]:
        raise ValueError('Unexpected dataset version. Review row counts before replacing the snapshot.')
    write(ROOT/'data/orders.csv', data)
    write(ROOT/'results/cohort.csv', counts)
