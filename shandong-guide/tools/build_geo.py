# -*- coding: utf-8 -*-
"""处理山东地理数据：
  1. 高德 DataV 边界 GCJ-02 -> WGS84；
  2. 用 OpenStreetMap 的海陆边界修正沿海轮廓（陆上省界/市界保持高德数据不动），补上近海岛屿；
  3. 栅格化陆地/海域掩膜，烘焙地形颜色贴图（纯色，明暗交给着色器）、法线贴图与高程贴图；
  4. 整理河流、湖泊、山峰数据，输出 osm_extra.json 供前端画贴地河流与地名。
输入: data/geo/*.json、data/terrain/dem.npy、data/geo/osm_*.json（node ../../tools/fetch_water.mjs 生成）
输出: data/tex/{color.jpg, normal.jpg, height.png}、data/geo/{shandong_wgs84.json, osm_extra.json}
"""
import collections, json, math, os
import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, "data", "geo")
TEX = os.path.join(ROOT, "data", "tex")
os.makedirs(TEX, exist_ok=True)
LON0, LON1, LAT0, LAT1 = 114.6, 123.0, 34.2, 38.8
W, H = 2048, 1396
SS = 2
CENTER_LAT = 36.5
KM_LNG = 111.32 * math.cos(math.radians(CENTER_LAT))
KM_LAT = 110.9
HMAX = 1600.0            # 高程贴图量程（米）
K_ELEV = 4.5             # 1600 m 对应的场景高度，与 src/config.js 的 kElev 一致
WORLD_W, WORLD_H = (LON1 - LON0) * math.cos(math.radians(CENTER_LAT)) * 10.5, (LAT1 - LAT0) * 10.5
# 西北来光：(x 东, y 北, 上)。山东的 scene.js 里 uLightDir 也是西北向
LIGHT = (math.sin(math.radians(315)) * math.cos(math.radians(48)), math.cos(math.radians(315)) * math.cos(math.radians(48)), math.sin(math.radians(48)))


# ---------- GCJ-02 -> WGS-84 ----------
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


def conv_ring(ring):
    return [[round(v, 5) for v in gcj2wgs(pt[0], pt[1])] for pt in ring]


def conv_geom(geom):
    t = geom["type"]
    if t == "Polygon":
        return {"type": "Polygon", "coordinates": [conv_ring(r) for r in geom["coordinates"]]}
    if t == "MultiPolygon":
        return {"type": "MultiPolygon", "coordinates": [[conv_ring(r) for r in poly] for poly in geom["coordinates"]]}
    raise ValueError(t)


def polys_of(geom):
    return [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]


def geoms(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and not p.is_empty]


def to_shapely(geom):
    """GeoJSON 多边形 -> shapely（带洞，修补自交）"""
    return unary_union([Polygon(p[0], p[1:]).buffer(0) for p in polys_of(geom)]).buffer(0)


def gj_poly(g, tol=0.0004):
    """shapely 多边形 -> 抽稀后的 GeoJSON（只保留外环）"""
    rings = []
    for p in geoms(g.simplify(tol)):
        if p.exterior.length:
            rings.append([[round(x, 5), round(y, 5)] for x, y in p.exterior.coords])
    if not rings:
        return None
    return {"type": "Polygon", "coordinates": [rings[0]]} if len(rings) == 1 else {"type": "MultiPolygon", "coordinates": [[r] for r in rings]}


def to_px(ring):
    return [((lo - LON0) / (LON1 - LON0) * W * SS, (LAT1 - la) / (LAT1 - LAT0) * H * SS) for lo, la in ring]


def raster(geom, w=W, h=H):
    """多边形 -> w×h 的 0..1 掩膜（先按 SS 倍超采样再缩小，边缘抗锯齿）"""
    im = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(im)
    for poly in polys_of(geom):
        d.polygon([(x * w / W, y * h / H) for x, y in to_px(poly[0])], fill=255)
        for hole in poly[1:]:
            d.polygon([(x * w / W, y * h / H) for x, y in to_px(hole)], fill=0)
    return im.resize((w, h), Image.LANCZOS)


def blur(a, sigma):
    r = max(1, int(sigma * 3))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2).astype(np.float32)
    k /= k.sum()
    out = np.zeros_like(a, dtype=np.float32)
    for i, wv in enumerate(k):
        out += wv * np.roll(a, i - r, axis=0)
    out2 = np.zeros_like(out)
    for i, wv in enumerate(k):
        out2 += wv * np.roll(out, i - r, axis=1)
    return out2


