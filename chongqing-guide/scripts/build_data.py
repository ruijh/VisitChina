# -*- coding: utf-8 -*-
"""重庆市 3D 旅游导览地图 —— 数据与地形纹理构建
输入仅限本项目 data/geo、data/dem（z9 64瓦片）、data/osm 6层、data/stations.json、photos/final/index.json 与 photos/final/*。
输出: build/{data.json, terrain.jpg, normal.jpg, mask.png, photos/<id>.jpg}
"""
import base64, collections, json, math, os, sys, hashlib
import numpy as np, shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data'); GEO = os.path.join(DATA, 'geo'); DEM = os.path.join(DATA, 'dem')
PHOTOS = os.path.join(ROOT, 'photos'); BUILD = os.path.join(ROOT, 'build')
os.makedirs(os.path.join(BUILD, 'photos'), exist_ok=True)
EXPECTED = 20
CAUTION = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'

def load_json(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8-sig') as f: return json.load(f)
def osm(name): return load_json('data', 'geo', 'osm_map_' + name + '.json')['features']
def geoms(g): return list(g.geoms) if hasattr(g, 'geoms') else [g]
def draw_poly(draw, g, w, h, fill, hole_fill=0):
    draw.polygon([l2p(c[0], c[1], w, h) for c in g.exterior.coords], fill=fill)
    for hole in g.interiors: draw.polygon([l2p(c[0], c[1], w, h) for c in hole.coords], fill=hole_fill)
def simplify(ring, tol=0.0025):
    pts = np.asarray(ring, dtype=np.float64)
    if len(pts) < 4: return [[round(float(p[0]), 5), round(float(p[1]), 5)] for p in ring]
    keep = np.zeros(len(pts), bool); keep[0] = keep[-1] = True; stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1: continue
        seg = pts[b] - pts[a]; ln = math.hypot(*seg); rel = pts[a + 1:b] - pts[a]
        dist = np.hypot(*(rel.T)) if ln == 0 else np.abs(rel[:, 0] * seg[1] - rel[:, 1] * seg[0]) / ln
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[a + 1 + k] = True; stack.append((a, a + 1 + k)); stack.append((a + 1 + k, b))
    return [[round(float(p[0]), 5), round(float(p[1]), 5)] for p in pts[keep]]

meta = load_json('data', 'dem', 'tiles.json')
assert meta['zoom'] == 9 and len(meta['tiles']) == 64 and meta.get('decode_complete'), 'DEM 必须为 z9 64瓦片且完整'
BBOX = dict(lng0=meta['bbox'][0], lat0=meta['bbox'][1], lng1=meta['bbox'][2], lat1=meta['bbox'][3])
STEP = 1.0 / 60.0
TW = 2048; TH = int(round(TW * (BBOX['lat1'] - BBOX['lat0']) / (BBOX['lng1'] - BBOX['lng0'])))
NW = 1280; NH = int(round(NW * (BBOX['lat1'] - BBOX['lat0']) / (BBOX['lng1'] - BBOX['lng0'])))
CENTER_LAT, SCALE, RELIEF, ELEV_MAX = 30.18, 18.0, 10.0, 2800.0
COS = math.cos(math.radians(CENTER_LAT)); KM_LNG = 111.32 * COS; KM_LAT = 110.574
LIGHT = (math.sin(math.radians(315)) * math.cos(math.radians(48)), math.cos(math.radians(315)) * math.cos(math.radians(48)), math.sin(math.radians(48)))
def l2p(lng, lat, w, h):
    return (lng - BBOX['lng0']) / (BBOX['lng1'] - BBOX['lng0']) * w, (BBOX['lat1'] - lat) / (BBOX['lat1'] - BBOX['lat0']) * h
print('纹理 %dx%d 法线 %dx%d 瓦片 %d' % (TW, TH, NW, NH, len(meta['tiles'])))

# ---- 行政边界（WGS84）：省界环 + 38 区县环
bd = load_json('data', 'geo', 'boundary.json')
prov_rings = bd['province']; prov = Polygon(prov_rings[0], prov_rings[1:])
if not prov.is_valid: prov = prov.buffer(0)
print('省域 valid=%s area=%.3f rings=%d districts=%d' % (prov.is_valid, prov.area, len(prov_rings), len(bd['districts'])))
prefs = []
for d in bd['districts']:
    rings = d['rings']
    g = Polygon(rings[0], rings[1:]) if len(rings) > 1 else Polygon(rings[0])
    if not g.is_valid: g = g.buffer(0)
    prefs.append({'name': d['name'], 'center': d.get('center'), 'rings': rings, 'geom': g})
assert len(prefs) == 38, '必须包含 38 个区县'

# ---- DEM 解码
Z, tx0, tx1, ty0, ty1 = meta['zoom'], min(t['x'] for t in meta['tiles']), max(t['x'] for t in meta['tiles']), min(t['y'] for t in meta['tiles']), max(t['y'] for t in meta['tiles'])
MWID, MHEI = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
mosaic = np.zeros((MHEI, MWID), np.float32)
for t in meta['tiles']:
    a = np.asarray(Image.open(os.path.join(DEM, t['file'])).convert('RGB'), dtype=np.float32)
    mosaic[(t['y'] - ty0) * 256:(t['y'] - ty0 + 1) * 256, (t['x'] - tx0) * 256:(t['x'] - tx0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
n = 2 ** Z
def lng_to_px(lng): return (np.asarray(lng) + 180.0) / 360.0 * n * 256 - tx0 * 256
def lat_to_py(lat):
    rad = np.radians(np.asarray(lat)); return (1 - np.log(np.tan(rad) + 1 / np.cos(rad)) / np.pi) / 2 * n * 256 - ty0 * 256
def sample_dem(lngs, lats):
    px, py = lng_to_px(lngs), lat_to_py(lats)
    coords = np.array([np.repeat(py[:, None], len(px), 1), np.repeat(px[None, :], len(py), 0)])
    return ndimage.map_coordinates(mosaic, coords, order=1, mode='nearest')
tlng = BBOX['lng0'] + (np.arange(TW) + 0.5) * (BBOX['lng1'] - BBOX['lng0']) / TW
tlat = BBOX['lat1'] - (np.arange(TH) + 0.5) * (BBOX['lat1'] - BBOX['lat0']) / TH
dem_tex = sample_dem(tlng, tlat).astype(np.float32)
print('DEM min/max %.1f / %.1f m' % (float(mosaic.min()), float(mosaic.max())))
gx = np.arange(BBOX['lng0'], BBOX['lng1'] + 1e-9, STEP); gy = np.arange(BBOX['lat0'], BBOX['lat1'] + 1e-9, STEP)

# ---- OSM 水系（面）
reach = prov.buffer(0.003); lake_raw, river_raw = [], []
for f in osm('water'):
    cls = (f.get('props') or {}).get('class')
    if cls == 'dock': continue
    for p in (f.get('polygons') or []):
        try:
            g = Polygon(p[0], p[1:])
            if not g.is_valid: g = g.buffer(0)
            if g.is_empty: continue
        except Exception: continue
        (river_raw if cls == 'river' else lake_raw).append(g)
lake_u = shapely.union_all(lake_raw, grid_size=1e-6).intersection(reach).buffer(0)
river_u = shapely.union_all(river_raw, grid_size=1e-6).intersection(reach).buffer(0)
lake_parts = [p for p in geoms(lake_u) if p.geom_type == 'Polygon' and p.area * KM_LNG * KM_LAT >= 0.4]
river_parts = [p for p in geoms(river_u) if p.geom_type == 'Polygon' and p.area * KM_LNG * KM_LAT >= 0.03]
all_polys = lake_parts + river_parts
print('水面: 湖库>=0.4km2 %d, 河面 %d' % (len(lake_parts), len(river_parts)))

# ---- OSM 水系（线）：按名称合并并裁到省域
lines_by_name = collections.defaultdict(list)
for f in osm('waterway'):
    nm = (f.get('props') or {}).get('name')
    if not nm: continue
    for r in (f.get('lines') or []):
        try:
            ls = LineString(r)
            if ls.length > 0: lines_by_name[nm].append(ls)
        except Exception: pass
rivers = []
for nm, ls in lines_by_name.items():
    try: merged = linemerge(unary_union(ls)).intersection(prov.buffer(0.004))
    except Exception: continue
    parts = [g for g in geoms(merged) if g.geom_type == 'LineString' and g.length * KM_LAT >= 2.5]
    length = sum(g.length for g in parts) * ((KM_LNG + KM_LAT) / 2)
    if length >= 12: rivers.append({'name': nm, 'parts': parts, 'len': length})
rivers.sort(key=lambda r: -r['len'])
print('河道>=12km', len(rivers), '| 最长', [(r['name'], round(r['len'])) for r in rivers[:10]])

# ---- 水体命名
lake_tree, river_tree = STRtree(lake_parts), STRtree(river_parts)
lake_name = collections.defaultdict(collections.Counter)
for f in osm('water_name'):
    nm = (f.get('props') or {}).get('name')
    if not nm: continue
    for r in (f.get('lines') or []):
        try:
            if len(r) < 2: continue
            pt = LineString(r).interpolate(0.5, normalized=True)
        except Exception: continue
        for i in lake_tree.query(pt.buffer(0.0015), predicate='intersects'):
            if lake_parts[int(i)].intersects(pt.buffer(0.0015)): lake_name[int(i)][nm] += 1
river_name = collections.defaultdict(collections.Counter)
for r in rivers:
    for g in r['parts']:
        cnt = max(2, int(g.length / 0.03))
        for k in range(cnt + 1):
            try: pt = g.interpolate(k / cnt, normalized=True)
            except Exception: continue
            for i in river_tree.query(pt.buffer(0.0015), predicate='intersects'):
                if river_parts[int(i)].intersects(pt.buffer(0.0015)): river_name[int(i)][r['name']] += 1
print('水体命名: 湖', len(lake_name), '河面', len(river_name))

# ---- 河流分级与标签（重庆：长江为干流，嘉陵江/乌江/大宁河等为二级）
RIVER_TIER = {1: ['长江'], 2: ['嘉陵江', '乌江', '大宁河', '綦江', '涪江', '渠江', '酉水', '芙蓉江', '任河', '梅溪河', '汤溪河', '磨刀溪', '龙河', '郁江', '阿蓬江', '小安溪', '濑溪河', '大溪河', '梅江', '龙溪河', '澎溪河', '小江']}
tier_of = {nm: t for t, nms in RIVER_TIER.items() for nm in nms}
river_out = []
for r in rivers[:150]:
    if r['len'] < 15: continue
    river_out.append({'name': r['name'], 'tier': tier_of.get(r['name'], 3), 'len': round(r['len']),
        'lines': [[[round(float(c[0]), 5), round(float(c[1]), 5)] for c in g.simplify(0.001).coords] for g in r['parts']]})
river_labels = []
for r in rivers:
    if r['name'] not in tier_of or tier_of[r['name']] == 3: continue
    g = max(r['parts'], key=lambda q: q.length)
    a, b, m = g.interpolate(0.46, normalized=True), g.interpolate(0.54, normalized=True), g.interpolate(0.5, normalized=True)
    river_labels.append({'text': r['name'], 'tier': tier_of[r['name']], 'lng': round(m.x, 5), 'lat': round(m.y, 5), 'a': [round(a.x, 5), round(a.y, 5)], 'b': [round(b.x, 5), round(b.y, 5)]})
print('河名标注', [l['text'] for l in river_labels])

# ---- 湖库/宽水面名称
lake_out = []; seen_lake = set()
def add_lake(nm, lng, lat, area, source='polygon'):
    if not nm or nm in seen_lake or not prov.contains(Point(lng, lat)): return
    lake_out.append({'name': nm, 'lng': round(lng, 5), 'lat': round(lat, 5), 'area': round(area), 'source': source}); seen_lake.add(nm)
for i, p in enumerate(lake_parts):
    area = p.area * KM_LNG * KM_LAT
    nm = lake_name[i].most_common(1)[0][0] if lake_name[i] else ''
    c = p.representative_point()
    if area >= 1.0 and nm: add_lake(nm, c.x, c.y, area)
for i, p in enumerate(river_parts):
    area = p.area * KM_LNG * KM_LAT
    nm = river_name[i].most_common(1)[0][0] if river_name[i] else ''
    if area >= 25 and nm and nm not in tier_of:
        c = p.representative_point(); add_lake(nm, c.x, c.y, area, 'river')
for f in osm('water_name'):
    nm = (f.get('props') or {}).get('name')
    if not nm or nm in seen_lake: continue
    for r in (f.get('lines') or []):
        if len(r) < 2: continue
        m = LineString(r).interpolate(0.5, normalized=True)
        if prov.contains(m): add_lake(nm, m.x, m.y, 0, 'water_name'); break
lake_out.sort(key=lambda l: -l['area']); lake_out = lake_out[:24]
print('湖库名', [(l['name'], l['area']) for l in lake_out[:12]])

# ---- 山峰：优先重庆名山（OSM 有高程点），再按高程补位
FAMOUS = ['阴条岭', '三峡之巅', '金佛山', '仙女山', '四面山', '缙云山', '中梁山', '铜锣山', '明月山', '雪宝山', '方斗山', '七曜山', '武陵山', '大娄山', '华蓥山', '白盐山', '赤甲山', '巫山', '大巴山']
near_prov = prov.buffer(0.02); seen, cands = set(), []
for f in osm('mountain_peak'):
    pr = f.get('props') or {}; nm, ele = pr.get('name'), pr.get('ele')
    r = (f.get('points') or [None])[0]
    if not nm or ele is None or not r: continue
    try: ele = float(ele)
    except (TypeError, ValueError): continue
    key = (nm, round(r[0], 4), round(r[1], 4))
    if key in seen or not near_prov.contains(Point(r[0], r[1])): continue
    seen.add(key); cands.append((ele, nm, r[0], r[1]))
cands.sort(reverse=True); peaks = []
for label in FAMOUS:
    rows = [c for c in cands if c[1] == label and c[0] >= 300]
    if rows and all(math.hypot((rows[0][2] - q['lng']) * KM_LNG, (rows[0][3] - q['lat']) * KM_LAT) >= 8.0 for q in peaks):
        ele, _, lng, lat = rows[0]; peaks.append({'name': label, 'ele': int(round(ele)), 'lng': round(lng, 5), 'lat': round(lat, 5)})
for ele, nm, lng, lat in cands:
    if len(peaks) >= 16: break
    if ele < 1000: break
    if all(math.hypot((lng - q['lng']) * KM_LNG, (lat - q['lat']) * KM_LAT) >= 14.0 for q in peaks):
        peaks.append({'name': nm, 'ele': int(round(ele)), 'lng': round(lng, 5), 'lat': round(lat, 5)})
print('山峰', [(p['name'], p['ele']) for p in peaks[:12]])

# ---- 区县驻地（直接来自 boundary.json 的 38 个区县中心）
CORE = {'渝中区', '江北区', '南岸区', '沙坪坝区', '九龙坡区', '大渡口区', '北碚区', '渝北区', '巴南区', '万州区', '涪陵区', '黔江区', '永川区', '合川区', '江津区', '长寿区', '南川区'}
def short_name(n):
    for suf in ('土家族苗族自治县', '苗族自治县', '自治县', '区', '县'):
        if n.endswith(suf) and len(n) > len(suf): return n[:-len(suf)]
    return n
cities = []
for d in bd['districts']:
    c = d.get('center')
    if not c: continue
    lng, lat = float(c[0]), float(c[1]); p = Point(lng, lat)
    if not prov.contains(p): p = prefs[len(cities)]['geom'].representative_point(); lng, lat = p.x, p.y
    cities.append({'name': short_name(d['name']), 'fullName': d['name'], 'lng': round(lng, 5), 'lat': round(lat, 5), 'level': 1 if d['name'] in CORE else 2})
print('区县驻地', len(cities), '| 重点', sum(1 for c in cities if c['level'] == 1))

# ---- 高程修整：水面压平到岸线水位
def sample_dem_pts(lngs, lats):
    return ndimage.map_coordinates(mosaic, [lat_to_py(np.asarray(lats)), lng_to_px(np.asarray(lngs))], order=1, mode='nearest')
id_img = Image.new('I', (TW, TH), 0); idr = ImageDraw.Draw(id_img); levels = [0.0]
for i, p in enumerate(all_polys):
    draw_poly(idr, p, TW, TH, i + 1)
    ring = p.exterior; cnt = min(120, max(8, int(ring.length / 0.006)))
    shore = [ring.interpolate(k / cnt, normalized=True) for k in range(cnt)]
    lv = float(np.median(sample_dem_pts([q.x for q in shore], [q.y for q in shore]))); levels.append(max(0.0, lv))
ids = np.asarray(id_img); inside = ids > 0
level_tex = np.asarray(levels, np.float32)[ids]; dem_cond = dem_tex.copy(); dem_cond[inside] = level_tex[inside]
blur = ndimage.gaussian_filter(dem_cond, 1.5)
band = ndimage.binary_dilation(inside, iterations=3) & ~ndimage.binary_erosion(inside, iterations=4)
dem_cond[band] = blur[band]; dem_cond = np.clip(dem_cond, 0, None)
print('DEM raw %.1f..%.1f | cond %.1f..%.1f' % (float(dem_tex.min()), float(dem_tex.max()), float(dem_cond.min()), float(dem_cond.max())))

fx = (gx - BBOX['lng0']) / (BBOX['lng1'] - BBOX['lng0']) * TW - 0.5
fy = (BBOX['lat1'] - gy) / (BBOX['lat1'] - BBOX['lat0']) * TH - 0.5
gcoords = np.array([np.repeat(fy[:, None], len(fx), 1), np.repeat(fx[None, :], len(fy), 0)])
dem_grid = ndimage.gaussian_filter(ndimage.map_coordinates(dem_cond, gcoords, order=1, mode='nearest'), 0.9)
wet = ndimage.map_coordinates(inside.astype(np.float32), gcoords, order=0, mode='nearest') > 0.5
dem_grid = np.where(wet, ndimage.map_coordinates(level_tex, gcoords, order=0, mode='nearest'), dem_grid)
dem_grid = np.clip(dem_grid, 0, 32767); hmax = float(dem_grid.max())
print('网格', dem_grid.shape, '最高 %.1f m' % hmax)

# ---- 分层设色
def ramp(v, stops):
    xs = np.array([s[0] for s in stops], dtype=np.float64); out = np.zeros(v.shape + (3,), np.float32)
    for c in range(3): out[..., c] = np.interp(v, xs, [s[1][c] for s in stops])
    return out
stops = [(0, (34, 96, 92)), (25, (40, 114, 104)), (80, (48, 130, 106)), (180, (66, 144, 104)), (360, (98, 154, 102)), (650, (136, 154, 100)), (1000, (174, 158, 110)), (1400, (208, 180, 134)), (ELEV_MAX, (240, 220, 186))]
elev_scale = ELEV_MAX / hmax; stops = [(e * elev_scale, c) for e, c in stops]
dem_s = ndimage.gaussian_filter(dem_cond, 1.0); rgb = ramp(np.clip(dem_s, 0, hmax), stops)
idx_img = Image.new('L', (TW, TH), 0); idxd = ImageDraw.Draw(idx_img)
for i, p in enumerate(prefs):
    for g in geoms(p['geom']):
        if g.geom_type == 'Polygon': draw_poly(idxd, g, TW, TH, i + 1)
rng = np.random.default_rng(7); mul = np.ones((len(prefs) + 1, 3), np.float32)
for i in range(len(prefs)): mul[i + 1] = [1.0 + rng.uniform(-0.03, 0.03), 1.0 + rng.uniform(-0.025, 0.025), 1.0 + rng.uniform(-0.035, 0.035)]
rgb = np.clip(rgb * mul[np.asarray(idx_img)], 0, 255).astype(np.uint8)
Image.fromarray(rgb).save(os.path.join(BUILD, 'terrain.jpg'), quality=86, optimize=True)

# ---- 蒙版：R=省域，G=水面（2x 超采样抗锯齿）
SS = 2; wm = Image.new('L', (TW * SS, TH * SS), 0); wmd = ImageDraw.Draw(wm)
for p in all_polys: draw_poly(wmd, p, TW * SS, TH * SS, 255)
pm = Image.new('L', (TW * SS, TH * SS), 0); pmd = ImageDraw.Draw(pm)
for g in geoms(prov):
    if g.geom_type == 'Polygon': draw_poly(pmd, g, TW * SS, TH * SS, 255)
water_tex = np.asarray(wm.resize((TW, TH), Image.BILINEAR), np.float32) / 255.0
prov_tex = np.asarray(pm.resize((TW, TH), Image.BILINEAR), np.float32) / 255.0
water_tex = water_tex * np.clip(ndimage.gaussian_filter(prov_tex, 1.2), 0, 1)
mask = np.zeros((TH, TW, 3), np.uint8)
mask[..., 0] = np.clip(prov_tex * 255, 0, 255).astype(np.uint8); mask[..., 1] = np.clip(water_tex * 255, 0, 255).astype(np.uint8)
Image.fromarray(mask, 'RGB').save(os.path.join(BUILD, 'mask.png'), optimize=True)

# ---- 法线 + 大尺度阴影
def resize_f(a, w, h): return np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize((w, h), Image.BILINEAR), np.float32)
def normals(d, ex):
    k = (RELIEF / hmax) * ex; ux = (BBOX['lng1'] - BBOX['lng0']) * COS * SCALE / d.shape[1]; uz = (BBOX['lat1'] - BBOX['lat0']) * SCALE / d.shape[0]
    dydx = np.gradient(d, axis=1) * k / ux; dydz = np.gradient(d, axis=0) * k / uz; nrm = np.sqrt(dydx ** 2 + 1.0 + dydz ** 2)
    return -dydx / nrm, -dydz / nrm, nrm
dem_n = ndimage.gaussian_filter(resize_f(dem_cond, NW, NH), 0.8); nx_, nz_, _ = normals(dem_n, 1.0)
water_n = resize_f(water_tex, NW, NH)[..., None]; nx_, nz_ = nx_ * (1.0 - water_n[:, :, 0]), nz_ * (1.0 - water_n[:, :, 0])
bx, bz, bn = normals(ndimage.gaussian_filter(dem_n, 5.0), 1.6)
shade = 0.5 + 0.5 * (bx * LIGHT[0] - bz * LIGHT[1] + 1.0 / bn * LIGHT[2]); shade = np.clip(0.70 + 0.40 * np.clip(shade, 0, 1), 0.70, 1.10)
normal = np.zeros((NH, NW, 3), np.uint8)
normal[..., 0] = np.clip((nx_ * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8); normal[..., 1] = np.clip((nz_ * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8); normal[..., 2] = np.clip((shade - 0.70) / 0.40 * 255, 0, 255).astype(np.uint8)
Image.fromarray(normal, 'RGB').save(os.path.join(BUILD, 'normal.jpg'), quality=84, subsampling=0, optimize=True)
print('纹理写出: terrain/normal/mask ok')

# ---- 矢量导出
province_out = [simplify(r) for r in prov_rings]
pref_out = [{'name': p['name'], 'rings': [simplify(r, 0.003) for r in p['rings']]} for p in prefs]

# ---- 站点与终图（严格只读 photos/final/index.json 与 photos/final/*）
TIER_OF = {
 'dazushike': 'S', 'wulongtianshengsanqiao': 'S', 'jinfoshan': 'S', 'xiannvshan': 'S', 'baidicheng': 'S', 'wushanxiaosanxia': 'S',
 'ciqikou': 'A', 'huguangguiguan': 'A', 'baigongguan': 'A', 'zhazidong': 'A', 'fengduguicheng': 'A', 'youyangtaohuayuan': 'A',
 'hongyadong': 'B', 'jiefangbei': 'B', 'liziba': 'B', 'changjiangsuodao': 'B', 'nanshanyikeshu': 'B', 'chaotianmen': 'B', 'sanxiamuseum': 'B', 'renmindalitang': 'B'}
TIER_META = {
 'S': {'label': '世界级山水人文', 'desc': '世界遗产·峡江地标', 'color': '#ffc24b'},
 'A': {'label': '古城古镇与红岩', 'desc': '历史街区·红色遗址', 'color': '#35e0c2'},
 'B': {'label': '都市地标与文博', 'desc': '山城名片·城市观光', 'color': '#b28dff'}}
stations_doc = load_json('data', 'stations.json'); final_index = load_json('photos', 'final', 'index.json')
ATTRACTIONS = sorted(stations_doc['stations'], key=lambda x: x.get('order', 999))
ids = [a['id'] for a in ATTRACTIONS]; ORDER = ids
assert len(ATTRACTIONS) == EXPECTED and len(set(ids)) == EXPECTED and [a.get('order') for a in ATTRACTIONS] == list(range(1, EXPECTED + 1)), '站点必须 20 个且 order=1..20'
assert set(TIER_OF) == set(ids), 'TIER_OF 与 20 站 id 不一致'
attractions = []
for a in ATTRACTIONS:
    sid = a['id']; lat, lng = float(a['lat']), float(a['lon'])
    assert BBOX['lat0'] <= lat <= BBOX['lat1'] and BBOX['lng0'] <= lng <= BBOX['lng1'], '站点超出 BBOX: ' + sid
    assert prov.buffer(0.01).contains(Point(lng, lat)), '站点不在重庆市域内: ' + sid
    ci = final_index.get(sid); ph = a.get('photo') or {}
    assert isinstance(ci, dict) and ci.get('file') == 'photos/final/%s.jpg' % sid, '终图索引缺站或路径不合法: ' + sid
    fp = os.path.join(ROOT, ci['file']); assert os.path.isfile(fp), '终图缺失: ' + fp
    b = open(fp, 'rb').read(); sha = hashlib.sha256(b).hexdigest()
    assert sha == ph.get('sha256') == ci.get('finalSha256'), '终图 sha256 不一致: ' + sid
    im = Image.open(fp); im.load(); w0, h0 = im.size
    assert im.format == 'JPEG' and w0 >= 400 and h0 >= 400, '终图不可解码或宽度不足: ' + sid
    usage = bool(ph.get('usageConfirmed')); checked = bool(ph.get('checked'))
    warning = ph.get('licenseWarning') or (None if usage else CAUTION)
    if not usage: print('UNCONFIRMED_LICENSE', sid)
    for k in ('author', 'license', 'sourcePage'):
        assert str(ph.get(k) or '').strip(), '照片元数据缺 %s: %s' % (k, sid)
    pic = im.convert('RGB'); w, h = pic.size
    if w / h > 2.0:
        nw = int(h * 16 / 10); left = max(0, (w - nw) // 2); pic = pic.crop((left, 0, left + nw, h)); w, h = pic.size
    if max(w, h) > 800: s = 800 / max(w, h); pic = pic.resize((int(w * s), int(h * s)), Image.LANCZOS)
    out = os.path.join(BUILD, 'photos', sid + '.jpg'); pic.save(out, quality=80, optimize=True)
    photo = {
      'file': ci['file'], 'embeddedFile': 'photos/' + sid + '.jpg', 'w': pic.size[0], 'h': pic.size[1],
      'sourceWidth': w0, 'sourceHeight': h0, 'sourceBytes': len(b), 'sha256': sha, 'bytes': os.path.getsize(out),
      'title': ph.get('caption') or (a['name'] + ' 实景照片'), 'caption': ph.get('caption') or '',
      'artist': ph.get('author'), 'author': ph.get('author'), 'license': ph.get('license'), 'licenseUrl': ph.get('licenseUrl') or '',
      'page': ph.get('sourcePage'), 'sourcePage': ph.get('sourcePage'), 'url': ph.get('url') or '',
      'licenseUnconfirmed': not usage, 'usageConfirmed': usage,
      'licenseWarning': warning, 'checked': checked, 'checkedScope': ph.get('checkedScope') or '',
      'precisePoint': bool(a.get('precisePoint')), 'desc': '', 'note': ''}
    practical = dict(a.get('practical') or {})
    for k in ('ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'):
        assert str(practical.get(k, '')).strip(), '站点 %s 缺实用字段 %s' % (sid, k)
    coord = a.get('coordSource') or {}; note = a.get('coordNote') or coord.get('precisionNote') or ''
    assert note.strip(), '站点缺代表点说明: ' + sid
    attractions.append({
      'id': sid, 'name': a['name'], 'tier': TIER_OF[sid], 'city': '重庆市', 'county': a.get('district', ''),
      'district': a.get('district', ''), 'kind': a.get('kind', ''), 'kindLabel': a.get('kindLabel', ''),
      'lat': lat, 'lng': lng, 'precisePoint': bool(a.get('precisePoint')), 'objectKind': a.get('kindLabel') or a.get('kind', ''),
      'coordSource': coord.get('primary') or 'OpenStreetMap / Nominatim + 维基百科交叉核验（WGS84）',
      'coordOsmUrl': coord.get('osmUrl') or a.get('osmUrl') or '', 'coordRetrieved': coord.get('retrieved') or '',
      'coordNotes': note, 'coordNote': note, 'booking': practical['booking'], 'level': '', 'summary': a['summary'],
      'highlights': a.get('highlights') or [], 'tips': a.get('tips') or [], 'practical': practical,
      'sources': a.get('sources') or [], 'sourcesDetailed': a.get('sourcesDetailed') or [], 'photo': photo})
print('站点', len(attractions), '| 未确认许可', [a['id'] for a in attractions if a['photo']['licenseUnconfirmed']], '| 未核验', [a['id'] for a in attractions if not a['photo']['checked']])

# ---- 输出
h16 = dem_grid.astype(np.int16)
data = {
 'provinceName': '重庆市', 'bbox': BBOX,
 'grid': {'nx': int(len(gx)), 'ny': int(len(gy)), 'step': STEP, 'lng0': BBOX['lng0'], 'lat0': BBOX['lat0'], 'hmax': hmax, 'heights': base64.b64encode(h16.tobytes()).decode('ascii')},
 'relief': RELIEF, 'province': province_out, 'prefectures': pref_out, 'rivers': river_out, 'riverLabels': river_labels,
 'lakes': lake_out, 'peaks': peaks, 'cities': cities, 'attractions': attractions, 'order': ORDER, 'tiers': TIER_META,
 'credits': {
   'boundary': '高德地图 DataV.GeoAtlas 重庆市行政边界（500000/500000_full/38区县，GCJ-02 已转换 WGS84）',
   'dem': 'Mapzen Terrarium（AWS Open Data，z9，x405–412 / y207–214，共64瓦片）',
   'water': '© OpenStreetMap 贡献者（ODbL）；OpenFreeMap 版本化 z10 矢量瓦片（210瓦片、6层）解码裁剪至重庆',
   'coordinates': '站点代表点来自 OSM Nominatim / OpenFreeMap（WGS84），维基百科交叉核验',
   'photo': '真实实拍（Wikimedia Commons，20张终图，逐站记录作者/许可/来源页/sha256）；checked 仅表示画面/地点/元数据核验，不等于分发授权'}}
json.dump(data, open(os.path.join(BUILD, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for fn in ('terrain.jpg', 'normal.jpg', 'mask.png', 'data.json'):
    print(fn, os.path.getsize(os.path.join(BUILD, fn)) // 1024, 'KB')
print('河流', len(river_out), '河名', len(river_labels), '湖名', len(lake_out), '山峰', len(peaks), '区县', len(cities), '| 照片', sum(1 for a in attractions if a['photo']), '/', len(attractions))
assert len(attractions) == EXPECTED and all(a['photo'] for a in attractions)
