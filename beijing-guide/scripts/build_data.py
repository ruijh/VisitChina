# -*- coding: utf-8 -*-
"""Assemble Beijing-only build/data.json and build/photos from validated project inputs."""
import sys, json, base64, shutil, hashlib, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vendor' / 'python'))
import numpy as np
from shapely.geometry import shape as geo_shape

R = Path(__file__).resolve().parents[1]
B = R / 'build'
(B / 'photos').mkdir(parents=True, exist_ok=True)

region = json.load(open(R/'data'/'region.json', encoding='utf-8'))
bbox_l = region['bbox']
grid_meta = json.load(open(B/'_grid-meta.json', encoding='utf-8'))
grid = np.load(B/'_grid.npy').astype('<i2')
nx, ny = grid_meta['nx'], grid_meta['ny']
assert grid.shape == (ny, nx) and len(grid.tobytes()) == nx*ny*2
assert int(grid.min()) >= 0 and int(grid.max()) > 2000
hmax = int(grid_meta['hmax']); relief = float(grid_meta['relief'])

# ---------------- boundaries
districts = json.load(open(R/'data'/'geo'/'districts-wgs84.json', encoding='utf-8'))['features']
prov_doc = json.load(open(R/'data'/'geo'/'province-wgs84.json', encoding='utf-8'))
prov_geom = geo_shape(prov_doc['geometry'])
def polys(g): return list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
def rings_of(g):
    out = []
    for poly in polys(g):
        out.append([[round(x, 6), round(y, 6)] for x, y in poly.exterior.coords])
        for hole in poly.interiors:
            out.append([[round(x, 6), round(y, 6)] for x, y in hole.coords])
    return out
province_rings = rings_of(prov_geom)
prefectures = []
for d in districts:
    g = geo_shape(d['geometry'])
    assert g.is_valid and not g.is_empty
    prefectures.append({'name': d['name'], 'adcode': d['adcode'], 'rings': rings_of(g)})
assert len(prefectures) == 16

# ---------------- OSM canonical -> build layers
canon = json.load(open(R/'data'/'geo'/'osm-canonical.json', encoding='utf-8'))['features']
by_layer = {}
for f in canon:
    by_layer.setdefault(f['properties']['source_layer'], []).append(f)

def pt_coords(f):
    g = f['geometry']; assert g['type'] == 'Point'; return g['coordinates']

cities = []
seen_city = set()
for f in by_layer.get('place', []):
    p = f['properties']; cls = p.get('class'); name = (p.get('name') or '').strip()
    if cls in ('city', 'province', 'state', 'county') and name:
        key = (name, round(pt_coords(f)[0], 3))
        if key in seen_city: continue
        seen_city.add(key)
        cities.append({'name': name, 'lng': round(pt_coords(f)[0], 6), 'lat': round(pt_coords(f)[1], 6), 'level': 1 if name == '北京市' else 2, 'source': 'OpenFreeMap place z10'})
# add up to 12 most important towns from OSM as county-level labels
towns = []
for f in by_layer.get('place', []):
    p = f['properties']; cls = p.get('class'); name = (p.get('name') or '').strip()
    if cls == 'town' and name and isinstance(p.get('rank'), (int, float)):
        towns.append((p.get('rank'), name, pt_coords(f)))
towns.sort(key=lambda x: (x[0], x[1]))
added = 0
for rank, name, c in towns:
    if any(x['name'] == name for x in cities): continue
    cities.append({'name': name, 'lng': round(c[0], 6), 'lat': round(c[1], 6), 'level': 2, 'source': 'OpenFreeMap place z10'})
    added += 1
    if added >= 12: break
assert any(c['name'] == '北京市' and c['level'] == 1 for c in cities)

peaks = []
seen_peak = set()
pk = []
for f in by_layer.get('mountain_peak', []):
    p = f['properties']; name = (p.get('name') or '').strip(); ele = p.get('ele')
    if not name or '无名' in name or not isinstance(ele, (int, float)): continue
    if name in seen_peak: continue
    seen_peak.add(name)
    c = pt_coords(f)
    pk.append({'name': name, 'lng': round(c[0], 6), 'lat': round(c[1], 6), 'ele': int(round(ele)), 'source': 'OpenFreeMap mountain_peak z10'})
