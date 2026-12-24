# -*- coding: utf-8 -*-
import json, collections
p = json.load(open('data/geo/osm_place.json', encoding='utf-8'))['features']
cities = [(x['props'].get('class'), x['props'].get('name'), x['rings'][0][0] if x['rings'] and x['rings'][0] else None) for x in p if x['props'].get('class') in ('city', 'state', 'town')]
print('CITY/STATE/TOWN:', [(c[0], c[1]) for c in cities if c[0] != 'town'])
print('TOWNS:', [c[1] for c in cities if c[0] == 'town'][:60])
pk = json.load(open('data/geo/osm_mountain_peak.json', encoding='utf-8'))['features']
rows = []
for x in pk:
    pr = x['props']; rows.append((float(pr.get('ele') or 0), pr.get('name'), x['rings'][0][0] if x['rings'] and x['rings'][0] else None))
rows.sort(key=lambda r: -r[0])
print('PEAKS', len(rows)); print([(r[1], int(r[0])) for r in rows[:30]])
w = json.load(open('data/geo/osm_water.json', encoding='utf-8'))['features']
print('WATER n', len(w), 'props sample', w[0]['props'], 'classes', collections.Counter([x['props'].get('class') for x in w]).most_common(8))
print('WATER named', [(x['props'].get('name'), x['props'].get('class')) for x in w if x['props'].get('name')][:20])
ww = json.load(open('data/geo/osm_waterway.json', encoding='utf-8'))['features']
cnt = collections.Counter([x['props'].get('name') for x in ww if x['props'].get('name')])
print('WATERWAY n', len(ww), 'props', ww[0]['props'] if ww else None, 'top', cnt.most_common(25))
pa = json.load(open('data/geo/osm_park.json', encoding='utf-8'))['features']
print('PARK n', len(pa), [x['props'].get('name') for x in pa][:20])
