# -*- coding: utf-8 -*-
import os, json, collections, time
from shapely.geometry import shape, Point, Polygon, LineString
from shapely import make_valid
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo')
PROV = shape(json.load(open(os.path.join(GEO, 'anhui_outline_wgs84.json'), encoding='utf-8'))['features'][0]['geometry'])
lp = os.path.join(GEO, 'osm_water.json')
j = json.load(open(lp, encoding='utf-8'))
kept, dropped, fixed = [], 0, 0
for f in j['features']:
    g = Polygon(f['rings'][0], f['rings'][1:])
    if not g.is_valid or g.area <= 0:
        g = make_valid(g)
        cand = [g] if g.geom_type == 'Polygon' else [x for x in getattr(g, 'geoms', []) if x.geom_type == 'Polygon']
        cand = [x for x in cand if x.is_valid and x.area > 0]
        if not cand: dropped += 1; continue
        g = max(cand, key=lambda x: x.area).buffer(0)
        if not g.is_valid or g.is_empty: dropped += 1; continue
        rings = [[[round(c[0], 5), round(c[1], 5)] for c in g.exterior.coords]] + [[[round(c[0], 5), round(c[1], 5)] for c in r.coords] for r in g.interiors]
        g2 = Polygon(rings[0], rings[1:])
        if not g2.is_valid:
            g2 = g2.buffer(0)
            if g2.geom_type == 'MultiPolygon': g2 = max(g2.geoms, key=lambda x: x.area)
            rings = [[[round(c[0], 5), round(c[1], 5)] for c in g2.exterior.coords]] + [[[round(c[0], 5), round(c[1], 5)] for c in r.coords] for r in g2.interiors]
            g2 = Polygon(rings[0], rings[1:])
        if not g2.is_valid or g2.area <= 0 or len(rings[0]) < 4: dropped += 1; continue
        f = dict(f, rings=rings); fixed += 1
    kept.append(f)
j['features'] = kept; j['featureCount'] = len(kept)
json.dump(j, open(lp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('water fixed', fixed, 'dropped', dropped, 'kept', len(kept))
