# -*- coding: utf-8 -*-
"""广西 3D 旅游导览地图 —— 数据构建
输入仅限项目自身 data/geo/*、data/dem/*、data/attractions.json、photos/selected.json 与 photos/final/*。
输出: build/{data.json, terrain.jpg, normal.jpg, mask.png, preview_basemap.jpg, photos/<id>.jpg}
坐标统一 WGS84；DataV 行政边界已由 scripts 转 WGS84；OSM 图层来自 OpenFreeMap z10。
"""
import base64, collections, json, math, os, sys
import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon, MultiPolygon, shape
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
GEO = os.path.join(DATA, 'geo')
DEM = os.path.join(DATA, 'dem')
PHOTOS = os.path.join(ROOT, 'photos')
BUILD = os.path.join(ROOT, 'build')
EXPECTED_STATIONS = 20
os.makedirs(os.path.join(BUILD, 'photos'), exist_ok=True)

def load_json(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8-sig') as f:
        return json.load(f)

def osm(name):
    return json.load(open(os.path.join(GEO, 'osm', 'clipped', name + '.geojson'), encoding='utf-8'))['features']

BBOX = dict(lng0=104.40, lng1=112.10, lat0=20.86, lat1=26.43)
STEP = 1.0 / 60.0
TW = 2048
TH = int(round(TW * (BBOX['lat1'] - BBOX['lat0']) / (BBOX['lng1'] - BBOX['lng0'])))
NW = 1280
NH = int(round(NW * (BBOX['lat1'] - BBOX['lat0']) / (BBOX['lng1'] - BBOX['lng0'])))
CENTER_LAT, SCALE = 23.645, 14.0
RELIEF = 9.5
COS = math.cos(math.radians(CENTER_LAT))
KM_LNG = 111.32 * COS
KM_LAT = 110.574
ELEV_MAX = 2200.0
LIGHT = (math.sin(math.radians(315)) * math.cos(math.radians(48)), math.cos(math.radians(315)) * math.cos(math.radians(48)), math.sin(math.radians(48)))
print(f'纹理 {TW}x{TH}  法线 {NW}x{NH}')

def l2p(lng, lat, w, h):
    return (lng - BBOX['lng0']) / (BBOX['lng1'] - BBOX['lng0']) * w, (BBOX['lat1'] - lat) / (BBOX['lat1'] - BBOX['lat0']) * h

def draw_poly(draw, g, w, h, fill, hole_fill=0):
    draw.polygon([l2p(c[0], c[1], w, h) for c in g.exterior.coords], fill=fill)
    for hole in g.interiors:
        draw.polygon([l2p(c[0], c[1], w, h) for c in hole.coords], fill=hole_fill)

def geoms(g):
    return list(g.geoms) if hasattr(g, 'geoms') else [g]

def rings_of(geom):
    out = []
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    for poly in polys:
        for ring in poly:
            out.append(ring)
    return out

def simplify(ring, tol=0.0025):
    pts = np.asarray(ring, dtype=np.float64)
    if len(pts) < 4:
        return [list(p) for p in ring]
    keep = np.zeros(len(pts), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1: continue
        seg = pts[b] - pts[a]; ln = math.hypot(*seg)
        rel = pts[a + 1:b] - pts[a]
        dist = np.hypot(*(rel.T)) if ln == 0 else np.abs(rel[:, 0] * seg[1] - rel[:, 1] * seg[0]) / ln
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[a + 1 + k] = True
            stack.append((a, a + 1 + k)); stack.append((a + 1 + k, b))
    return [[round(p[0], 5), round(p[1], 5)] for p in pts[keep]]

# ---------------------------------------------------------------- 行政边界（WGS84）
outline = load_json('data', 'geo', 'boundary_wgs84.json')
prov_geom = outline['province']['geometry']
prov = shape(prov_geom)
if not prov.is_valid: prov = prov.buffer(0)
prefs = [{'name': c['name'], 'geom': c['geometry'], 'polys': [shape(c['geometry'])]} for c in outline['cities']]
if len(prefs) != 14: sys.exit('地市数量应为 14，实际 %d' % len(prefs))
print('省域面积(km2)', round(prov.area * KM_LNG * KM_LAT, 1), '| 地市', len(prefs), '| 洞', sum(len(g.interiors) for g in geoms(prov) if g.geom_type == 'Polygon'))

# ---------------------------------------------------------------- 高程
meta = json.load(open(os.path.join(DEM, 'tiles.json'), encoding='utf-8'))
Z = meta['zoom']; tx0, tx1 = meta['xRange']; ty0, ty1 = meta['yRange']
MWID, MHEI = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
mosaic = np.full((MHEI, MWID), 0.0, np.float32)
nt = 0
for t in meta['tiles']:
    fp = os.path.join(ROOT, t['file']) if os.path.exists(os.path.join(ROOT, t['file'])) else os.path.join(DEM, os.path.basename(t['file']))
    if not os.path.exists(fp): sys.exit('DEM 瓦片缺失：' + t['file'])
    a = np.asarray(Image.open(fp).convert('RGB'), dtype=np.float32)
    mosaic[(t['y'] - ty0) * 256:(t['y'] - ty0 + 1) * 256, (t['x'] - tx0) * 256:(t['x'] - tx0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    nt += 1
n = 2 ** Z
print('高程拼图', mosaic.shape, 'min/max', float(mosaic.min()), float(mosaic.max()), '| 瓦片', nt, 'z', Z)

def lng_to_px(lng): return (np.asarray(lng, dtype=np.float64) + 180.0) / 360.0 * n * 256 - tx0 * 256
def lat_to_py(lat):
    rad = np.radians(np.asarray(lat, dtype=np.float64))
    return (1 - np.log(np.tan(rad) + 1 / np.cos(rad)) / np.pi) / 2 * n * 256 - ty0 * 256

def sample_dem(lngs, lats):
    px, py = lng_to_px(lngs), lat_to_py(lats)
    coords = np.array([np.repeat(py[:, None], len(px), 1), np.repeat(px[None, :], len(py), 0)])
    return ndimage.map_coordinates(mosaic, coords, order=1, mode='nearest')

def sample_dem_pairs(lngs, lats):
    px, py = lng_to_px(lngs), lat_to_py(lats)
    return ndimage.map_coordinates(mosaic, np.array([py, px]), order=1, mode='nearest')

tlng = BBOX['lng0'] + (np.arange(TW) + 0.5) * (BBOX['lng1'] - BBOX['lng0']) / TW
tlat = BBOX['lat1'] - (np.arange(TH) + 0.5) * (BBOX['lat1'] - BBOX['lat0']) / TH
dem_tex = sample_dem(tlng, tlat).astype(np.float32)
gx = np.arange(BBOX['lng0'], BBOX['lng1'] + 1e-9, STEP)
gy = np.arange(BBOX['lat0'], BBOX['lat1'] + 1e-9, STEP)

# ---------------------------------------------------------------- OSM 水系（面，已裁剪至广西）
wp = json.load(open(os.path.join(GEO, 'osm', 'water_polygons_kept.json'), encoding='utf-8'))
reach = prov.buffer(0.003)
lake_raw, river_raw = [], []
for it in wp.get('lakes', []):
    try:
        g = shape(it['geometry'])
        if not g.is_valid: g = g.buffer(0)
        if not g.is_empty: lake_raw.append(g)
    except Exception: pass
for it in wp.get('rivers_poly', []):
    try:
        g = shape(it['geometry'])
        if not g.is_valid: g = g.buffer(0)
        if not g.is_empty: river_raw.append(g)
    except Exception: pass
lake_u = unary_union(lake_raw).intersection(reach).buffer(0)
river_u = unary_union(river_raw).intersection(reach).buffer(0)
lake_parts = [p for p in geoms(lake_u) if p.geom_type == 'Polygon' and p.area * KM_LNG * KM_LAT >= 0.3]
river_parts = [p for p in geoms(river_u) if p.geom_type == 'Polygon' and p.area * KM_LNG * KM_LAT >= 0.05]
all_polys = lake_parts + river_parts
print('湖库 ≥0.3km²', len(lake_parts), '| 河面多边形', len(river_parts))

# ---------------------------------------------------------------- OSM 水系（线，按名称已合并）
rivers = []
for f in osm('waterway'):
    nm = f.get('name')
    if not nm: continue
    gm = f.get('geometry') or {}
    raw_lines = [gm.get('coordinates')] if gm.get('type') == 'LineString' else (gm.get('coordinates') or [])
    parts = []
    for rc in raw_lines:
        try:
            ls = LineString(rc).intersection(reach)
        except Exception:
            continue
        for g in geoms(ls):
            if g.geom_type == 'LineString' and g.length * KM_LAT >= 2.5:
                parts.append(g)
    if not parts: continue
    length = sum(g.length for g in parts) * ((KM_LNG + KM_LAT) / 2)
    if length >= 12: rivers.append({'name': nm, 'parts': parts, 'len': length})
rivers.sort(key=lambda r: -r['len'])
print('河道 ≥12km', len(rivers), '| 最长', [(r['name'], round(r['len'])) for r in rivers[:12]])

# ---------------------------------------------------------------- 水体命名
lake_tree, river_tree = STRtree(lake_parts), STRtree(river_parts)
lake_area_name = collections.defaultdict(list)
for f in osm('water_name'):
    nm = f.get('name'); lng, lat = f.get('lng'), f.get('lat')
    if not nm or lng is None or lat is None: continue
    pt = Point(lng, lat)
    if not prov.buffer(0.01).contains(pt): continue
    area = 0.0
    for i in lake_tree.query(pt.buffer(0.0015), predicate='intersects'):
        if lake_parts[int(i)].intersects(pt.buffer(0.0015)):
            area = max(area, lake_parts[int(i)].area * KM_LNG * KM_LAT)
    lake_area_name[nm].append((area, lng, lat))
river_name = collections.defaultdict(collections.Counter)
for r in rivers:
    for g in r['parts']:
        cnt = max(2, int(g.length / 0.03))
        for k in range(cnt + 1):
            try: p = g.interpolate(k / cnt, normalized=True)
            except Exception: continue
            for i in river_tree.query(p, predicate='within'):
                river_name[int(i)][r['name']] += 1

# ---------------------------------------------------------------- 高程修整：水面压平到岸线水位
id_img = Image.new('I', (TW, TH), 0)
idr = ImageDraw.Draw(id_img)
levels = [0.0]
for i, p in enumerate(all_polys):
    draw_poly(idr, p, TW, TH, i + 1)
    ring = p.exterior
    cnt = max(8, int(ring.length / 0.004))
    shore = [ring.interpolate(k / cnt, normalized=True) for k in range(cnt)]
    lv = float(np.median(sample_dem_pairs([q.x for q in shore], [q.y for q in shore])))
    levels.append(max(0.0, lv))
ids = np.asarray(id_img)
inside = ids > 0
level_tex = np.asarray(levels, np.float32)[ids]
dem_cond = dem_tex.copy()
dem_cond[inside] = level_tex[inside]
blur = ndimage.gaussian_filter(dem_cond, 1.5)
band = ndimage.binary_dilation(inside, iterations=3) & ~ndimage.binary_erosion(inside, iterations=4)
dem_cond[band] = blur[band]
dem_cond = np.clip(dem_cond, 0, None)
print('raw dem_tex min/max', float(dem_tex.min()), float(dem_tex.max()), '| clamped dem_cond min/max', float(dem_cond.min()), float(dem_cond.max()))

fx = (gx - BBOX['lng0']) / (BBOX['lng1'] - BBOX['lng0']) * TW - 0.5
fy = (BBOX['lat1'] - gy) / (BBOX['lat1'] - BBOX['lat0']) * TH - 0.5
gcoords = np.array([np.repeat(fy[:, None], len(fx), 1), np.repeat(fx[None, :], len(fy), 0)])
dem_grid = ndimage.gaussian_filter(ndimage.map_coordinates(dem_cond, gcoords, order=1, mode='nearest'), 0.9)
wet = ndimage.map_coordinates(inside.astype(np.float32), gcoords, order=0, mode='nearest') > 0.5
dem_grid = np.where(wet, ndimage.map_coordinates(level_tex, gcoords, order=0, mode='nearest'), dem_grid)
dem_grid = np.clip(dem_grid, 0, 32767)
hmax = float(dem_grid.max())
print('网格', dem_grid.shape, '最高', round(hmax, 1), 'm')

# ---------------------------------------------------------------- 分层设色（广西青绿喀斯特 → 高原暖褐）
def ramp(v, stops):
    xs = np.array([s[0] for s in stops], dtype=np.float64)
    out = np.zeros(v.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(v, xs, [s[1][c] for s in stops])
    return out

stops = [
    (0, (24, 84, 94)), (20, (32, 104, 106)), (60, (42, 122, 108)), (140, (64, 140, 104)),
    (300, (96, 154, 100)), (600, (136, 158, 98)), (1000, (178, 164, 110)),
    (1500, (214, 188, 138)), (ELEV_MAX, (244, 226, 190))
]
elev_scale = ELEV_MAX / hmax
stops = [(e * elev_scale, c) for e, c in stops]
dem_s = ndimage.gaussian_filter(dem_cond, 1.0)
rgb = ramp(np.clip(dem_s, 0, hmax), stops)

idx_img = Image.new('L', (TW, TH), 0)
for i, p in enumerate(prefs):
    for g in p['polys']:
        for poly in geoms(g):
            if poly.geom_type == 'Polygon': draw_poly(ImageDraw.Draw(idx_img), poly, TW, TH, i + 1)
rng = np.random.default_rng(7)
mul = np.ones((len(prefs) + 1, 3), np.float32)
for i in range(len(prefs)):
    mul[i + 1] = np.array([1.0 + rng.uniform(-0.03, 0.03), 1.0 + rng.uniform(-0.025, 0.025), 1.0 + rng.uniform(-0.035, 0.035)])
rgb = np.clip(rgb * mul[np.asarray(idx_img)], 0, 255).astype(np.uint8)
Image.fromarray(rgb).save(os.path.join(BUILD, 'terrain.jpg'), quality=86, optimize=True)

# ---------------------------------------------------------------- 蒙版：R=省域，G=水面
SS = 2
wm = Image.new('L', (TW * SS, TH * SS), 0)
for p in all_polys:
    draw_poly(ImageDraw.Draw(wm), p, TW * SS, TH * SS, 255)
pm = Image.new('L', (TW * SS, TH * SS), 0)
for g in geoms(prov):
    if g.geom_type == 'Polygon': draw_poly(ImageDraw.Draw(pm), g, TW * SS, TH * SS, 255)
water_tex = np.asarray(wm.resize((TW, TH), Image.BILINEAR), np.float32) / 255.0
prov_tex = np.asarray(pm.resize((TW, TH), Image.BILINEAR), np.float32) / 255.0
water_tex = water_tex * np.clip(ndimage.gaussian_filter(prov_tex, 1.2), 0, 1)
mask = np.zeros((TH, TW, 3), np.uint8)
mask[..., 0] = np.clip(prov_tex * 255, 0, 255).astype(np.uint8)
mask[..., 1] = np.clip(water_tex * 255, 0, 255).astype(np.uint8)
Image.fromarray(mask, 'RGB').save(os.path.join(BUILD, 'mask.png'), optimize=True)

def resize_f(a, w, h):
    return np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize((w, h), Image.BILINEAR), np.float32)

def normals(d, ex):
    k = (RELIEF / hmax) * ex
    ux = (BBOX['lng1'] - BBOX['lng0']) * COS * SCALE / d.shape[1]
    uz = (BBOX['lat1'] - BBOX['lat0']) * SCALE / d.shape[0]
    dydx = np.gradient(d, axis=1) * k / ux
    dydz = np.gradient(d, axis=0) * k / uz
    nrm = np.sqrt(dydx ** 2 + 1.0 + dydz ** 2)
    return -dydx / nrm, -dydz / nrm, nrm

dem_n = ndimage.gaussian_filter(resize_f(dem_cond, NW, NH), 0.8)
nx_, nz_, _ = normals(dem_n, 1.0)
water_n = resize_f(water_tex, NW, NH)[..., None]
nx_, nz_ = nx_ * (1.0 - water_n[:, :, 0]), nz_ * (1.0 - water_n[:, :, 0])
bx, bz, bn = normals(ndimage.gaussian_filter(dem_n, 5.0), 1.6)
shade = 0.5 + 0.5 * (bx * LIGHT[0] - bz * LIGHT[1] + 1.0 / bn * LIGHT[2])
shade = np.clip(0.70 + 0.40 * np.clip(shade, 0, 1), 0.70, 1.10)
normal = np.zeros((NH, NW, 3), np.uint8)
normal[..., 0] = np.clip((nx_ * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)
normal[..., 1] = np.clip((nz_ * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)
normal[..., 2] = np.clip((shade - 0.70) / 0.40 * 255, 0, 255).astype(np.uint8)
Image.fromarray(normal, 'RGB').save(os.path.join(BUILD, 'normal.jpg'), quality=84, subsampling=0, optimize=True)

# ---------------------------------------------------------------- 矢量导出
province_rings = [simplify(r) for r in rings_of(prov_geom)]
pref_out = [{'name': p['name'], 'rings': [simplify(r, 0.003) for r in rings_of(p['geom'])]} for p in prefs]

def river_tier(length):
    return 1 if length >= 250 else (2 if length >= 120 else 3)

river_out = []
for r in rivers[:160]:
    if r['len'] < 12: continue
    river_out.append({'name': r['name'], 'tier': river_tier(r['len']), 'len': round(r['len']),
                      'lines': [[[round(c[0], 5), round(c[1], 5)] for c in g.simplify(0.001).coords] for g in r['parts']]})
river_labels = []
t2_kept = 0
for r in rivers:
    t = river_tier(r['len'])
    if t == 2:
        if t2_kept >= 8: continue
        t2_kept += 1
    elif t != 1: continue
    g = max(r['parts'], key=lambda q: q.length)
    a, b, m = g.interpolate(0.46, normalized=True), g.interpolate(0.54, normalized=True), g.interpolate(0.5, normalized=True)
    river_labels.append({'text': r['name'], 'tier': t, 'lng': round(m.x, 5), 'lat': round(m.y, 5), 'a': [round(a.x, 5), round(a.y, 5)], 'b': [round(b.x, 5), round(b.y, 5)]})
print('河名标注', [l['text'] for l in river_labels])

named_lakes, seen_lake_names = [], set()
for nm, rows in lake_area_name.items():
    area, lng, lat = max(rows, key=lambda x: x[0])
    if nm in seen_lake_names: continue
    seen_lake_names.add(nm)
    named_lakes.append({'name': nm, 'lng': round(lng, 5), 'lat': round(lat, 5), 'area': round(area, 1)})
named_lakes.sort(key=lambda l: -l['area'])
wide_river_lakes = []
for i, p in enumerate(river_parts):
    nm = river_name[i].most_common(1)[0][0] if river_name[i] else ''
    if p.area * KM_LNG * KM_LAT >= 20 and nm and nm not in seen_lake_names:
        c = p.representative_point()
        if prov.contains(c):
            wide_river_lakes.append({'name': nm, 'lng': round(c.x, 5), 'lat': round(c.y, 5), 'area': round(p.area * KM_LNG * KM_LAT)})
            seen_lake_names.add(nm)
wide_river_lakes.sort(key=lambda l: -l['area'])
lake_out = named_lakes[:18] + wide_river_lakes[:8]
print('湖名', [(l['name'], l['area']) for l in lake_out])

# 山峰：OSM 有名高程点按海拔排序，彼此至少相距 12 km，最多 16 座
near_prov = prov.buffer(0.02)
seen, cands = set(), []
for f in osm('mountain_peak'):
    nm, ele = f.get('name'), f.get('ele')
    lng, lat = f.get('lng'), f.get('lat')
    if not nm or ele is None or lng is None or lat is None: continue
    try: ele = float(ele)
    except (TypeError, ValueError): continue
    key = (nm, round(lng, 4), round(lat, 4))
    if key in seen or not near_prov.contains(Point(lng, lat)): continue
    seen.add(key); cands.append((ele, nm, lng, lat))
cands.sort(reverse=True)
peaks = []
for ele, nm, lng, lat in cands:
    if len(peaks) >= 16: break
    if ele < 1000: break
    if all(math.hypot((lng - q['lng']) * KM_LNG, (lat - q['lat']) * KM_LAT) >= 12.0 for q in peaks):
        peaks.append({'name': nm, 'ele': int(round(ele)), 'lng': round(lng, 5), 'lat': round(lat, 5)})
print('山峰', [(p['name'], p['ele']) for p in peaks])

# 城市：地级驻地取 OSM place（class city），县级取 class city 的县/县级市
PREF_SEATS = ['南宁', '柳州', '桂林', '梧州', '北海', '防城港', '钦州', '贵港', '玉林', '百色', '贺州', '河池', '来宾', '崇左']
places = collections.defaultdict(list)
for feature in osm('place'):
    nm = feature.get('name')
    if nm: places[nm].append((feature.get('class'), feature.get('lng'), feature.get('lat'), feature.get('rank', 99)))
cities = []
pref_names = set()
for nm in PREF_SEATS:
    rows = [x for x in places.get(nm + '市', []) + places.get(nm, []) if x[0] == 'city' and prov.contains(Point(x[1], x[2]))]
    if not rows: sys.exit('OSM place 缺少地级驻地：' + nm)
    cities.append({'name': nm, 'lng': round(rows[0][1], 5), 'lat': round(rows[0][2], 5), 'level': 1})
    pref_names.update([nm, nm + '市'])
county_seen = set()
for nm, rows in places.items():
    if nm in pref_names or nm in county_seen: continue
    if not (nm.endswith('县') or nm.endswith('市')): continue
    ok = [x for x in rows if x[0] == 'city' and prov.contains(Point(x[1], x[2]))]
    if not ok: continue
    county_seen.add(nm)
    cities.append({'name': nm.replace('县', '').replace('市', ''), 'lng': round(ok[0][1], 5), 'lat': round(ok[0][2], 5), 'level': 2})
    if sum(1 for c in cities if c['level'] == 2) >= 40: break
print('城市', len(cities), '| 县级', sum(1 for c in cities if c['level'] == 2))

# ---------------------------------------------------------------- 站点与照片
doc = load_json('data', 'attractions.json')
ATTRACTIONS = doc['attractions']
TOUR_ORDER = doc['order']
TIER_META = doc['tiers']
if not isinstance(ATTRACTIONS, list) or len(ATTRACTIONS) != EXPECTED_STATIONS: sys.exit('attractions.json 必须定义 20 站')
ids = [a['id'] for a in ATTRACTIONS]
if len(set(ids)) != EXPECTED_STATIONS or set(TOUR_ORDER) != set(ids) or len(TOUR_ORDER) != EXPECTED_STATIONS: sys.exit('20 站 id 或 order 不完整/有重复')
selected = load_json('photos', 'selected.json')
sel = selected.get('selected', selected) if isinstance(selected, dict) else {}
LICENSE_WARN = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
attractions = []
for a in ATTRACTIONS:
    if a.get('lat') is None or a.get('lng') is None: sys.exit('站点缺少坐标：' + a['id'])
    lat, lng = float(a['lat']), float(a['lng'])
    if not (BBOX['lat0'] <= lat <= BBOX['lat1'] and BBOX['lng0'] <= lng <= BBOX['lng1']): sys.exit('站点坐标超出广西 BBOX：' + a['id'])
    if not prov.buffer(0.01).contains(Point(lng, lat)): sys.exit('站点坐标不在广西省域内：' + a['id'])
    srow = sel.get(a['id'])
    if not isinstance(srow, dict): sys.exit('photos/selected.json 缺站：' + a['id'])
    rel = srow.get('file', '')
    if not rel or os.path.basename(rel) != a['id'] + '.jpg' or not rel.startswith('photos/final/'): sys.exit('照片路径不合法：' + a['id'] + ' -> ' + rel)
    src = os.path.join(ROOT, rel)
    if not os.path.isfile(src): sys.exit('照片文件缺失：' + src)
    aph = dict(a.get('photo') or {})
    for k in ('artist', 'license', 'page'):
        if not str(aph.get(k, '')).strip(): sys.exit('照片元数据缺 %s：%s' % (k, a['id']))
    unconfirmed = (aph.get('licenseStatus') == 'unconfirmed') or (aph.get('usageConfirmed') is False) or bool(aph.get('licenseUnconfirmed'))
    if unconfirmed:
        if not str(aph.get('licenseWarning', '')).strip(): sys.exit('未确认许可站缺少 licenseWarning：' + a['id'])
    elif aph.get('checked') is not True:
        sys.exit('已确认许可站未完成核验 checked:true：' + a['id'])
    im = Image.open(src).convert('RGB'); w, h = im.size
    if w < 400 or h < 400: sys.exit('照片长宽均需不低于400px：' + a['id'])
    note = aph.get('visualNote') or aph.get('note') or ''
    if w / h > 2.0:
        nw = int(h * 16 / 10); left = max(0, (w - nw) // 2)
        im = im.crop((left, 0, left + nw, h)); w, h = im.size
        note = (note + '；超宽全景已居中裁切为16:10').strip('；')
    if max(w, h) > 900:
        s = 900 / max(w, h); im = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
    out = os.path.join(BUILD, 'photos', a['id'] + '.jpg')
    im.save(out, quality=78, optimize=True)
    photo = {
        'file': 'photos/' + a['id'] + '.jpg', 'w': im.size[0], 'h': im.size[1],
        'title': aph.get('title', ''), 'artist': aph.get('artist', ''), 'license': aph.get('license', ''),
        'licenseUrl': aph.get('licenseUrl', ''), 'licenseStatus': aph.get('licenseStatus', 'confirmed-open' if not unconfirmed else 'unconfirmed'),
        'usageConfirmed': (not unconfirmed), 'licenseWarning': aph.get('licenseWarning', '') if unconfirmed else '',
        'licenseUnconfirmed': bool(unconfirmed), 'page': aph.get('page', ''), 'originalUrl': aph.get('originalUrl', ''),
        'desc': aph.get('visualDescription', '') or aph.get('desc', ''), 'note': note,
        'checked': bool(aph.get('checked')) and not unconfirmed,
        'checkedScope': aph.get('checkedScope', ''), 'visualVerdict': aph.get('visualVerdict', ''),
        'sourceFile': rel, 'sha256': srow.get('sha256', '')
    }
    if unconfirmed and photo['licenseWarning'] != LICENSE_WARN: photo['licenseWarning'] = LICENSE_WARN
    practical = dict(a.get('practical') or {})
    for k in ('ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'):
        if not str(practical.get(k, '')).strip(): sys.exit('站点 %s 缺实用字段 %s' % (a['id'], k))
    attractions.append({
        'id': a['id'], 'name': a['name'], 'tier': a['tier'], 'city': a['city'], 'county': a.get('county', ''),
        'lat': lat, 'lng': lng, 'objectKind': a['objectKind'], 'coordSource': a['coordSource'], 'coordNotes': a['coordNotes'],
        'coordAccuracy': a.get('coordAccuracy', ''), 'booking': practical['booking'], 'level': a.get('level', ''),
        'summary': a['summary'], 'highlights': a['highlights'], 'tips': a['tips'], 'practical': practical,
        'sources': a.get('sources', []), 'photo': photo
    })
print('站点', len(attractions), '| 未确认许可', [a['id'] for a in attractions if a['photo']['licenseUnconfirmed']])

# ---------------------------------------------------------------- 底图预览（不打包）
try: FONT = lambda sz: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', sz)
except OSError: FONT = lambda sz: ImageFont.load_default()
pv = rgb.astype(np.float32) * resize_f(shade, TW, TH)[..., None]
wm_f, pm_f = water_tex[..., None], prov_tex[..., None]
pv = pv * (1 - wm_f) + np.array([46, 132, 170], np.float32) * wm_f
pv = pv * pm_f + np.array([16, 28, 40], np.float32) * (1 - pm_f)
pim = Image.fromarray(np.clip(pv, 0, 255).astype(np.uint8))
pd_ = ImageDraw.Draw(pim)
for p in pref_out:
    for ring in p['rings']: pd_.line([l2p(q[0], q[1], TW, TH) for q in ring], fill=(200, 232, 240), width=2)
for r in river_out:
    for line in r['lines']: pd_.line([l2p(q[0], q[1], TW, TH) for q in line], fill=(84, 196, 236), width={1: 5, 2: 3, 3: 2}[r['tier']])
for ring in province_rings: pd_.line([l2p(q[0], q[1], TW, TH) for q in ring], fill=(245, 252, 255), width=6)
for c in cities:
    x, y = l2p(c['lng'], c['lat'], TW, TH); r1 = 6 if c['level'] == 1 else 4
    pd_.ellipse([x - r1, y - r1, x + r1, y + r1], fill=(255, 220, 120) if c['level'] == 1 else (200, 200, 200))
    pd_.text((x + 9, y - 12), c['name'], fill=(255, 235, 170) if c['level'] == 1 else (215, 225, 230), font=FONT(22 if c['level'] == 1 else 17))
for p in peaks:
    x, y = l2p(p['lng'], p['lat'], TW, TH)
    pd_.polygon([(x, y - 12), (x - 10, y + 7), (x + 10, y + 7)], fill=(255, 255, 255))
    pd_.text((x + 13, y - 10), f"{p['name']} {p['ele']}", fill=(255, 255, 255), font=FONT(18))
for l in lake_out[:20]:
    x, y = l2p(l['lng'], l['lat'], TW, TH); pd_.text((x, y), l['name'], fill=(200, 236, 255), font=FONT(18))
for l in river_labels:
    x, y = l2p(l['lng'], l['lat'], TW, TH); pd_.text((x, y), l['text'], fill=(150, 222, 250), font=FONT(18))
for a in attractions:
    x, y = l2p(a['lng'], a['lat'], TW, TH)
    pd_.ellipse([x - 8, y - 8, x + 8, y + 8], outline=(255, 194, 75), width=3)
    pd_.text((x + 11, y + 2), a['name'], fill=(255, 255, 255), font=FONT(19))
pim.resize((1100, int(1100 * TH / TW)), Image.LANCZOS).save(os.path.join(BUILD, 'preview_basemap.jpg'), quality=88)

# ---------------------------------------------------------------- 输出
h16 = dem_grid.astype(np.int16)
data = {
    'bbox': BBOX,
    'grid': {'nx': int(len(gx)), 'ny': int(len(gy)), 'step': STEP, 'lng0': BBOX['lng0'], 'lat0': BBOX['lat0'], 'hmax': hmax, 'heights': base64.b64encode(h16.tobytes()).decode('ascii')},
    'relief': RELIEF,
    'province': province_rings,
    'prefectures': pref_out,
    'rivers': river_out,
    'riverLabels': river_labels,
    'lakes': lake_out,
    'peaks': peaks,
    'cities': cities,
    'attractions': attractions,
    'order': TOUR_ORDER,
    'tiers': TIER_META,
    'credits': {
        'boundary': '高德地图 DataV.GeoAtlas 广西行政边界（450000 / 450000_full / 14 个地市 _full，GCJ-02 原文保留，已迭代转换为 WGS84）',
        'dem': 'Mapzen Terrarium（AWS Open Data，z9，x404–415 / y216–225，共 120 瓦片）；地形起伏为夸张示意',
        'water': '© OpenStreetMap 贡献者（ODbL）；由 OpenFreeMap planet 版本化 z10 矢量瓦片（437 张）按真实瓦片坐标解码并裁剪至广西',
        'coordinates': '站点代表点来自 OpenStreetMap 矢量瓦片 / OSM Nominatim / 中文维基条目坐标（WGS84，逐站记录 coordSource）；行政边界由 GCJ-02 迭代转换为 WGS84',
        'photo': '真实实拍（Wikimedia Commons 等来源页逐张记录作者、许可与本地 sha256）；checked 仅表示画面/地点/元数据核验，不等于分发授权；未确认开放许可的站点已在图注与目录单独警示'
    }
}
json.dump(data, open(os.path.join(BUILD, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for fn in ('terrain.jpg', 'normal.jpg', 'mask.png', 'data.json', 'preview_basemap.jpg'):
    print(fn, os.path.getsize(os.path.join(BUILD, fn)) // 1024, 'KB')
print('河流', len(river_out), '河名', len(river_labels), '湖名', len(lake_out), '山峰', len(peaks), '城市', len(cities))
if len(attractions) != EXPECTED_STATIONS or any(not a['photo'] for a in attractions): sys.exit('必须输出 20 站且每站有照片')