pk.sort(key=lambda x: -x['ele'])
peaks = pk[:40]
assert len(peaks) >= 20

lakes = []
for f in by_layer.get('water_name', []):
    p = f['properties']; name = (p.get('name') or '').strip()
    if not name: continue
    g = geo_shape(f['geometry']); c = g.centroid
    lakes.append({'name': name, 'lng': round(c.x, 6), 'lat': round(c.y, 6), 'class': p.get('class'), 'source': 'OpenFreeMap water_name z10'})
assert len(lakes) >= 5

def line_parts(g):
    t = g['type']; c = g['coordinates']
    if t == 'LineString': return [c]
    if t == 'MultiLineString': return c
    return []
river_feats = []
for f in by_layer.get('waterway', []):
    parts = line_parts(f['geometry'])
    lines = []
    for part in parts:
        pts = [[round(x, 6), round(y, 6)] for x, y in part]
        if len(pts) >= 2: lines.append(pts)
    if not lines: continue
    length = sum(sum(math.hypot(lines[k][i+1][0]-lines[k][i][0], lines[k][i+1][1]-lines[k][i][1]) for i in range(len(lines[k])-1)) for k in range(len(lines)))
    river_feats.append({'name': (f['properties'].get('name') or '').strip(), 'class': f['properties'].get('class'), 'lines': lines, 'length': length})
