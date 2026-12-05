"""Turn every table in docs/data_sources.md into a CSV in data/source_tables/ plus an index file.
These are the figures taken from public sources (company filings, trackers, news), kept in their original table shape.
Run from this folder: python export_source_tables.py
"""
import os, re, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'data', 'source_tables'); os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT): os.remove(os.path.join(OUT, f))
lines = open(os.path.join(ROOT, 'docs', 'data_sources.md')).read().split('\n')
heads = ['', '']; tables = []; cur = None
for l in lines:
    m = re.match(r'(#{2,3}) (.*)', l)
    if m:
        heads[len(m.group(1)) - 2] = m.group(2); heads[len(m.group(1)) - 2 + 1:] = ['']
        cur = None; continue
    if l.startswith('|'):
        cells = [c.strip().replace('`', '') for c in l.strip().strip('|').split('|')]
        if set(''.join(cells)) <= set('-: '): continue
        if cur is None: cur = {'section': ' / '.join(h for h in heads if h), 'rows': []}; tables.append(cur)
        cur['rows'].append(cells)
    else: cur = None
index = []
for i, t in enumerate(tables, 1):
    slug = re.sub(r'[^a-z0-9]+', '_', t['section'].lower()).strip('_')[:45]
    name = f'{i:02d}_{slug}.csv'
    with open(os.path.join(OUT, name), 'w', newline='') as fh: csv.writer(fh).writerows(t['rows'])
    index.append([name, t['section'], len(t['rows']) - 1, ' | '.join(t['rows'][0])])
with open(os.path.join(OUT, '00_index.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['file', 'section', 'rows', 'columns']); w.writerows(index)
print(len(tables), 'tables')
