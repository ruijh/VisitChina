# -*- coding: utf-8 -*-
"""浙江 3D 旅游导览地图 —— 数据构建
输入仅限项目自身 data/geo/*.json、data/dem/*.png、research/facts.json、
      data/attractions.json、research/coords.json、photos/selected.json 和 photos/final/*。
输出: build/{data.json, terrain.jpg, normal.jpg, mask.png, preview_basemap.jpg, photos/<id>.jpg}
用法: python scripts/build_data.py [--target zhejiang]
坐标统一输出 WGS84；高德 DataV 行政边界用迭代法从 GCJ-02 转换。
各 worker 准备输入；本脚本不会修改任何输入文件。
"""
import argparse, base64, collections, json, math, os, sys
import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

parser = argparse.ArgumentParser(description='构建浙江 3D 旅行导览数据')
parser.add_argument('--target', choices=['zhejiang'], default='zhejiang')
args = parser.parse_args()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
GEO = os.path.join(DATA, 'geo')
DEM = os.path.join(DATA, 'dem')
RESEARCH = os.path.join(ROOT, 'research')
PHOTOS = os.path.join(ROOT, 'photos')
BUILD = os.path.join(ROOT, 'build')
EXPECTED_STATIONS = 20

def load_json(*parts):
    """只读取 ROOT 内给定路径；缺件明确失败，不跨项目回退。"""
    with open(os.path.join(ROOT, *parts), encoding='utf-8-sig') as f:
        return json.load(f)

for rel in (
    os.path.join('research', 'facts.json'),
    os.path.join('data', 'attractions.json'),
    os.path.join('research', 'coords.json'),
    os.path.join('photos', 'selected.json'),
):
    if not os.path.isfile(os.path.join(ROOT, rel)):
        sys.exit('缺少项目输入文件：' + rel)
os.makedirs(os.path.join(BUILD, 'photos'), exist_ok=True)
print('项目根目录', ROOT)

BBOX = dict(lng0=118.0, lng1=123.15, lat0=26.95, lat1=31.6)
STEP = 1.0 / 60.0            # 网格步长（度）≈1.85 km
TW = 2048                    # 底图纹理宽度（像素），约 250 m/像素
TH = int(round(TW * (BBOX['lat1'] - BBOX['lat0']) / (BBOX['lng1'] - BBOX['lng0'])))
NW = 1280                    # 法线贴图宽度
NH = int(round(NW * (BBOX['lat1'] - BBOX['lat0']) / (BBOX['lng1'] - BBOX['lng0'])))
CENTER_LAT, SCALE = 29.3, 18.0# 与 src/geo.js 保持一致：每纬度 18 个场景单位
RELIEF = 9.5                 # 地形最大起伏（场景单位），相对真实比例大幅夸张
COS = math.cos(math.radians(CENTER_LAT))
KM_LNG = 111.32 * COS        # 每经度/纬度对应的公里数
KM_LAT = 110.574
ELEV_MAX = 1929.0            # 浙江高山分层设色上限（相对夸张显示，不是精确海拔）
LIGHT = (math.sin(math.radians(315)) * math.cos(math.radians(48)), math.cos(math.radians(315)) * math.cos(math.radians(48)), math.sin(math.radians(48)))

print(f'纹理 {TW}x{TH}  法线 {NW}x{NH}')


def l2p(lng, lat, w, h):
    """经纬度 -> 纹理像素坐标（行 0 为北）"""
    return (lng - BBOX['lng0']) / (BBOX['lng1'] - BBOX['lng0']) * w, (BBOX['lat1'] - lat) / (BBOX['lat1'] - BBOX['lat0']) * h


def draw_poly(draw, g, w, h, fill, hole_fill=0):
    """画一个带洞的多边形"""
    draw.polygon([l2p(c[0], c[1], w, h) for c in g.exterior.coords], fill=fill)
    for hole in g.interiors:
        draw.polygon([l2p(c[0], c[1], w, h) for c in hole.coords], fill=hole_fill)


def geoms(g):
    return list(g.geoms) if hasattr(g, 'geoms') else [g]


def rings_of(geom):
    """返回 [外环, 洞...] 列表，每个环为 [[lng,lat],...]"""
    out = []
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    for poly in polys:
        for ring in poly:
            out.append(ring)
    return out


def polys_of(geom):
    """返回 shapely Polygon 列表（带洞）"""
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    return [Polygon(p[0], p[1:]).buffer(0) for p in polys if len(p[0]) >= 4]


def load(name):
    return json.load(open(os.path.join(GEO, name), encoding='utf-8'))


def osm(name):
    fp = os.path.join(GEO, 'osm_' + name + '.json')
    return json.load(open(fp, encoding='utf-8'))['features'] if os.path.exists(fp) else []


