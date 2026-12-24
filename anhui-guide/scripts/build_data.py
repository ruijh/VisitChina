# -*- coding: utf-8 -*-
"""安徽 3D 旅游导览地图 —— 数据构建
输入仅限项目自身 data/geo/*、data/dem/*、research/stations.json、photos/selected.json 和 photos/final/*。
输出: build/{data.json, terrain.jpg, normal.jpg, mask.png, preview_basemap.jpg, photos/<id>.jpg}
坐标统一输出 WGS84；DataV 行政边界已由 scripts/process_boundary.py 转 WGS84；OSM 图层来自 OpenFreeMap z10。
"""
import base64, collections, json, math, os, sys
import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
GEO = os.path.join(DATA, 'geo')
DEM = os.path.join(DATA, 'dem')
RESEARCH = os.path.join(ROOT, 'research')
PHOTOS = os.path.join(ROOT, 'photos')
BUILD = os.path.join(ROOT, 'build')
EXPECTED_STATIONS = 20
os.makedirs(os.path.join(BUILD, 'photos'), exist_ok=True)

def load_json(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8-sig') as f:
        return json.load(f)

def osm(name):
    fp = os.path.join(GEO, 'osm_' + name + '.json')
    return json.load(open(fp, encoding='utf-8'))['features']

BBOX = dict(lng0=114.80, lng1=119.75, lat0=29.30, lat1=34.75)
STEP = 1.0 / 60.0
TW = 2048
TH = int(round(TW * (BBOX['lat1'] - BBOX['lat0']) / (BBOX['lng1'] - BBOX['lng0'])))
NW = 1280
NH = int(round(NW * (BBOX['lat1'] - BBOX['lat0']) / (BBOX['lng1'] - BBOX['lng0'])))
CENTER_LAT, SCALE = 32.0, 18.0
RELIEF = 9.5
COS = math.cos(math.radians(CENTER_LAT))
KM_LNG = 111.32 * COS
KM_LAT = 110.574
ELEV_MAX = 1865.0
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

# ---------------------------------------------------------------- 行政边界（WGS84，已转换）
outline = load_json('data', 'geo', 'anhui_outline_wgs84.json')
fullj = load_json('data', 'geo', 'anhui_full_wgs84.json')
prov_geom = outline['features'][0]['geometry']
prov = shape_ok = shapely.geometry.shape(prov_geom)
if not prov.is_valid: prov = prov.buffer(0)
prefs = [{'name': f['properties'].get('name', ''), 'geom': f['geometry'], 'polys': [shapely.geometry.shape(f['geometry'])]} for f in fullj['features']]
print('省域面积(km2)', round(prov.area * KM_LNG * KM_LAT, 1), '| 地市', len(prefs), '| 洞', len(prov.interiors))

# ---------------------------------------------------------------- 高程
meta = json.load(open(os.path.join(DEM, 'tiles.json'), encoding='utf-8'))
Z, tx0, tx1, ty0, ty1 = meta['zoom'], meta['x0'], meta['x1'], meta['y0'], meta['y1']
MWID, MHEI = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
mosaic = np.zeros((MHEI, MWID), np.float32)
for t in meta['tiles']:
    a = np.asarray(Image.open(os.path.join(DEM, t['file'])).convert('RGB'), dtype=np.float32)
    mosaic[(t['y'] - ty0) * 256:(t['y'] - ty0 + 1) * 256, (t['x'] - tx0) * 256:(t['x'] - tx0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
n = 2 ** Z
print('高程拼图', mosaic.shape, 'min/max', float(mosaic.min()), float(mosaic.max()), '| 瓦片', len(meta['tiles']), 'z', Z)

def lng_to_px(lng): return (np.asarray(lng) + 180.0) / 360.0 * n * 256 - tx0 * 256
def lat_to_py(lat):
    rad = np.radians(np.asarray(lat))
    return (1 - np.log(np.tan(rad) + 1 / np.cos(rad)) / np.pi) / 2 * n * 256 - ty0 * 256

def sample_dem(lngs, lats):
    px, py = lng_to_px(lngs), lat_to_py(lats)
    coords = np.array([np.repeat(py[:, None], len(px), 1), np.repeat(px[None, :], len(py), 0)])
    return ndimage.map_coordinates(mosaic, coords, order=1, mode='nearest')

tlng = BBOX['lng0'] + (np.arange(TW) + 0.5) * (BBOX['lng1'] - BBOX['lng0']) / TW
tlat = BBOX['lat1'] - (np.arange(TH) + 0.5) * (BBOX['lat1'] - BBOX['lat0']) / TH
dem_tex = sample_dem(tlng, tlat).astype(np.float32)
gx = np.arange(BBOX['lng0'], BBOX['lng1'] + 1e-9, STEP)
gy = np.arange(BBOX['lat0'], BBOX['lat1'] + 1e-9, STEP)

# ---------------------------------------------------------------- OSM 水系（面）
reach = prov.buffer(0.003)
lake_raw, river_raw = [], []
for f in osm('water'):
    if f['type'] != 3 or not f['rings']: continue
    cls = f['props'].get('class')
    if cls == 'dock': continue
    try:
        g = Polygon(f['rings'][0], f['rings'][1:])
        if not g.is_valid: g = g.buffer(0)
        if g.is_empty: continue
    except Exception:
        continue
    (river_raw if cls == 'river' else lake_raw).append(g)
lake_u = shapely.union_all(lake_raw, grid_size=1e-6).intersection(reach).buffer(0)
river_u = shapely.union_all(river_raw, grid_size=1e-6).intersection(reach).buffer(0)
lake_parts = [p for p in geoms(lake_u) if p.geom_type == 'Polygon' and p.area * KM_LNG * KM_LAT >= 0.4]
river_parts = [p for p in geoms(river_u) if p.geom_type == 'Polygon' and p.area * KM_LNG * KM_LAT >= 0.03]
all_polys = lake_parts + river_parts
print('湖库 ≥0.4km²', len(lake_parts), '| 河面多边形', len(river_parts))

# ---------------------------------------------------------------- OSM 水系（线）：按名称合并、裁到省域
lines_by_name = collections.defaultdict(list)
for f in osm('waterway'):
    nm = f['props'].get('name')
    if not nm: continue
    for r in f['rings']:
        try:
            ls = LineString(r)
            if ls.length > 0: lines_by_name[nm].append(ls)
        except Exception:
            pass
rivers = []
for nm, ls in lines_by_name.items():
    try:
        merged = linemerge(unary_union(ls)).intersection(prov.buffer(0.004))
    except Exception:
        continue
    parts = [g for g in geoms(merged) if g.geom_type == 'LineString' and g.length * KM_LAT >= 2.5]
    length = sum(g.length for g in parts) * ((KM_LNG + KM_LAT) / 2)
    if length >= 12:
        rivers.append({'name': nm, 'parts': parts, 'len': length})
rivers.sort(key=lambda r: -r['len'])
print('河道 ≥12km', len(rivers), '| 最长', [(r['name'], round(r['len'])) for r in rivers[:12]])

# ---------------------------------------------------------------- 水体命名
lake_tree, river_tree = STRtree(lake_parts), STRtree(river_parts)
lake_name = collections.defaultdict(collections.Counter)
for f in osm('water_name'):
    nm = f['props'].get('name'); r = f['rings'][0] if f['rings'] else None
    if not nm or not r: continue
    try:
        pt = LineString(r).interpolate(0.5, normalized=True) if (f['type'] == 2 and len(r) >= 2) else Point(r[0])
    except Exception:
        continue
    for i in lake_tree.query(pt.buffer(0.0015), predicate='intersects'):
        if lake_parts[int(i)].intersects(pt.buffer(0.0015)):
            lake_name[int(i)][nm] += 1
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
    lv = float(np.median(sample_dem([q.x for q in shore], [q.y for q in shore])))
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

# ---------------------------------------------------------------- 分层设色
def ramp(v, stops):
    xs = np.array([s[0] for s in stops], dtype=np.float64)
    out = np.zeros(v.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(v, xs, [s[1][c] for s in stops])
    return out

stops = [
    (0, (34, 96, 92)), (25, (40, 114, 104)), (80, (48, 130, 106)), (180, (66, 144, 104)),
    (360, (98, 154, 102)), (650, (136, 154, 100)), (1000, (174, 158, 110)), (1400, (208, 180, 134)), (ELEV_MAX, (240, 220, 186))
]
elev_scale = ELEV_MAX / hmax
stops = [(e * elev_scale, c) for e, c in stops]
dem_s = ndimage.gaussian_filter(dem_cond, 1.0)
rgb = ramp(np.clip(dem_s, 0, hmax), stops)

idx_img = Image.new('L', (TW, TH), 0)
for i, p in enumerate(prefs):
    for g in p['polys']:
        for poly in (geoms(g)):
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
RIVER_TIER = {
    1: ['长江', '淮河'],
    2: ['新安江', '青弋江', '水阳江', '秋浦河', '皖河', '丰乐河', '杭埠河', '滁河', '涡河', '沙颍河', '颍河', '淠河', '史河', '池河', '裕溪河', '漳河', '西淝河', '浍河', '沱河', '泉河', '练江', '洪河', '东淝河', '南淝河', '华阳河', '长河', '派河', '清流河']
}
tier_of = {nm: t for t, nms in RIVER_TIER.items() for nm in nms}
river_out = []
for r in rivers[:150]:
    if r['len'] < 15: continue
    river_out.append({'name': r['name'], 'tier': tier_of.get(r['name'], 3), 'len': round(r['len']),
                      'lines': [[[round(c[0], 5), round(c[1], 5)] for c in g.simplify(0.001).coords] for g in r['parts']]})
river_labels = []
for r in rivers:
    if r['name'] not in tier_of or tier_of[r['name']] == 3: continue
    g = max(r['parts'], key=lambda q: q.length)
    a, b, m = g.interpolate(0.46, normalized=True), g.interpolate(0.54, normalized=True), g.interpolate(0.5, normalized=True)
    river_labels.append({'text': r['name'], 'tier': tier_of[r['name']], 'lng': round(m.x, 5), 'lat': round(m.y, 5), 'a': [round(a.x, 5), round(a.y, 5)], 'b': [round(b.x, 5), round(b.y, 5)]})
print('河名标注', [l['text'] for l in river_labels])

lake_out = []
seen_lake_names = set()
for i, p in enumerate(lake_parts):
    area = p.area * KM_LNG * KM_LAT
    nm = lake_name[i].most_common(1)[0][0] if lake_name[i] else ''
    c = p.representative_point()
    if area >= 1.0 and nm and prov.contains(c) and nm not in seen_lake_names:
        lake_out.append({'name': nm, 'lng': round(c.x, 5), 'lat': round(c.y, 5), 'area': round(area)})
        seen_lake_names.add(nm)
for i, p in enumerate(river_parts):
    nm = river_name[i].most_common(1)[0][0] if river_name[i] else ''
    if p.area * KM_LNG * KM_LAT >= 25 and nm and nm not in seen_lake_names and nm not in tier_of:
        c = p.representative_point()
        if prov.contains(c):
            lake_out.append({'name': nm, 'lng': round(c.x, 5), 'lat': round(c.y, 5), 'area': round(p.area * KM_LNG * KM_LAT)})
            seen_lake_names.add(nm)
for f in osm('water_name'):
    nm = f['props'].get('name'); r = f['rings'][0] if f['rings'] else []
    if not nm or not r or nm in seen_lake_names: continue
    line = LineString(r) if len(r) > 1 else Point(r[0])
    m = line.interpolate(0.5, normalized=True) if len(r) > 1 else line
    if prov.contains(m):
        lake_out.append({'name': nm, 'lng': round(m.x, 5), 'lat': round(m.y, 5), 'area': 0, 'source': 'OSM water_name'})
        seen_lake_names.add(nm)
lake_out.sort(key=lambda l: -l['area'])
lake_out = lake_out[:28]
print('湖名', [(l['name'], l['area']) for l in lake_out])

# 山峰：优先名山（OSM 有同名高程点才输出），再用高程补位；彼此至少相距 12 km
FAMOUS = ['莲花峰', '光明顶', '天都峰', '清凉峰', '白马尖', '牯牛降', '天柱峰', '齐云山', '琅琊山', '敬亭山', '八公山', '明堂山', '九华山']
near_prov = prov.buffer(0.02)
seen, cands = set(), []
for f in osm('mountain_peak'):
    nm, ele, r = f['props'].get('name'), f['props'].get('ele'), f['rings'][0] if f['rings'] else None
    if not nm or ele is None or not r: continue
    try: ele = float(ele)
    except (TypeError, ValueError): continue
    key = (nm, round(r[0][0], 4), round(r[0][1], 4))
    if key in seen or not near_prov.contains(Point(r[0][0], r[0][1])): continue
    seen.add(key); cands.append((ele, nm, r[0][0], r[0][1]))
cands.sort(reverse=True)
peaks = []
for label in FAMOUS:
    rows = [c for c in cands if c[1] == label and c[0] >= 300]  # 过滤 OSM 同名低丘（如 158m 的『九华山』）
    if rows and all(math.hypot((rows[0][2] - q['lng']) * KM_LNG, (rows[0][3] - q['lat']) * KM_LAT) >= 8.0 for q in peaks):
        ele, _, lng, lat = rows[0]
        peaks.append({'name': label, 'ele': int(round(ele)), 'lng': round(lng, 5), 'lat': round(lat, 5)})
for ele, nm, lng, lat in cands:
    if len(peaks) >= 14: break
    if ele < 1000: break
    if all(math.hypot((lng - q['lng']) * KM_LNG, (lat - q['lat']) * KM_LAT) >= 14.0 for q in peaks):
        peaks.append({'name': nm, 'ele': int(round(ele)), 'lng': round(lng, 5), 'lat': round(lat, 5)})
print('山峰', [(p['name'], p['ele']) for p in peaks])

# 城市：地级驻地取 OSM place（class city），县级取县城/县级市
PREF_SEATS = ['合肥', '芜湖', '蚌埠', '淮南', '马鞍山', '淮北', '铜陵', '安庆', '黄山', '滁州', '阜阳', '宿州', '六安', '亳州', '池州', '宣城']
places = collections.defaultdict(list)
for feature in osm('place'):
    nm = feature['props'].get('name'); r = feature['rings'][0][0] if feature['rings'] and feature['rings'][0] else None
    if nm and r: places[nm].append((feature['props'].get('capital') or 0, feature['props'].get('class'), r[0], r[1]))
cities = []
for nm in PREF_SEATS:
    rows = [x for x in places.get(nm + '市', []) if x[1] == 'city' and prov.contains(Point(x[2], x[3]))]
    if not rows: sys.exit('OSM place 缺少地级驻地：' + nm)
    cities.append({'name': nm, 'lng': round(rows[0][2], 5), 'lat': round(rows[0][3], 5), 'level': 1})
COUNTY_SEATS = ['巢湖', '庐江', '肥西', '肥东', '长丰', '无为', '南陵', '怀远', '五河', '固镇', '凤台', '寿县', '当涂', '含山', '和县', '濉溪', '枞阳', '怀宁', '潜山', '太湖', '宿松', '望江', '岳西', '桐城', '歙县', '休宁', '黟县', '祁门', '来安', '全椒', '定远', '凤阳', '明光', '天长', '临泉', '太和', '阜南', '颍上', '界首', '砀山', '萧县', '灵璧', '泗县', '霍邱', '舒城', '金寨', '霍山', '涡阳', '蒙城', '利辛', '东至', '石台', '青阳', '宁国', '广德', '郎溪', '泾县', '绩溪', '旌德']
for nm in COUNTY_SEATS[:36]:
    rows = [x for suf in ('县', '市') for x in places.get(nm + suf, []) if x[1] == 'city' and prov.contains(Point(x[2], x[3]))]
    if rows:
        cities.append({'name': nm, 'lng': round(rows[0][2], 5), 'lat': round(rows[0][3], 5), 'level': 2})
print('城市', len(cities), '| 县级', sum(1 for c in cities if c['level'] == 2))

# ---------------------------------------------------------------- 站点与照片
stations_doc = load_json('research', 'stations.json')
ATTRACTIONS = stations_doc['stations']
TOUR_ORDER = stations_doc['order']
TIER_META = {
    'S': {'label': '世界级名片', 'desc': '世界遗产·顶级山水', 'color': '#ffc24b'},
    'A': {'label': '国家5A与名山古城', 'desc': '核心目的地', 'color': '#35e0c2'},
    'B': {'label': '人文与城市名片', 'desc': '特色目的地', 'color': '#b28dff'},
}
if not isinstance(ATTRACTIONS, list) or len(ATTRACTIONS) != EXPECTED_STATIONS: sys.exit('stations.json 必须定义 20 站')
ids = [a['id'] for a in ATTRACTIONS]
if len(set(ids)) != EXPECTED_STATIONS or set(TOUR_ORDER) != set(ids) or len(TOUR_ORDER) != EXPECTED_STATIONS: sys.exit('20 站 id 或 order 不完整/有重复')
selected = load_json('photos', 'selected.json')
if isinstance(selected, list): selected = {x.get('id'): x for x in selected if isinstance(x, dict) and x.get('id')}
if isinstance(selected, dict) and isinstance(selected.get('items'), list): selected = {x.get('id'): x for x in selected['items'] if isinstance(x, dict) and x.get('id')}
attractions = []
for a in ATTRACTIONS:
    if a.get('lat') is None or a.get('lng') is None: sys.exit('站点缺少坐标：' + a['id'])
    lat, lng = float(a['lat']), float(a['lng'])
    if not (BBOX['lat0'] <= lat <= BBOX['lat1'] and BBOX['lng0'] <= lng <= BBOX['lng1']): sys.exit('站点坐标超出安徽 BBOX：' + a['id'])
    if not prov.buffer(0.01).contains(Point(lng, lat)): sys.exit('站点坐标不在安徽省域内：' + a['id'])
    ph = selected.get(a['id'])
    if not isinstance(ph, dict): sys.exit('photos/selected.json 缺站：' + a['id'])
    filename = ph.get('file', '')
    if os.path.basename(filename) != filename or not filename: sys.exit('照片文件名不合法：' + a['id'])
    src = os.path.join(PHOTOS, 'final', filename)
    if not os.path.isfile(src): sys.exit('照片文件缺失：' + src)
    for k in ('artist', 'license', 'page'):
        if not ph.get(k): sys.exit('照片元数据缺 %s：%s' % (k, a['id']))
    if not ph.get('checked'): sys.exit('照片未完成核验：' + a['id'])
    im = Image.open(src).convert('RGB'); w, h = im.size
    if w < 400 or h < 400: sys.exit('照片长宽均需不低于400px：' + a['id'])
    note = ph.get('note', '')
    if w / h > 2.0:
        nw = int(h * 16 / 10); left = max(0, (w - nw) // 2)
        im = im.crop((left, 0, left + nw, h)); w, h = im.size
        note = (note + '；超宽全景已居中裁切为16:10').strip('；')
    if w < h and h > 960:
        w, h = int(w * 960 / h), 960; im = im.resize((w, h), Image.LANCZOS)
    elif max(w, h) > 760:
        s = 760 / max(w, h); im = im.resize((int(w * s), int(h * s)), Image.LANCZOS)
    out = os.path.join(BUILD, 'photos', a['id'] + '.jpg')
    im.save(out, quality=76, optimize=True)
    photo = {'file': 'photos/' + a['id'] + '.jpg', 'w': im.size[0], 'h': im.size[1], 'title': ph.get('title', ''), 'artist': ph.get('artist', ''),
             'license': ph.get('license', ''), 'licenseUnconfirmed': bool(ph.get('licenseUnconfirmed', False)), 'page': ph.get('page', ''),
             'desc': ph.get('desc', ''), 'note': note, 'checked': True, 'sourceFile': filename}
    practical = dict(a.get('practical') or {})
    for k in ('ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'):
        if not str(practical.get(k, '')).strip(): sys.exit('站点 %s 缺实用字段 %s' % (a['id'], k))
    attractions.append({
        'id': a['id'], 'name': a['name'], 'tier': a['tier'], 'city': a['city'], 'county': a.get('county', ''),
        'lat': lat, 'lng': lng, 'objectKind': a['objectKind'], 'coordSource': a['coordSource'], 'coordNotes': a['coordNotes'],
        'booking': practical['booking'], 'level': a.get('level', ''), 'summary': a['summary'],
        'highlights': a['highlights'], 'tips': a['tips'], 'practical': practical, 'sources': a.get('sources', []), 'photo': photo
    })
print('站点', len(attractions), '| 未确认许可', [a['id'] for a in attractions if a['photo']['licenseUnconfirmed']])

# ---------------------------------------------------------------- 底图预览（不打包）
from PIL import ImageFont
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
        'boundary': '高德地图 DataV.GeoAtlas 安徽行政边界（340000/340000_full/各市_full，GCJ-02 原文保留，已迭代转换为 WGS84）',
        'dem': 'Mapzen Terrarium（AWS Open Data，z9，x419–426 / y203–212，共80瓦片）；地形起伏为夸张示意',
        'water': '© OpenStreetMap 贡献者（ODbL）；由 OpenFreeMap planet 版本化 z10 矢量瓦片按真实瓦片坐标解码并裁剪至安徽',
        'coordinates': '站点代表点来自 OSM Nominatim / OpenFreeMap 矢量瓦片（WGS84）；行政边界由 GCJ-02 迭代转换为 WGS84',
        'photo': '真实实拍（Wikimedia Commons 来源页逐张记录作者、许可与本地 sha256）；checked 仅表示画面/地点/元数据核验，不等于分发授权'
    }
}
json.dump(data, open(os.path.join(BUILD, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for fn in ('terrain.jpg', 'normal.jpg', 'mask.png', 'data.json', 'preview_basemap.jpg'):
    print(fn, os.path.getsize(os.path.join(BUILD, fn)) // 1024, 'KB')
print('河流', len(river_out), '河名', len(river_labels), '湖名', len(lake_out), '山峰', len(peaks), '城市', len(cities), '| 有照片的景点', sum(1 for a in attractions if a['photo']), '/', len(attractions))
if len(attractions) != EXPECTED_STATIONS or any(not a['photo'] for a in attractions): sys.exit('必须输出 20 站且每站有照片')
