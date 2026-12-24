# -*- coding: utf-8 -*-
"""地理校验：每个景点坐标是否落在其所属地市多边形内（直接读原始 GeoJSON，避免打包分组误差）"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
full = json.load(open(os.path.join(ROOT, 'assets', 'geo', 'anhui_full.json'), encoding='utf-8'))
out = json.load(open(os.path.join(ROOT, 'assets', 'geo', 'anhui_outline.json'), encoding='utf-8'))
data = json.load(open(os.path.join(ROOT, 'anhui-map', 'build', 'data.json'), encoding='utf-8'))


def in_ring(x, y, ring):
    n = len(ring)
    ins = False
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-15) + xi):
            ins = not ins
        j = i
    return ins


def in_geom(x, y, geom):
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    for poly in polys:
        if in_ring(x, y, poly[0]) and not any(in_ring(x, y, h) for h in poly[1:]):
            return True
    return False


prov_geom = out['features'][0]['geometry']
bad = []
for a in data['attractions']:
    x, y = a['lng'], a['lat']
    inprov = in_geom(x, y, prov_geom)
    city = next((f['properties']['name'] for f in full['features'] if in_geom(x, y, f['geometry'])), None)
    ok = inprov and city == a['city']
    if not ok:
        bad.append((a['id'], a['city'], city, inprov))
    print(f"{a['id'][:18]:18} {a['city'][:5]:5} {y:.4f},{x:.4f}  {str(city)[:6]:6} {'OK' if ok else 'X 不一致'}")

print('')
print('不一致:', len(bad))
for b in bad:
    print('  ', b)