river_feats.sort(key=lambda x: -x['length'])
rivers = []; riverLabels = []; labeled = set()
for idx, rf in enumerate(river_feats):
    tier = 1 if idx < 15 else 2 if idx < 55 else 3
    rivers.append({'tier': tier, 'lines': rf['lines'], 'class': rf['class'], 'name': rf['name']})
    if rf['name'] and rf['name'] not in labeled and len(riverLabels) < 26 and rf['length'] > 0.03:
        labeled.add(rf['name'])
        longest = max(rf['lines'], key=len)
        # choose an interior segment along the longest part for a stable direction
        n = len(longest); i0 = max(0, min(n-2, int(n*0.35))); i1 = min(n-1, i0 + max(1, n//5))
        a = longest[i0]; b = longest[i1]
        if a == b: a = longest[0]; b = longest[-1]
        mx = round((a[0] + b[0]) / 2, 6); my = round((a[1] + b[1]) / 2, 6)
        riverLabels.append({'text': rf['name'], 'lng': mx, 'lat': my, 'a': a, 'b': b, 'tier': tier})
assert len(rivers) >= 50 and len(riverLabels) >= 8

# ---------------- photos selected
selected = json.load(open(R/'research'/'selected.json', encoding='utf-8'))
sel_by = {x['id']: x for x in selected['items']}
assert len(sel_by) == 20
for sid, it in sel_by.items():
    srcf = R/'photos'/'final'/f'{sid}.jpg'
    assert srcf.exists() and srcf.stat().st_size > 20000
    shutil.copy2(srcf, B/'photos'/f'{sid}.jpg')
    assert hashlib.sha256(srcf.read_bytes()).hexdigest() == it['sha256'], 'photo sha mismatch ' + sid

# ---------------- attractions merge
attr = json.load(open(R/'data'/'attractions.json', encoding='utf-8'))
coords = {x['id']: x for x in json.load(open(R/'research'/'coords.json', encoding='utf-8'))['items']}
facts = {x['id']: x for x in json.load(open(R/'research'/'facts.json', encoding='utf-8'))['items']}
attractions = []
for a in attr['attractions']:
    sid = a['id']; c = coords[sid]; fa = facts[sid]; ph = sel_by[sid]
    assert len(fa['highlights']) >= 5 and len(fa['tips']) >= 3
    for k in ('ticket','booking','hours','transport','bestSeason','duration'):
        assert fa['practical'].get(k), f'{sid} missing practical.{k}'
    lic = ph['license']; unconfirmed = ph.get('licenseStatus') != 'open'
    note = '视觉与元数据已核验（checked 不等于另行商业授权）'
    if unconfirmed: note = '⚠ 未确认开放许可，使用前请核实来源页 · ' + note
    attractions.append({
        'id': sid, 'name': a['name'], 'tier': a['tier'], 'city': '北京市', 'county': c['city'],
        'lng': round(float(c['lng']), 7), 'lat': round(float(c['lat']), 7),
        'coordSource': c['coordSource'],
        'coordNotes': f"代表点类型：{c['objectKind']}；{c['notes']}；仅地图代表点，非米级导航",
        'coordAccuracy': '代表点/景区量级，非米级导航',
        'objectKind': c['objectKind'],
        'level': '',
        'summary': fa['summary'], 'highlights': fa['highlights'], 'tips': fa['tips'],
        'practical': {k: fa['practical'][k] for k in ('ticket','booking','hours','transport','bestSeason','duration')},
        'sources': fa.get('sources', []),
        'photo': {
            'file': f'photos/{sid}.jpg', 'src': '', 'title': ph['title'], 'artist': ph['artist'],
            'license': lic, 'licenseStatus': ph.get('licenseStatus', 'unconfirmed'),
            'page': ph['page'], 'note': note,
            'visualChecked': True, 'decodedSize': ph['decoded_size'], 'sha256': ph['sha256']
        }
    })
assert len(attractions) == 20 and len({a['id'] for a in attractions}) == 20
assert len(attr['order']) == 20 and set(attr['order']) == {a['id'] for a in attractions}

tiers = {
    'S': {'name': '必游地标', 'label': '必游地标', 'desc': '中轴与世界遗产核心', 'color': attr['tiers']['S']['color']},
    'A': {'name': '深度推荐', 'label': '深度推荐', 'desc': '皇家园林与长城精粹', 'color': attr['tiers']['A']['color']},
    'B': {'name': '城市漫游', 'label': '城市漫游', 'desc': '博物馆与山水慢游', 'color': attr['tiers']['B']['color']},
}
bbox = {'lng0': bbox_l[0], 'lat0': bbox_l[1], 'lng1': bbox_l[2], 'lat1': bbox_l[3]}
data = {
    'province': '北京市', 'provinceId': 'beijing', 'bbox': bbox,
    'grid': {'nx': nx, 'ny': ny, 'step': grid_meta['step'], 'lng0': grid_meta['lng0'], 'lat0': grid_meta['lat0'], 'hmax': hmax, 'min': grid_meta['min'], 'heights': base64.b64encode(grid.tobytes()).decode('ascii')},
    'relief': relief,
    'provinceRings': province_rings,
    'province': province_rings,
    'prefectures': prefectures,
    'rivers': rivers,
    'cities': cities,
    'peaks': peaks,
    'lakes': lakes,
    'riverLabels': riverLabels,
    'attractions': attractions,
    'tiers': tiers,
    'order': attr['order'],
    'credits': {
        'boundary': 'DataV 北京市16区边界（GCJ-02 迭代转 WGS84）',
        'dem': 'Mapzen Terrarium z9 25块（真实高程，垂直夸张示意）',
        'water': 'OpenFreeMap MVT z10 64块 · © OpenStreetMap contributors',
        'photo': 'Wikimedia Commons / 逐站标注作者与许可'
    },
    'provenance': {
        'boundarySource': 'data/geo/beijing_full.json (raw GCJ-02) -> districts-wgs84.json / province-wgs84.json',
        'demSource': 'data/dem/tiles.json 25 Terrarium z9 tiles, R*256+G+B/256-32768',
        'mvtSource': 'data/geo/ofm-tiles.json 64 OpenFreeMap z10 MVT tiles decoded with VectorTile.toGeoJSON(x,y,z), clipped to Beijing',
        'photoSource': 'research/selected.json (20 visually checked Wikimedia Commons JPEGs)'
    }
}
# drop duplicate key alias before writing (keep 'province' rings only)
data.pop('provinceRings', None)
out = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
(B/'data.json').write_text(out, encoding='utf-8')
print('build/data.json', len(out), 'bytes; grid', nx, ny, 'hmax', hmax)
print('cities', len(cities), 'peaks', len(peaks), 'lakes', len(lakes), 'rivers', len(rivers), 'riverLabels', len(riverLabels), 'provinceRings', len(province_rings))
print('photo licenses', sorted(set(a['photo']['license'] for a in attractions)))
