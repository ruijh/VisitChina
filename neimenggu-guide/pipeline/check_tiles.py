from pathlib import Path
import json
p=Path('data/tiles/ledger.json')
d=json.loads(p.read_text(encoding='utf-8'))
for r in d['items'][:2]:print(r)
print('ofm first', [r for r in d['items'] if r['kind']=='osm'][:2])
