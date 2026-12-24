import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, 'data', 'geo', 'osm_place.json'), encoding='utf-8'))
hits = []
for f in d['features']:
    nm = f['props'].get('name') or ''
    if ('培田' in nm or '宣和' in nm) and f['rings']:
        hits.append((nm, f['props'].get('class'), f['rings'][0][0]))
print('HITS', len(hits))
for h in hits[:15]: print(h)
p = os.path.join(ROOT, 'research', 'nominatim-peitian.json')
if os.path.exists(p): print('NOM', open(p, encoding='utf-8').read()[:400])