def simplify(ring, tol=0.0025):
    """Douglas-Peucker 折线抽稀"""
    pts = np.asarray(ring, dtype=np.float64)
    if len(pts) < 4:
        return [list(p) for p in ring]
    keep = np.zeros(len(pts), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        seg = pts[b] - pts[a]
        ln = math.hypot(*seg)
        rel = pts[a + 1:b] - pts[a]
        dist = np.hypot(*(rel.T)) if ln == 0 else np.abs(rel[:, 0] * seg[1] - rel[:, 1] * seg[0]) / ln
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[a + 1 + k] = True
            stack.append((a, a + 1 + k))
            stack.append((a + 1 + k, b))
    return [[round(p[0], 5), round(p[1], 5)] for p in pts[keep]]


# ---------------------------------------------------------------- GCJ-02 -> WGS-84
# 高德 DataV 的行政边界是火星坐标，而高程、OSM 水系与景点坐标都是 WGS84，两者相差数百米，必须先转换
def _tlat(x, y):
    r = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
    r += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    r += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
    r += (160.0 * math.sin(y / 12.0 * math.pi) + 320.0 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
    return r


def _tlon(x, y):
    r = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
    r += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    r += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
    r += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
    return r


def wgs2gcj(lon, lat):
    a, ee = 6378245.0, 0.00669342162296594323
    dlat, dlon = _tlat(lon - 105.0, lat - 35.0), _tlon(lon - 105.0, lat - 35.0)
    radlat = lat / 180.0 * math.pi
    magic = 1 - ee * math.sin(radlat) ** 2
    sq = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((a * (1 - ee)) / (magic * sq) * math.pi)
    dlon = (dlon * 180.0) / (a / sq * math.cos(radlat) * math.pi)
    return lon + dlon, lat + dlat


def gcj2wgs(lon, lat):
    wlon, wlat = lon, lat
    for _ in range(4):
        glon, glat = wgs2gcj(wlon, wlat)
        wlon += lon - glon
        wlat += lat - glat
    return wlon, wlat


def conv_geom(geom):
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    out = [[[[round(v, 5) for v in gcj2wgs(p[0], p[1])] for p in ring] for ring in poly] for poly in polys]
    return {'type': geom['type'], 'coordinates': out if geom['type'] == 'MultiPolygon' else out[0]}


# ---------------------------------------------------------------- 行政边界（转 WGS84）
full = load('zhejiang_full.json')
outline = load('zhejiang_outline.json')
prefs = []
for f in full['features']:
    g = conv_geom(f['geometry'])
    prefs.append({'name': f['properties'].get('name', ''), 'geom': g, 'polys': polys_of(g)})
prov_geom = conv_geom(outline['features'][0]['geometry'])
prov = unary_union(polys_of(prov_geom)).buffer(0)
print('省域面积(度²)', round(prov.area, 4), '| 地市', len(prefs))

# ---------------------------------------------------------------- 高程
meta = json.load(open(os.path.join(DEM, 'tiles.json'), encoding='utf-8'))
Z, tx0, tx1, ty0, ty1 = meta['zoom'], meta['x0'], meta['x1'], meta['y0'], meta['y1']
MWID, MHEI = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
mosaic = np.zeros((MHEI, MWID), np.float32)
for t in meta['tiles']:
    a = np.asarray(Image.open(os.path.join(DEM, t['file'])).convert('RGB'), dtype=np.float32)
    mosaic[(t['y'] - ty0) * 256:(t['y'] - ty0 + 1) * 256, (t['x'] - tx0) * 256:(t['x'] - tx0 + 1) * 256] = \
        a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
n = 2 ** Z
print('高程拼图', mosaic.shape, 'min/max', float(mosaic.min()), float(mosaic.max()))


def lng_to_px(lng):
    return (np.asarray(lng) + 180.0) / 360.0 * n * 256 - tx0 * 256


def lat_to_py(lat):
    rad = np.radians(np.asarray(lat))
    return (1 - np.log(np.tan(rad) + 1 / np.cos(rad)) / np.pi) / 2 * n * 256 - ty0 * 256


def sample_dem(lngs, lats):
    """在经纬度网格上双线性采样原始高程"""
    px, py = lng_to_px(lngs), lat_to_py(lats)
    coords = np.array([np.repeat(py[:, None], len(px), 1), np.repeat(px[None, :], len(py), 0)])
    return ndimage.map_coordinates(mosaic, coords, order=1, mode='nearest')


tlng = BBOX['lng0'] + (np.arange(TW) + 0.5) * (BBOX['lng1'] - BBOX['lng0']) / TW
tlat = BBOX['lat1'] - (np.arange(TH) + 0.5) * (BBOX['lat1'] - BBOX['lat0']) / TH
dem_tex = sample_dem(tlng, tlat).astype(np.float32)
gx = np.arange(BBOX['lng0'], BBOX['lng1'] + 1e-9, STEP)
gy = np.arange(BBOX['lat0'], BBOX['lat1'] + 1e-9, STEP)

# ---------------------------------------------------------------- OSM 水系（面）
reach = prov.buffer(0.03)      # 只保留省域附近，省界以外反正不渲染
lake_raw, river_raw = [], []
ocean_raw = []
for f in osm('water'):
    if f['type'] != 3 or not f['rings']:
        continue
    if f['props'].get('class') == 'ocean':
        try:
            g = Polygon(f['rings'][0], f['rings'][1:])
            ocean_raw.append(g if g.is_valid else g.buffer(0))
        except Exception:
            pass
        continue
    if f['props'].get('class') == 'dock':
        continue
    try:
        g = Polygon(f['rings'][0], f['rings'][1:])
        if not g.is_valid:
            g = g.buffer(0)      # 瓦片切割后的环偶有自交/洞错位，先修补再合并
        if g.is_empty:
            continue
    except Exception:
        continue
    (river_raw if f['props'].get('class') == 'river' else lake_raw).append(g)
lake_u = shapely.union_all(lake_raw, grid_size=1e-6).intersection(reach).buffer(0)
river_u = shapely.union_all(river_raw, grid_size=1e-6).intersection(reach).buffer(0)
lake_parts = [p for p in geoms(lake_u) if p.geom_type == 'Polygon' and p.area * KM_LNG * KM_LAT >= 0.8]
river_parts = [p for p in geoms(river_u) if p.geom_type == 'Polygon' and p.area * KM_LNG * KM_LAT >= 0.05]
all_polys = lake_parts + river_parts
print('湖库 ≥0.8km²', len(lake_parts), '| 河面多边形', len(river_parts))
ocean_u = shapely.union_all(ocean_raw, grid_size=1e-6).intersection(Polygon.from_bounds(BBOX['lng0'], BBOX['lat0'], BBOX['lng1'], BBOX['lat1'])).buffer(0)
ocean_parts = [p for p in geoms(ocean_u) if p.geom_type == 'Polygon' and p.area > 1e-8 and not prov.buffer(-0.02).contains(p)]
print('海面多边形', len(ocean_parts), '| OSM data，不补画钱塘江河口线')

# ---------------------------------------------------------------- OSM 水系（线）：按名称合并、裁到省域
riv_buf = prov.buffer(0.01)
lines_by_name = collections.defaultdict(list)
for f in osm('waterway'):
    nm = f['props'].get('name')
    if not nm:
        continue
    for r in f['rings']:
        try:
            ls = LineString(r)
            if ls.length > 0:
                lines_by_name[nm].append(ls)
        except Exception:
            pass
rivers = []
for nm, ls in lines_by_name.items():
    try:
        merged = linemerge(unary_union(ls)).intersection(riv_buf)
    except Exception:
        continue
    parts = [g for g in geoms(merged) if g.geom_type == 'LineString' and g.length * KM_LAT >= 3.0]
    length = sum(g.length for g in parts) * KM_LAT
    if length >= 25:
        rivers.append({'name': nm, 'parts': parts, 'len': length})
rivers.sort(key=lambda r: -r['len'])
print('河道 ≥25km', len(rivers), '| 最长', [(r['name'], round(r['len'])) for r in rivers[:12]])

# ---------------------------------------------------------------- 水体命名
lake_tree, river_tree = STRtree(lake_parts), STRtree(river_parts)
lake_name = collections.defaultdict(collections.Counter)
for f in osm('water_name'):
    nm, r = f['props'].get('name'), f['rings'][0] if f['rings'] else None
    if not nm or not r:
        continue
    pt = LineString(r).interpolate(0.5, normalized=True) if f['type'] == 2 and len(r) >= 2 else Point(r[0])
    for i in lake_tree.query(pt, predicate='within'):
        lake_name[int(i)][nm] += 1
river_name = collections.defaultdict(collections.Counter)
for r in rivers:
    for g in r['parts']:
        cnt = max(2, int(g.length / 0.03))
        for k in range(cnt + 1):
            for i in river_tree.query(g.interpolate(k / cnt, normalized=True), predicate='within'):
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
    levels.append(float(np.median(sample_dem([q.x for q in shore], [q.y for q in shore]))))
ids = np.asarray(id_img)
inside = ids > 0
level_tex = np.asarray(levels, np.float32)[ids]
dem_cond = dem_tex.copy()
dem_cond[inside] = level_tex[inside]
# 岸线两侧各几个像素做羽化，避免水面与岸边之间出现生硬台阶
blur = ndimage.gaussian_filter(dem_cond, 1.5)
band = ndimage.binary_dilation(inside, iterations=3) & ~ndimage.binary_erosion(inside, iterations=4)
dem_cond[band] = blur[band]
ocean_img = Image.new('L', (TW, TH), 0)
for p in ocean_parts:
    draw_poly(ImageDraw.Draw(ocean_img), p, TW, TH, 255)
ocean_tex = np.asarray(ocean_img, np.float32) / 255.0
dem_cond[ocean_tex > 0.5] = 0
dem_cond = np.clip(dem_cond, 0, None)

# 网格高程：从修整后的纹理高程重采样，湖面保持平整
fx = (gx - BBOX['lng0']) / (BBOX['lng1'] - BBOX['lng0']) * TW - 0.5
fy = (BBOX['lat1'] - gy) / (BBOX['lat1'] - BBOX['lat0']) * TH - 0.5
gcoords = np.array([np.repeat(fy[:, None], len(fx), 1), np.repeat(fx[None, :], len(fy), 0)])
dem_grid = ndimage.gaussian_filter(ndimage.map_coordinates(dem_cond, gcoords, order=1, mode='nearest'), 0.9)
wet = ndimage.map_coordinates(inside.astype(np.float32), gcoords, order=0, mode='nearest') > 0.5
dem_grid = np.where(wet, ndimage.map_coordinates(level_tex, gcoords, order=0, mode='nearest'), dem_grid)
dem_grid = np.clip(dem_grid, 0, 32767)
hmax = float(dem_grid.max())
print('网格', dem_grid.shape, '最高', round(hmax, 1), 'm')

# ---------------------------------------------------------------- 分层设色（纯色，明暗交给着色器）


def ramp(v, stops):
    xs = np.array([s[0] for s in stops], dtype=np.float64)
    out = np.zeros(v.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(v, xs, [s[1][c] for s in stops])
    return out


stops = [
    (0, (36, 98, 94)), (25, (40, 114, 104)), (80, (48, 130, 108)), (180, (66, 144, 104)),
    (360, (98, 154, 102)), (650, (136, 154, 100)), (1000, (174, 158, 110)), (1400, (208, 180, 134)), (ELEV_MAX, (240, 220, 186))
]
# 高程瓦片难以完全保留孤立尖峰，色带按实际网格最高点等比压缩。
elev_scale = ELEV_MAX / hmax
stops = [(e * elev_scale, c) for e, c in stops]
dem_s = ndimage.gaussian_filter(dem_cond, 1.0)
rgb = ramp(np.clip(dem_s, 0, hmax), stops)

# 地市细微色差
idx_img = Image.new('L', (TW, TH), 0)
for i, p in enumerate(prefs):
    for g in p['polys']:
        draw_poly(ImageDraw.Draw(idx_img), g, TW, TH, i + 1)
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
    draw_poly(ImageDraw.Draw(pm), g, TW * SS, TH * SS, 255)
water_tex = np.asarray(wm.resize((TW, TH), Image.BILINEAR), np.float32) / 255.0
prov_tex = np.asarray(pm.resize((TW, TH), Image.BILINEAR), np.float32) / 255.0
water_tex = np.maximum(water_tex * np.clip(ndimage.gaussian_filter(prov_tex, 1.2), 0, 1), ocean_tex)
mask = np.zeros((TH, TW, 3), np.uint8)
mask[..., 0] = np.clip(prov_tex * 255, 0, 255).astype(np.uint8)
mask[..., 1] = np.clip(water_tex * 255, 0, 255).astype(np.uint8)
Image.fromarray(mask, 'RGB').save(os.path.join(BUILD, 'mask.png'), optimize=True)


def resize_f(a, w, h):
    return np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize((w, h), Image.BILINEAR), np.float32)


def normals(d, ex):
    """由高程算场景坐标系下的法线 x/z 分量；ex 为额外的起伏放大倍数"""
    k = (RELIEF / hmax) * ex
    ux = (BBOX['lng1'] - BBOX['lng0']) * COS * SCALE / d.shape[1]
    uz = (BBOX['lat1'] - BBOX['lat0']) * SCALE / d.shape[0]
    dydx = np.gradient(d, axis=1) * k / ux
    dydz = np.gradient(d, axis=0) * k / uz        # 行号向南增大，即 +z
    nrm = np.sqrt(dydx ** 2 + 1.0 + dydz ** 2)
    return -dydx / nrm, -dydz / nrm, nrm


# ---------------------------------------------------------------- 法线贴图：R/G = 法线 x/z，B = 大尺度柔和阴影
dem_n = ndimage.gaussian_filter(resize_f(dem_cond, NW, NH), 0.8)
nx, nz, _ = normals(dem_n, 1.0)
water_n = resize_f(water_tex, NW, NH)[..., None]
nx, nz = nx * (1.0 - water_n[:, :, 0]), nz * (1.0 - water_n[:, :, 0])
bx, bz, bn = normals(ndimage.gaussian_filter(dem_n, 5.0), 1.6)
shade = 0.5 + 0.5 * (bx * LIGHT[0] - bz * LIGHT[1] + 1.0 / bn * LIGHT[2])   # bz 朝南为正，北向光取负
shade = np.clip(0.70 + 0.40 * np.clip(shade, 0, 1), 0.70, 1.10)
normal = np.zeros((NH, NW, 3), np.uint8)
normal[..., 0] = np.clip((nx * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)
normal[..., 1] = np.clip((nz * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)
normal[..., 2] = np.clip((shade - 0.70) / 0.40 * 255, 0, 255).astype(np.uint8)
Image.fromarray(normal, 'RGB').save(os.path.join(BUILD, 'normal.jpg'), quality=84, subsampling=0, optimize=True)

# ---------------------------------------------------------------- 矢量导出
province_rings = [simplify(r) for r in rings_of(prov_geom)]
pref_out = [{'name': p['name'], 'rings': [simplify(r, 0.004) for r in rings_of(p['geom'])]} for p in prefs]
RIVER_TIER = {
    1: ['钱塘江', '富春江', '瓯江'],
    2: ['曹娥江', '甬江', '椒江', '飞云江', '鳌江', '兰江', '衢江', '婺江', '金华江', '浦阳江', '苕溪', '京杭运河', '大运河'],
    3: ['新安江', '分水江', '寿昌江', '江山港', '常山港', '马金溪', '乌溪江', '灵山江', '松阴溪', '好溪', '大溪', '小溪', '楠溪江', '永安溪', '始丰溪', '灵江', '奉化江', '余姚江'],
}
tier_of = {nm: t for t, nms in RIVER_TIER.items() for nm in nms}
river_out = []
for r in rivers[:170]:
    if r['len'] < 28:
        continue
    river_out.append({
        'name': r['name'], 'tier': tier_of.get(r['name'], 3 if r['len'] < 90 else 2), 'len': round(r['len']),
        'lines': [[[round(c[0], 5), round(c[1], 5)] for c in g.simplify(0.0012).coords] for g in r['parts']],
    })

# 河名标注：取最长一段的中点，以及中点两侧的两个端点（渲染时按两端点的屏幕方向旋转，保证从左往右读）
river_labels = []
for r in rivers:
    if r['name'] not in tier_of:
        continue
    g = max(r['parts'], key=lambda q: q.length)
    a, b, m = g.interpolate(0.46, normalized=True), g.interpolate(0.54, normalized=True), g.interpolate(0.5, normalized=True)
    river_labels.append({'text': r['name'], 'tier': tier_of[r['name']], 'lng': round(m.x, 5), 'lat': round(m.y, 5), 'a': [round(a.x, 5), round(a.y, 5)], 'b': [round(b.x, 5), round(b.y, 5)]})

lake_out = []
for i, p in enumerate(lake_parts):
    area = p.area * KM_LNG * KM_LAT
    nm = lake_name[i].most_common(1)[0][0] if lake_name[i] else ''
    c = p.representative_point()
    if area >= 8 and nm and prov.contains(c):
        lake_out.append({'name': nm, 'lng': round(c.x, 5), 'lat': round(c.y, 5), 'area': round(area)})
for i, p in enumerate(river_parts):
    nm = river_name[i].most_common(1)[0][0] if river_name[i] else ''
    # 已有河道线标注的干流不再给河面多边形重复起名
    if p.area * KM_LNG * KM_LAT >= 20 and nm and nm not in tier_of:
        c = p.representative_point()
        if prov.contains(c):
            lake_out.append({'name': nm, 'lng': round(c.x, 5), 'lat': round(c.y, 5), 'area': round(p.area * KM_LNG * KM_LAT)})
lake_out.sort(key=lambda l: -l['area'])
# 太湖与杭州湾直接取本目录 OSM water_name 的点或线中点；不虚构海域地名。
for target in ('太湖', '杭州湾'):
    rows = []
    for f in osm('water_name'):
        r = f['rings'][0] if f['rings'] else []
        if f['props'].get('name') != target or not r:
            continue
        line = LineString(r) if len(r) > 1 else Point(r[0])
        m = line.interpolate(0.5, normalized=True) if len(r) > 1 else line
        if BBOX['lng0'] <= m.x <= BBOX['lng1'] and BBOX['lat0'] <= m.y <= BBOX['lat1']:
            rows.append((line.length, m))
    if rows:
        m = max(rows, key=lambda x: x[0])[1]
        lake_out.append({'name': target, 'lng': round(m.x,5), 'lat': round(m.y,5), 'area': 0, 'source': 'OSM water_name'})

# 山峰：名山主峰优先（游客认得的名字），再用高程补位；彼此至少相距 9 km
# 本省名山仅在 OSM 确有同名高程点时输出，不用假定经纬度补造。
FAMOUS = [
    ('天目山', '西天目山', 1506),
    ('黄茅尖', '黄茅尖', 1929)
]
near_prov = prov.buffer(0.02)      # 允许界山主峰落在省界外少量距离
seen, cands = set(), []
for f in osm('mountain_peak'):
    nm, ele, r = f['props'].get('name'), f['props'].get('ele'), f['rings'][0] if f['rings'] else None
    if not nm or ele is None or not r:
        continue
    try:
        ele = float(ele)
    except (TypeError, ValueError):
        continue
    key = (nm, round(r[0][0], 4), round(r[0][1], 4))
    if key in seen or not near_prov.contains(Point(r[0][0], r[0][1])):
        continue
    seen.add(key)
    cands.append((ele, nm, r[0][0], r[0][1]))
cands.sort(reverse=True)
peaks = []
for label, nm, official in FAMOUS:
    rows = [c for c in cands if c[1] == nm]
    if rows:
        ele, _, lng, lat = min(rows, key=lambda c: abs(c[0] - official))
        peaks.append({'name': label, 'ele': ele, 'lng': round(lng, 5), 'lat': round(lat, 5)})
for ele, nm, lng, lat in cands:
    if len(peaks) >= 14 or ele < 1100:
        break
    if all(math.hypot((lng - q['lng']) * KM_LNG, (lat - q['lat']) * KM_LAT) >= 12.0 for q in peaks):
        peaks.append({'name': nm, 'ele': int(round(ele)), 'lng': round(lng, 5), 'lat': round(lat, 5)})
print('山峰', [(p['name'], p['ele']) for p in peaks])

# 城市：地级与直管行政单元取 OSM 行政中心点，县级取县城/县级市。
PREF_SEATS = ['杭州', '宁波', '温州', '嘉兴', '湖州', '绍兴', '金华', '衢州', '舟山', '台州', '丽水']
places = collections.defaultdict(list)
for feature in osm('place'):
    nm,r=feature['props'].get('name'),feature['rings'][0][0] if feature['rings'] and feature['rings'][0] else None
    if nm and r:
        places[nm].append((feature['props'].get('capital') or 0,feature['props'].get('class'),r[0],r[1]))
cities = []
for nm in PREF_SEATS:
    candidates = places.get(nm + '市', []) + places.get(nm, [])
    rows = [x for x in candidates if x[1] in ('city', 'town') and prov.contains(Point(x[2], x[3]))]
    rows.sort(key=lambda x: (x[1] != 'city', -x[0]))
    if not rows:
        sys.exit('OSM 缺少地级驻地：' + nm)
    cities.append({'name': nm, 'lng': round(rows[0][2], 5), 'lat': round(rows[0][3], 5), 'level': 1})
COUNTY_SEATS = ['桐乡', '海宁', '嘉善', '德清', '长兴', '安吉', '淳安', '建德', '桐庐', '慈溪', '余姚', '象山', '宁海', '奉化', '临海', '温岭', '仙居', '永嘉', '乐清', '江山', '龙游', '浦江', '兰溪', '东阳', '义乌', '缙云', '云和', '松阳']
for nm in COUNTY_SEATS:
    rows = [x for suf in ('县', '市') for x in places.get(nm + suf, []) if x[1] in ('city', 'town') and prov.contains(Point(x[2], x[3]))]
    rows.sort(key=lambda x: (x[0] != 6, x[1] != 'city'))
    if rows:
        cities.append({'name': nm, 'lng': round(rows[0][2], 5), 'lat': round(rows[0][3], 5), 'level': 2})

# 景点主配置定义站点与图层，事实文件只补充内容；不回退到任何外省数据。
facts_rows = load_json('research', 'facts.json').get('items', [])
if not isinstance(facts_rows, list):
    sys.exit('research/facts.json 的 items 必须是数组')
facts = {it['id']: it for it in facts_rows if isinstance(it, dict) and it.get('id')}
_cfg = load_json('data', 'attractions.json')
ATTRACTIONS = _cfg.get('attractions', _cfg.get('sites'))
TIER_META, TOUR_ORDER = _cfg['tiers'], _cfg['order']
TIER_META = {k: dict(v, label=v.get('label') or v.get('name', k), desc=v.get('desc') or '推荐目的地') for k, v in TIER_META.items()}
if not isinstance(ATTRACTIONS, list) or len(ATTRACTIONS) != EXPECTED_STATIONS:
    sys.exit('data/attractions.json 必须在 attractions/sites 中定义 20 站')
ids = [a['id'] for a in ATTRACTIONS]
if any(a.get('lng') is None or a.get('lat') is None for a in ATTRACTIONS):
    sys.exit('站点主配置仍含未初始化坐标，必须由 research/coords.json 核验覆盖')
if len(set(ids)) != EXPECTED_STATIONS or set(TOUR_ORDER) != set(ids) or len(TOUR_ORDER) != EXPECTED_STATIONS:
    sys.exit('20 站 id 或 order 不完整/有重复')

selected = load_json('photos', 'selected.json')
if isinstance(selected, list):
    selected = {x.get('id'): x for x in selected if isinstance(x, dict) and x.get('id')}
if isinstance(selected, dict) and isinstance(selected.get('items'), list):
    selected = {x.get('id'): x for x in selected['items'] if isinstance(x, dict) and x.get('id')}
if not isinstance(selected, dict):
    sys.exit('photos/selected.json 必须是 id->照片信息对象或照片对象数组')

# coords.json 为合并后的核验覆盖：{id,name_zh,city,lat,lng,coordSource,notes}。
coord_rows = load_json('research', 'coords.json')
if isinstance(coord_rows, dict):
    coord_rows = coord_rows.get('items', coord_rows.get('coords', []))
if not isinstance(coord_rows, list):
    sys.exit('coords.json 必须是坐标对象数组')
coords = {}
for row in coord_rows:
    if not isinstance(row, dict) or not row.get('id'):
        sys.exit('coords.json 出现无效条目')
    try:
        lng, lat = float(row['lng']), float(row['lat'])
    except (KeyError, TypeError, ValueError):
        sys.exit('coords.json 坐标缺失或无效：' + str(row.get('id')))
    if not (BBOX['lng0'] <= lng <= BBOX['lng1'] and BBOX['lat0'] <= lat <= BBOX['lat1']):
        sys.exit('coords.json 坐标超出浙江 BBOX：' + str(row['id']))
    c = dict(row)
    c['lng'], c['lat'] = lng, lat
    coords[row['id']] = c

if set(coords) != set(ids):
    sys.exit('coords.json 与本省20站ID必须一一对应，缺失=' + str(sorted(set(ids)-set(coords))))
attractions = []
for a in ATTRACTIONS:
    f = facts.get(a['id'])
    if not f:
        sys.exit('research/facts.json 缺站：' + a['id'])
    lat = f.get('lat', a.get('lat'))
    lng = f.get('lng', a.get('lng'))
    if lat is None or lng is None:
        sys.exit('景点缺少配置坐标：' + a['id'])
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        sys.exit('景点坐标无效：' + a['id'])
    coord_source = f.get('coordSource') or a.get('coordSource') or '景点主配置/事实资料（WGS84，已核验）'
    coord_notes = f.get('coordNotes') or f.get('coordAccuracy') or a.get('coordNotes') or a.get('coordAccuracy') or 'WGS84；来自景点主配置/事实资料，构建时已校验浙江范围'
    if a['id'] in coords:
        c = coords[a['id']]
        lat, lng = c['lat'], c['lng']
        a = dict(a, city=c.get('city', a.get('city', '')))
        coord_source = (c.get('coordSource') or coord_source) + '；coords.json 核验覆盖（WGS84）'
        coord_notes = c.get('coordNotes') or c.get('notes') or coord_notes
    if not (BBOX['lat0'] <= lat <= BBOX['lat1'] and BBOX['lng0'] <= lng <= BBOX['lng1']):
        sys.exit('景点坐标超出浙江 BBOX：' + a['id'])
    ph = selected.get(a['id'])
    if not isinstance(ph, dict):
        sys.exit('photos/selected.json 缺站或条目无效：' + a['id'])
    filename = ph.get('file', ph.get('filename', ph.get('path')))
    if isinstance(filename, str) and filename.startswith('photos/final/'):
        filename = filename.removeprefix('photos/final/')
    if not isinstance(filename, str) or os.path.basename(filename) != filename or not filename:
        sys.exit('照片必须是本省 photos/final 的直接子文件或受限相对路径：' + a['id'])
    src = os.path.join(PHOTOS, 'final', filename)
    if not os.path.isfile(src):
        sys.exit('照片文件缺失：' + src)
    if not ph.get('checked') or not ph.get('page') or not ph.get('artist') or not ph.get('license'):
        sys.exit('照片对应性/来源/作者/授权信息未完成：' + a['id'])
    photo = None
    if ph:
            im = Image.open(src).convert('RGB')
            w, h = im.size
            if w < 400 or h < 400:
                sys.exit('照片长宽均需不低于400px：' + a['id'])
            if w / h > 2.0:  # 超宽全景：居中裁成 16:10，避免详情页过度放大
                nw = int(h * 16 / 10)
                left = max(0, (w - nw) // 2)
                im = im.crop((left, 0, left + nw, h))
                w, h = im.size
                ph = dict(ph)
                ph['note'] = (ph.get('note', '') + '；全景图已居中裁切').strip('；')
            mx = 760
            if w < h and h > 960:
                w, h = int(w * 960 / h), 960
                im = im.resize((w, h), Image.LANCZOS)
            elif max(w, h) > mx:
                s = mx / max(w, h)
                im = im.resize((int(w * s), int(h * s)), Image.LANCZOS)
            out = os.path.join(BUILD, 'photos', a['id'] + '.jpg')
            im.save(out, quality=76, optimize=True)
            photo = {
                'file': 'photos/' + a['id'] + '.jpg',
                'w': im.size[0], 'h': im.size[1],
                'title': ph.get('title', ''), 'artist': ph.get('artist', ''),
                'license': ph.get('license', ''), 'page': ph.get('page', ''),
                'desc': ph.get('desc', ''), 'note': ph.get('note', '')
            }

    if photo is None:
        sys.exit('照片处理失败：' + a['id'])
    practical = dict(f.get('practical') or {})
    practical.setdefault('ticket', f.get('ticket', ''))
    practical.setdefault('booking', f.get('booking', practical.get('ticket', '')))
    practical.setdefault('hours', f.get('hours', ''))
    practical.setdefault('transport', f.get('transport', ''))
    practical.setdefault('bestSeason', f.get('best_time', ''))
    practical.setdefault('duration', f.get('duration', ''))
    attractions.append({
        'id': a['id'], 'name': a['name'], 'tier': a['tier'], 'city': c.get('city', a.get('city', f.get('city', ''))) if a['id'] in coords else f.get('city', a['city']),
        'county': f.get('county', ''), 'lat': lat, 'lng': lng,
        'coordSource': coord_source,
        'coordNotes': coord_notes,
        'coordAccuracy': coord_notes,
        'booking': practical['booking'],
        'level': ('' if str(f.get('level', '')).startswith('未核实') else f.get('level', '')),
        'summary': f.get('summary', ''), 'highlights': f.get('highlights', []),
        'tips': f.get('tips', []), 'practical': practical,
        'sources': f.get('sources', []), 'photo': photo
    })

# ---------------------------------------------------------------- 底图预览（不打包，供人工核对）
# 按 2048 全分辨率合成，再存一张整图和两张局部图；用系统雅黑显示中文，默认点阵字体没有汉字
from PIL import ImageFont
try:
    FONT = lambda sz: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', sz)
except OSError:
    FONT = lambda sz: ImageFont.load_default()
pv = rgb.astype(np.float32) * resize_f(shade, TW, TH)[..., None]
wm_f, pm_f = water_tex[..., None], prov_tex[..., None]
pv = pv * (1 - wm_f) + np.array([46, 132, 170], np.float32) * wm_f
pv = pv * pm_f + np.array([16, 28, 40], np.float32) * (1 - pm_f)
pim = Image.fromarray(np.clip(pv, 0, 255).astype(np.uint8))
pd_ = ImageDraw.Draw(pim)
for p in pref_out:
    for ring in p['rings']:
        pd_.line([l2p(q[0], q[1], TW, TH) for q in ring], fill=(200, 232, 240), width=2)
for r in river_out:
    for line in r['lines']:
        pd_.line([l2p(q[0], q[1], TW, TH) for q in line], fill=(84, 196, 236), width={1: 5, 2: 3, 3: 2}[r['tier']])
for ring in province_rings:
    pd_.line([l2p(q[0], q[1], TW, TH) for q in ring], fill=(245, 252, 255), width=6)
for c in cities:
    x, y = l2p(c['lng'], c['lat'], TW, TH)
    r1 = 6 if c['level'] == 1 else 4
    pd_.ellipse([x - r1, y - r1, x + r1, y + r1], fill=(255, 220, 120) if c['level'] == 1 else (200, 200, 200))
    pd_.text((x + 9, y - 12), c['name'], fill=(255, 235, 170) if c['level'] == 1 else (215, 225, 230), font=FONT(22 if c['level'] == 1 else 17))
for p in peaks:
    x, y = l2p(p['lng'], p['lat'], TW, TH)
    pd_.polygon([(x, y - 12), (x - 10, y + 7), (x + 10, y + 7)], fill=(255, 255, 255))
    pd_.text((x + 13, y - 10), f"{p['name']} {p['ele']}", fill=(255, 255, 255), font=FONT(18))
for l in lake_out[:20]:
    x, y = l2p(l['lng'], l['lat'], TW, TH)
    pd_.text((x, y), l['name'], fill=(200, 236, 255), font=FONT(18))
for l in river_labels:
    x, y = l2p(l['lng'], l['lat'], TW, TH)
    pd_.text((x, y), l['text'], fill=(150, 222, 250), font=FONT(18))
for a in attractions:
    x, y = l2p(a['lng'], a['lat'], TW, TH)
    pd_.ellipse([x - 8, y - 8, x + 8, y + 8], outline=(255, 194, 75), width=3)
    pd_.text((x + 11, y + 2), a['name'], fill=(255, 255, 255), font=FONT(19))
pim.resize((1100, int(1100 * TH / TW)), Image.LANCZOS).save(os.path.join(BUILD, 'preview_basemap.jpg'), quality=88)
for name, (lo0, la0, lo1, la1) in {'preview_south.jpg': (118.8, 27.0, 121.5, 29.3), 'preview_north.jpg': (119.5, 29.3, 122.8, 31.4)}.items():
    box = (int(l2p(lo0, la1, TW, TH)[0]), int(l2p(lo0, la1, TW, TH)[1]), int(l2p(lo1, la0, TW, TH)[0]), int(l2p(lo1, la0, TW, TH)[1]))
    pim.crop(box).save(os.path.join(BUILD, name), quality=88)

# ---------------------------------------------------------------- 输出
h16 = dem_grid.astype(np.int16)
data = {
    'bbox': BBOX,
    'sea': {'componentPolygons': len(ocean_parts), 'source': '本目录OpenFreeMap/OSM water.class=ocean几何以水面mask在网格零高程渲染；不是测深图；不虚构钱塘江河口多边形'},
    'grid': {
        'nx': int(len(gx)), 'ny': int(len(gy)), 'step': STEP,
        'lng0': BBOX['lng0'], 'lat0': BBOX['lat0'],
        'hmax': hmax,
        'heights': base64.b64encode(h16.tobytes()).decode('ascii')
    },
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
        'boundary': '高德地图 DataV.GeoAtlas（省/地市行政边界，已转 WGS84）',
      'dem': 'Mapzen Terrarium（AWS Open Data）；SRTM/USGS；海域背景ETOPO1/DOC-NOAA-NESDIS-NCEI；非逐像素精确测绘',
        'water': '© OpenStreetMap 贡献者（ODbL）；OSM/Wikidata 等坐标数据源已核验；河流、湖泊、山峰与城市位置经 OpenFreeMap 矢量瓦片提取',
        'coordinates': 'OSM/Wikidata 等坐标数据源已核验；行政边界由 GCJ-02 迭代转换为 WGS84',
        'photo': '真实实拍；逐张看图只核验地点、画面、来源及许可证据；授权未确认者明确标注，不视为开放再利用许可'
    }
}
json.dump(data, open(os.path.join(BUILD, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for fn in ('terrain.jpg', 'normal.jpg', 'mask.png', 'data.json'):
    print(fn, os.path.getsize(os.path.join(BUILD, fn)) // 1024, 'KB')
print('河流', len(river_out), '河名', len(river_labels), '湖名', len(lake_out), '| 有照片的景点', sum(1 for a in attractions if a['photo']), '/', len(attractions))
if len(attractions) != EXPECTED_STATIONS or any(not a['photo'] for a in attractions):
    sys.exit('必须输出 20 站且每站有照片')