def ramp(v, stops):
    xs = np.array([s[0] for s in stops], dtype=np.float32)
    cols = np.array([s[1] for s in stops], dtype=np.float32)
    out = np.zeros(v.shape + (3,), dtype=np.float32)
    for c in range(3):
        out[..., c] = np.interp(v, xs, cols[:, c])
    return out


def load(name):
    return json.load(open(os.path.join(GEO, name), encoding="utf-8"))


def osm(name):
    fp = os.path.join(GEO, "osm_" + name + ".json")
    return json.load(open(fp, encoding="utf-8"))["features"] if os.path.exists(fp) else []


def norm(d, ex):
    """由高程算场景坐标系（x 东、z 南）下的法线 x/z 分量；ex 为额外的起伏放大倍数"""
    k = K_ELEV / HMAX * ex
    ux, uz = WORLD_W / d.shape[1], WORLD_H / d.shape[0]
    dydx = np.gradient(d, axis=1) * k / ux
    dydz = np.gradient(d, axis=0) * k / uz
    n = np.sqrt(dydx ** 2 + 1.0 + dydz ** 2)
    return -dydx / n, -dydz / n, n


_T0 = [None]


def tick(msg):
    import time
    now = time.time()
    print("[%6.1fs] %s" % (now - (_T0[0] or now), msg), flush=True)
    _T0[0] = _T0[0] or now


