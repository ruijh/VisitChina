# -*- coding: utf-8 -*-
"""Prepare compact WGS-84 web geo data: province + city boundaries (simplified with topology preserved), city centers."""
import os, json, datetime
from shapely.geometry import shape, mapping
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'data', 'geo', 'datav', 'wgs84'); OUT = os.path.join(ROOT, 'data', 'web'); os.makedirs(OUT, exist_ok=True)
r5 = lambda v: round(float(v), 5)
def polys(g, tol):
    if tol > 0: g = g.simplify(tol, preserve_topology=True)
    out = []
    for p in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        if p.is_empty or p.area <= 0: continue
        rings = [[[r5(x), r5(y)] for x, y in p.exterior.coords]] + [[[r5(x), r5(y)] for x, y in h.coords] for h in p.interiors]
        out.append(rings)
    return out
prov_fc = json.load(open(os.path.join(W, 'province.json'), encoding='utf-8'))
prov = shape(prov_fc['features'][0]['geometry'])
cities_fc = json.load(open(os.path.join(W, 'cities.json'), encoding='utf-8'))
doc = {'generatedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'crs': 'WGS-84', 'source': 'DataV areas_v3 (GCJ-02 raw) -> standard iterative inverse to WGS-84; simplified copies for web rendering only (originals kept full in data/geo/datav/wgs84)',
       'center': [113.5, 33.87], 'province': {'name': '河南省', 'bounds': [r5(v) for v in prov.bounds], 'polygons': polys(prov, 0.0006)}, 'cities': []}
for f in cities_fc['features']:
    p = f['properties']; g = shape(f['geometry'])
    doc['cities'].append({'adcode': p['adcode'], 'name': p['name'], 'center': p.get('centerWgs84'), 'areaKm2': p.get('areaKm2'), 'polygons': polys(g, 0.0012)})
out = os.path.join(OUT, 'geo-web.json'); json.dump(doc, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
pc = sum(len(poly[0]) for poly in doc['province']['polygons']); cc = sum(len(poly[0]) for c in doc['cities'] for poly in c['polygons'])
print('geo-web.json bytes', os.path.getsize(out), 'province outer points', pc, 'city outer points', cc, 'province polygons', len(doc['province']['polygons']), 'cities', len(doc['cities']))