def main():
    bbox_poly = box(LON0, LAT0, LON1, LAT1)

    # ---------- OSM 水面：海、内陆湖库、河面 ----------
    sea_raw, lake_raw, river_raw = [], [], []
    for f in osm("water"):
        if f["type"] != 3 or not f["rings"]:
            continue
        try:
            g = Polygon(f["rings"][0], f["rings"][1:])
            if not g.is_valid:
                g = g.buffer(0)
            if g.is_empty:
                continue
        except Exception:
            continue
        cls = f["props"].get("class", "lake")
        (river_raw if cls == "river" else lake_raw if cls in ("lake", "pond") else sea_raw).append(g)
    sea = shapely.union_all(sea_raw, grid_size=1e-6).intersection(bbox_poly).buffer(0)
    dry = bbox_poly.difference(sea)
    inland = shapely.union_all(lake_raw, grid_size=1e-6).buffer(0)
    river_poly = shapely.union_all(river_raw, grid_size=1e-6).buffer(0)
    tick("OSM 水面合并完成")
    print("OSM 水面: 海 %.0f km², 内陆湖库 %.0f km², 河面 %.0f km²" % (sea.area * KM_LNG * KM_LAT, inland.area * KM_LNG * KM_LAT, river_poly.area * KM_LNG * KM_LAT))

    near_sea = sea.buffer(0.3)          # 预先算好缓冲区：海陆多边形很复杂，不能放进循环里反复求
    sea_rim = sea.buffer(0.05)

    def refine_coast(poly):
        """陆上边界保持原样，只把靠海的那一段换成 OSM 的海陆边界
        （高德轮廓是 1.5 km 量级的抽稀，近景呈台阶状）"""
        poly = poly.buffer(0)
        if not poly.intersects(near_sea):
            return poly
        land_border = poly.boundary.difference(sea_rim)             # 离海 5 km 以外的界线 = 陆上界线
        keep = land_border.buffer(0.05)                              # 其两侧 5 km 内不动，避免把邻省陆地并进来
        grow = poly.buffer(0.06).difference(poly)
        fixed = poly.difference(sea)
        fixed = fixed.union(dry.intersection(grow).difference(keep))
        return fixed.buffer(0)

    tick("# ---------- 高德边界（转 WGS8")
    # ---------- 高德边界（转 WGS84）----------
    full = load("370000_full.json")
    cities = []
    for f in full["features"]:
        p = f["properties"]
        g = conv_geom(f["geometry"])
        c = gcj2wgs(p["center"][0], p["center"][1])
        cen = gcj2wgs(p["centroid"][0], p["centroid"][1])
        cities.append({"name": p["name"], "adcode": p["adcode"], "center": [round(c[0], 5), round(c[1], 5)],
                       "centroid": [round(cen[0], 5), round(cen[1], 5)], "geometry": g})
    nbs = []
    for code, nm in (("130000", "河北省"), ("410000", "河南省"), ("340000", "安徽省"), ("320000", "江苏省")):
        d = load(code + ".json")
        g = conv_geom(d["features"][0]["geometry"])
        nbs.append({"name": nm, "geometry": g})

    tick("# 沿海修正：各市分别修正后合并成省域；邻省同样")
    # 沿海修正：各市分别修正后合并成省域；邻省同样修正海岸
    city_fixed = [refine_coast(to_shapely(c["geometry"])) for c in cities]
    sd_poly = unary_union(city_fixed).buffer(0)
    nb_fixed = [refine_coast(to_shapely(n["geometry"])) for n in nbs]
    nb_union = unary_union(nb_fixed).buffer(0)
    tick("# 近海岛屿：OSM 陆地里")
    # 近海岛屿：OSM 陆地里不贴图幅边、离省界 25 km 内、不属于邻省的岛屿并入山东（长岛列岛等）
    islands = []
    offshore = sd_poly.buffer(0.25)
    shapely.prepare(offshore)
    shapely.prepare(nb_union)
    for p in geoms(dry):
        b = p.bounds
        if b[0] <= LON0 + 1e-6 or b[1] <= LAT0 + 1e-6 or b[2] >= LON1 - 1e-6 or b[3] >= LAT1 - 1e-6:
            continue
        if p.area * KM_LNG * KM_LAT >= 0.25 and p.within(offshore) and not p.intersects(nb_union):
            islands.append(p)
    sd_poly = unary_union([sd_poly] + islands).buffer(0)
    nb_union = nb_union.difference(sd_poly).buffer(0)
    tick("for c, g in zip(cities, ")
    for c, g in zip(cities, city_fixed):
        c["geometry"] = gj_poly(g, 0.0004)
    outline = gj_poly(sd_poly, 0.0003)
    print("修正后省界外环点数", sum(len(r) for poly in polys_of(outline) for r in poly),
          "| 并入岛屿", len(islands), [round(p.area * KM_LNG * KM_LAT, 1) for p in sorted(islands, key=lambda q: -q.area)[:8]], "km²")

    tick("# ---------- 掩膜 --------")
    # ---------- 掩膜 ----------
    sd = np.asarray(raster(mapping(sd_poly)), np.float32) / 255.0
    nb = np.zeros((H, W), np.float32)
    for g in nb_fixed:
        nb = np.maximum(nb, np.asarray(raster(mapping(g)), np.float32) / 255.0)
    nb = np.clip(nb - sd, 0, 1)
    land = np.maximum(sd, nb)
    print("land ratio", float(land.mean()), "sd", float(sd.mean()), "nb", float(nb.mean()))

    tick("# ---------- 高程 --------")
    # ---------- 高程 ----------
    dem_raw = np.load(os.path.join(ROOT, "data", "terrain", "dem.npy"))
    dem_s = blur(np.clip(dem_raw, 0, None).astype(np.float32), 1.1)

    def dem_at(pts):
        xs = np.clip((np.array([q.x for q in pts]) - LON0) / (LON1 - LON0) * W - 0.5, 0, W - 1.001)
        ys = np.clip((LAT1 - np.array([q.y for q in pts])) / (LAT1 - LAT0) * H - 0.5, 0, H - 1.001)
        x0, y0 = xs.astype(int), ys.astype(int)
        fx, fy = xs - x0, ys - y0
        return (dem_s[y0, x0] * (1 - fx) + dem_s[y0, x0 + 1] * fx) * (1 - fy) + (dem_s[y0 + 1, x0] * (1 - fx) + dem_s[y0 + 1, x0 + 1] * fx) * fy

    tick("# ---------- 湖库：≥1 km²，取")
    # ---------- 湖库：≥1 km²，取名称与岸边水位 ----------
    reach = sd_poly.buffer(0.02)
    # 2 km² 以内的坑塘在这个比例尺上只有几个像素，不值得为它们建网格和坐标
    lake_parts = sorted([p for p in geoms(inland.intersection(reach).buffer(0)) if p.area * KM_LNG * KM_LAT >= 2.0], key=lambda q: -q.area)
    lake_tree = STRtree(lake_parts)
    lake_name = collections.defaultdict(collections.Counter)
    for f in osm("water_name"):
        nm, r = f["props"].get("name"), f["rings"][0] if f["rings"] else None
        if not nm or not r:
            continue
        pt = LineString(r).interpolate(0.5, normalized=True) if f["type"] == 2 and len(r) >= 2 else Point(r[0])
        for i in lake_tree.query(pt, predicate="within"):
            lake_name[int(i)][nm] += 1
    lake_img = Image.new("I", (W, H), 0)
    d0 = ImageDraw.Draw(lake_img)
    lakes = []
    for i, p in enumerate(lake_parts):
        cnt = max(8, int(p.exterior.length / 0.004))
        level = float(np.median(dem_at([p.exterior.interpolate(k / cnt, normalized=True) for k in range(cnt)])))
        d0.polygon([((x - LON0) / (LON1 - LON0) * W, (LAT1 - y) / (LAT1 - LAT0) * H) for x, y in p.exterior.coords], fill=i + 1)
        for hole in p.interiors:
            d0.polygon([((x - LON0) / (LON1 - LON0) * W, (LAT1 - y) / (LAT1 - LAT0) * H) for x, y in hole.coords], fill=0)
        c = p.representative_point()
        lakes.append({"name": lake_name[i].most_common(1)[0][0] if lake_name[i] else "", "lng": round(c.x, 5), "lat": round(c.y, 5),
                      "area": round(p.area * KM_LNG * KM_LAT, 1), "level": round(level, 1), "poly": p})
    lake_ids = np.asarray(lake_img)
    inside = lake_ids > 0
    lake_mask = np.asarray(Image.fromarray((inside * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    # 湖底压到水位以下 12 m 并保持平整：高程贴图是 8 位、每级 6.3 m，落差太小会被量化吃掉，湖面网格会穿出来
    dem_fix = dem_s.copy()
    dem_fix[inside] = np.array([0.0] + [l["level"] - 12.0 for l in lakes], np.float32)[lake_ids[inside]]
    print("湖库 ≥2km²", len(lakes), "| 最大", [(l["name"] or "(无名)", l["area"], l["level"]) for l in lakes[:8]])

    tick("# ---------- 颜色贴图（纯色，不烘焙")
    # ---------- 颜色贴图（纯色，不烘焙晕渲）----------
    stops = [(0, (34, 92, 84)), (40, (44, 112, 88)), (150, (74, 130, 84)), (350, (118, 138, 80)),
             (700, (160, 142, 88)), (1100, (196, 164, 110)), (1500, (232, 212, 180))]
    sd_col = ramp(dem_fix, stops)
    nb_col = np.broadcast_to(np.array([46, 58, 70], np.float32), sd_col.shape).copy()
    land_img = Image.fromarray((np.clip(land, 0, 1) * 255).astype(np.uint8))
    near = np.asarray(land_img.filter(ImageFilter.GaussianBlur(4)), np.float32) / 255.0
    mid = np.asarray(land_img.filter(ImageFilter.GaussianBlur(16)), np.float32) / 255.0
    far = np.asarray(land_img.filter(ImageFilter.GaussianBlur(48)), np.float32) / 255.0
    shelf = np.clip(near * 1.25 + mid * 0.9 + far * 0.55, 0, 1.6)
    sea_deep, sea_shallow = np.array([11, 30, 58], np.float32), np.array([30, 90, 124], np.float32)
    sea_col = sea_deep + (sea_shallow - sea_deep) * np.clip(shelf, 0, 1)[..., None]
    sea_col *= (1.0 - 0.10 * (np.clip(-dem_raw, 0, 200) / 200.0))[..., None]
    # 宽河段（黄河等）压成水色；湖底压暗，湖面另由半透明动水网格覆盖
    # 所有宽河段画进同一张超采样图再缩小，比逐个多边形各开一张图快一个量级
    river_img = Image.new("L", (W * SS, H * SS), 0)
    dr = ImageDraw.Draw(river_img)
    for p in geoms(river_poly.intersection(reach).buffer(0)):
        if p.area * KM_LNG * KM_LAT >= 0.15:
            dr.polygon(to_px(p.exterior.coords), fill=255)
            for hole in p.interiors:
                dr.polygon(to_px(hole.coords), fill=0)
    river_mask = np.asarray(river_img.resize((W, H), Image.LANCZOS), np.float32) / 255.0
    sd_col = sd_col * (1 - 0.82 * river_mask[..., None]) + np.array([44, 122, 160], np.float32) * (0.82 * river_mask[..., None])
    sd_col = sd_col * (1 - lake_mask[..., None]) + np.array([18, 52, 70], np.float32) * lake_mask[..., None]
    col = sea_col * (1 - land[..., None]) + (sd_col * sd[..., None] + nb_col * (1 - sd[..., None]) * nb[..., None])
    # 省界内侧描一条浅色亮边，让山东轮廓更清楚
    edge = np.clip(sd - np.asarray(Image.fromarray((sd * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255.0, 0, 1)
    col += edge[..., None] * np.array([70, 110, 100], np.float32) * 1.1
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(os.path.join(TEX, "color.jpg"), quality=90, subsampling=0)

    tick("# ---------- 法线贴图：")
    # ---------- 法线贴图：R/G 法线 x/z，B 大尺度柔和阴影；水面法线置平、阴影取中性值 ----------
    flat = np.clip(land, 0, 1) * (1 - lake_mask)
    nx, nz, _ = norm(dem_fix, 1.0)
    bx, bz, bn = norm(blur(dem_fix, 6.0), 1.6)
    shade = bx * LIGHT[0] - bz * LIGHT[1] + (1.0 / bn) * LIGHT[2]   # bz 是朝南分量，北向光要取负
    # 明暗 0.70~1.10：背光坡 0.90、平地约 1.05、迎光坡 1.10；B 通道存 (值-0.70)/0.40，着色器里还原（直接存会在 8 位下截顶）
    val = 0.70 + 0.40 * np.clip(0.5 + 0.5 * shade, 0, 1)
    bch = ((val - 0.70) / 0.40) * flat + 0.5 * (1 - flat)
    nx = (nx * 0.5 + 0.5) * flat + 0.5 * (1 - flat)
    nz = (nz * 0.5 + 0.5) * flat + 0.5 * (1 - flat)
    normal = np.zeros((H, W, 3), np.uint8)
    normal[..., 0] = np.clip(nx * 255, 0, 255).astype(np.uint8)
    normal[..., 1] = np.clip(nz * 255, 0, 255).astype(np.uint8)
    normal[..., 2] = np.clip(bch * 255, 0, 255).astype(np.uint8)
    Image.fromarray(normal, "RGB").save(os.path.join(TEX, "normal.jpg"), quality=86, subsampling=0, optimize=True)

    tick("# ---------- 高程贴图：")
    # ---------- 高程贴图：R=陆地高程（0..1600m），G=陆地掩膜（抗锯齿），供顶点位移 ----------
    hdisp = dem_fix * land
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., 0] = (np.clip(hdisp / HMAX, 0, 1) * 255).astype(np.uint8)
    rgba[..., 1] = (np.clip(land, 0, 1) * 255).astype(np.uint8)
    rgba[..., 3] = 255
    Image.fromarray(rgba, "RGBA").save(os.path.join(TEX, "height.png"), optimize=True)
    np.save(os.path.join(TEX, "height_full.npy"), hdisp.astype(np.float32))

    tick("# ---------- 河流：按名称合并、裁到")
    # ---------- 河流：按名称合并、裁到省域 ----------
    lines_by_name = collections.defaultdict(list)
    for f in osm("waterway"):
        nm = f["props"].get("name")
        if not nm:
            continue
        for r in f["rings"]:
            try:
                ls = LineString(r)
                if ls.length > 0:
                    lines_by_name[nm].append(ls)
            except Exception:
                pass
    riv_clip = sd_poly.buffer(0.01)
    rivers = []
    for nm, ls in lines_by_name.items():
        try:
            merged = linemerge(unary_union(ls)).intersection(riv_clip)
        except Exception:
            continue
        parts = [g for g in getattr(merged, "geoms", [merged]) if g.geom_type == "LineString" and g.length * KM_LAT >= 3.0]
        length = sum(g.length for g in parts) * KM_LAT
        if length >= 25:
            rivers.append({"name": nm, "parts": parts, "len": length})
    rivers.sort(key=lambda r: -r["len"])
    TIER1 = ["黄河", "京杭大运河", "沂河", "沭河", "大汶河", "汶河", "徒骇河", "小清河", "大沽河", "潍河", "泗河"]
    river_out, river_labels = [], []
    for r in rivers[:150]:
        tier = 1 if r["name"] in TIER1 else 2 if r["len"] >= 100 else 3
        lines = [[[round(c[0], 5), round(c[1], 5)] for c in g.simplify(0.0015).coords] for g in r["parts"]]
        lines = [l for l in lines if len(l) >= 2]
        if not lines:
            continue
        river_out.append({"name": r["name"], "tier": tier, "len": round(r["len"]), "lines": lines})
        if tier <= 2 or len(river_labels) < 30:
            g = max(r["parts"], key=lambda q: q.length)
            a, b, m = g.interpolate(0.46, normalized=True), g.interpolate(0.54, normalized=True), g.interpolate(0.5, normalized=True)
            river_labels.append({"text": r["name"], "tier": tier, "lng": round(m.x, 5), "lat": round(m.y, 5), "a": [round(a.x, 5), round(a.y, 5)], "b": [round(b.x, 5), round(b.y, 5)]})
    print("河道 ≥25km", len(river_out), "| 最长", [(r["name"], r["len"]) for r in river_out[:10]])

    tick("# ---------- 山峰：名山优先")
    # ---------- 山峰：名山优先（坐标取 OSM 里 6 km 内最接近的那座）----------
    FAMOUS = [  # (标注文字, 约略经度, 约略纬度, 公布海拔 m)
        ("泰山 · 玉皇顶", 117.108, 36.257, 1533), ("鲁山", 118.05, 36.19, 1108), ("徂徕山 · 太平顶", 117.257, 36.028, 1028),
        ("蒙山 · 龟蒙顶", 117.53, 35.545, 1156), ("孟良崮", 118.23, 35.685, 575), ("沂山 · 玉皇顶", 118.617, 36.216, 1032),
        ("五莲山", 119.33, 35.65, 525), ("抱犊崮", 117.575, 34.99, 584), ("云门山", 118.482, 36.684, 421),
        ("崂山 · 巨峰", 120.615, 36.175, 1133), ("大泽山", 119.97, 36.93, 737), ("艾山", 120.93, 37.34, 814),
        ("罗山", 120.43, 37.55, 759), ("昆嵛山 · 泰礴顶", 121.762, 37.262, 923),
    ]
    cands = []
    prov_near = sd_poly.buffer(0.03)
    shapely.prepare(prov_near)
    for f in osm("mountain_peak"):
        nm, ele, r = f["props"].get("name"), f["props"].get("ele"), f["rings"][0] if f["rings"] else None
        if not nm or ele is None or not r or not prov_near.contains(Point(r[0][0], r[0][1])):
            continue
        try:
            cands.append((float(ele), r[0][0], r[0][1]))
        except (TypeError, ValueError):
            continue
    peaks = []
    for label, lon, lat, official in FAMOUS:
        near = sorted((c for c in cands if math.hypot((c[1] - lon) * KM_LNG, (c[2] - lat) * KM_LAT) <= 6.0), key=lambda c: abs(c[0] - official))
        ele, lng, lt = (near[0][0], near[0][1], near[0][2]) if near else (float(official), lon, lat)
        peaks.append({"name": label, "ele": int(round(ele)), "lng": round(lng, 5), "lat": round(lt, 5)})
    print("山峰", [(p["name"], p["ele"]) for p in peaks])

    extra = {
        "rivers": river_out,
        "riverLabels": river_labels,
        "lakes": [{"name": l["name"], "lng": l["lng"], "lat": l["lat"], "area": l["area"], "level": l["level"],
                   "rings": [[[round(x, 5), round(y, 5)] for x, y in ring.coords] for ring in [l["poly"].exterior.simplify(0.0008)] + [h.simplify(0.0008) for h in l["poly"].interiors]]}
                  for l in lakes],
        "peaks": peaks,
    }
    with open(os.path.join(GEO, "osm_extra.json"), "w", encoding="utf-8") as f:
        json.dump(extra, f, ensure_ascii=False, separators=(",", ":"))

    out = {"bbox": [LON0, LAT0, LON1, LAT1], "outline": outline, "cities": cities}
    with open(os.path.join(GEO, "shandong_wgs84.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("cities", len(cities), [c["name"] for c in cities])
    for fn in ("color.jpg", "normal.jpg", "height.png"):
        print(fn, os.path.getsize(os.path.join(TEX, fn)) // 1024, "KB")
    print("shandong_wgs84.json", os.path.getsize(os.path.join(GEO, "shandong_wgs84.json")) // 1024, "KB",
          "| osm_extra.json", os.path.getsize(os.path.join(GEO, "osm_extra.json")) // 1024, "KB")


if __name__ == "__main__":
    main()
