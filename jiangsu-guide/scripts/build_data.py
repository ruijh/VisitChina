# -*- coding: utf-8 -*-
"""Jiangsu 3D travel map data builder: DEM textures/normals/mask, vector map layers, 20 stations."""
import base64, collections, json, math, os, sys, time
import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from shapely.geometry import shape, Point, Polygon, MultiPolygon, LineString, MultiLineString, mapping
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data"); RES = os.path.join(ROOT, "research"); BUILD = os.path.join(ROOT, "build")
os.makedirs(BUILD, exist_ok=True)
def load(*p): return json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))
BBOX = dict(lng0=116.28, lng1=122.05, lat0=30.68, lat1=35.20)
CENTER_LAT, CENTER_LNG, SCALE = 32.9415, 119.1645, 16.0
STEP = 1.0 / 60.0
TW = 2048; TH = int(round(TW * (BBOX["lat1"] - BBOX["lat0"]) / (BBOX["lng1"] - BBOX["lng0"])))
NW = 1280; NH = int(round(NW * (BBOX["lat1"] - BBOX["lat0"]) / (BBOX["lng1"] - BBOX["lng0"])))
RELIEF = 9.5; ELEV_MAX = 650.0
COS = math.cos(math.radians(CENTER_LAT)); KM_LNG = 111.32 * COS; KM_LAT = 110.57
LIGHT = (math.sin(math.radians(315)) * math.cos(math.radians(46)), math.cos(math.radians(315)) * math.cos(math.radians(46)), math.sin(math.radians(46)))
print("TEX", TW, TH, "NORMAL", NW, NH, flush=True)

def l2p(lng, lat, w, h): return (lng - BBOX["lng0"]) / (BBOX["lng1"] - BBOX["lng0"]) * w, (BBOX["lat1"] - lat) / (BBOX["lat1"] - BBOX["lat0"]) * h
def geoms(g):
    if g.is_empty: return []
    if g.geom_type in ("Polygon","LineString","Point"): return [g]
    out = []
    if hasattr(g, "geoms"):
        for x in g.geoms: out.extend(geoms(x))
    return out
def draw_poly(draw, g, w, h, fill, hole_fill=0):
    draw.polygon([l2p(c[0], c[1], w, h) for c in g.exterior.coords], fill=fill)
    for hole in g.interiors: draw.polygon([l2p(c[0], c[1], w, h) for c in hole.coords], fill=hole_fill)
def resize_f(a, w, h): return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w, h), Image.BILINEAR), np.float32)
def simplify(ring, tol):
    pts = list(ring)
    if len(pts) <= 4: return [[round(p[0], 5), round(p[1], 5)] for p in pts]
    g = LineString(pts).simplify(tol, preserve_topology=False)
    return [[round(p[0], 5), round(p[1], 5)] for p in g.coords]

# ---------------- boundary ----------------
bw = load("data", "geo", "boundary_wgs84.json")
prov = shape(bw["province"]["geometry"])
pref_geoms = [(c["name"], shape(c["geometry"])) for c in bw["cities"]]
print("PROV", prov.geom_type, round(prov.area * KM_LNG * KM_LAT, 1), "km2", flush=True)

# ---------------- DEM mosaic ----------------
meta = load("data", "dem", "tiles.json")
Z, tx0, tx1, ty0, ty1 = meta["zoom"], meta["xRange"][0], meta["xRange"][1], meta["yRange"][0], meta["yRange"][1]
MW, MH = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
mosaic = np.full((MH, MW), np.nan, np.float32)
for t in meta["tiles"]:
    if not t.get("ok"): continue
    a = np.asarray(Image.open(os.path.join(ROOT, t["file"])).convert("RGB"), dtype=np.float32)
    elev = a[..., 0] * 256.0 + a[..., 1] + a[..., 2] / 256.0 - 32768.0
    mosaic[(t["y"] - ty0) * 256:(t["y"] - ty0 + 1) * 256, (t["x"] - tx0) * 256:(t["x"] - tx0 + 1) * 256] = elev
n = 2 ** Z
def lng_to_px(lng): return (np.asarray(lng) + 180.0) / 360.0 * n * 256.0 - tx0 * 256.0
def lat_to_py(lat):
    rad = np.radians(np.asarray(lat)); return (1 - np.log(np.tan(rad) + 1 / np.cos(rad)) / np.pi) / 2 * n * 256.0 - ty0 * 256.0
def sample_dem(lngs, lats):
    px, py = lng_to_px(lngs), lat_to_py(lats)
    coords = np.array([np.repeat(py[:, None], len(px), 1), np.repeat(px[None, :], len(py), 0)])
    return ndimage.map_coordinates(mosaic, coords, order=1, mode="nearest")
tlng = BBOX["lng0"] + (np.arange(TW) + 0.5) * (BBOX["lng1"] - BBOX["lng0"]) / TW
tlat = BBOX["lat1"] - (np.arange(TH) + 0.5) * (BBOX["lat1"] - BBOX["lat0"]) / TH
dem_raw = sample_dem(tlng, tlat).astype(np.float32)
print("DEM raw in bbox", round(float(dem_raw.min()),1), round(float(dem_raw.max()),1), flush=True)

# ---------------- masks ----------------
pm = Image.new("L", (TW * 2, TH * 2), 0)
for g in geoms(prov): draw_poly(ImageDraw.Draw(pm), g, TW * 2, TH * 2, 255)
prov_tex = np.asarray(pm.resize((TW, TH), Image.BILINEAR), np.float32) / 255.0
wp = load("data", "geo", "osm", "water_polygons_kept.json")
wm = Image.new("L", (TW * 2, TH * 2), 0)
wd = ImageDraw.Draw(wm)
water_polys = []
for row in wp["lakes"] + wp["rivers_poly"]:
    g = shape(row["geometry"])
    if g.geom_type == "Polygon" and g.area > 0:
        water_polys.append(g); draw_poly(wd, g, TW * 2, TH * 2, 255)
water_tex = np.asarray(wm.resize((TW, TH), Image.BILINEAR), np.float32) / 255.0
water_tex = np.clip(water_tex * np.clip(ndimage.gaussian_filter(prov_tex, 0.8), 0, 1), 0, 1)
mask = np.zeros((TH, TW, 3), np.uint8)
mask[..., 0] = np.clip(prov_tex * 255, 0, 255).astype(np.uint8)
mask[..., 1] = np.clip(water_tex * 255, 0, 255).astype(np.uint8)
Image.fromarray(mask, "RGB").save(os.path.join(BUILD, "mask.png"), optimize=True)
inside = prov_tex > 0.5
print("ELEV inside province", round(float(dem_raw[inside].min()),1), round(float(dem_raw[inside].max()),1), "water%", round(float((water_tex>0.4).mean()*100),2), flush=True)

# ---------------- height grid ----------------
gx = np.arange(BBOX["lng0"], BBOX["lng1"] + 1e-9, STEP); gy = np.arange(BBOX["lat0"], BBOX["lat1"] + 1e-9, STEP)
fx = (gx - BBOX["lng0"]) / (BBOX["lng1"] - BBOX["lng0"]) * TW - 0.5
fy = (BBOX["lat1"] - gy) / (BBOX["lat1"] - BBOX["lat0"]) * TH - 0.5
dem_clip = np.clip(np.where(inside, dem_raw, 0.0), 0, ELEV_MAX).astype(np.float32)
dem_cond = ndimage.gaussian_filter(dem_clip, 0.7)
gcoords = np.array([np.repeat(fy[:, None], len(fx), 1), np.repeat(fx[None, :], len(fy), 0)])
dem_grid = ndimage.map_coordinates(dem_cond, gcoords, order=1, mode="nearest")
dem_grid = np.clip(dem_grid, 0, ELEV_MAX)
hmax = float(dem_grid.max()); print("GRID", dem_grid.shape, "hmax", round(hmax,1), flush=True)

# ---------------- terrain color ----------------
def ramp(v, stops):
    xs = np.array([s[0] for s in stops], dtype=np.float64); out = np.zeros(v.shape + (3,), np.float32)
    for c in range(3): out[..., c] = np.interp(v, xs, [s[1][c] for s in stops])
    return out
stops = [(0,(48,105,82)),(12,(57,118,88)),(30,(72,134,94)),(70,(94,148,99)),(130,(123,158,104)),(220,(154,168,112)),(340,(188,178,126)),(480,(214,197,150)),(ELEV_MAX,(240,228,200))]
esc = ELEV_MAX / max(hmax, 1.0); stops = [(e * esc, c) for e, c in stops]
rgb = ramp(ndimage.gaussian_filter(dem_cond, 0.8), stops)
idx_img = Image.new("L", (TW, TH), 0)
for i, (nm, g) in enumerate(pref_geoms):
    for q in geoms(g): draw_poly(ImageDraw.Draw(idx_img), q, TW, TH, i + 1)
rng = np.random.default_rng(19); mul = np.ones((len(pref_geoms) + 1, 3), np.float32)
for i in range(len(pref_geoms)): mul[i + 1] = np.array([1 + rng.uniform(-0.025, 0.025), 1 + rng.uniform(-0.02, 0.02), 1 + rng.uniform(-0.03, 0.03)])
rgb = np.clip(rgb * mul[np.asarray(idx_img)], 0, 255).astype(np.uint8)
Image.fromarray(rgb).save(os.path.join(BUILD, "terrain.jpg"), quality=86, optimize=True)

# ---------------- normal / shade map ----------------
def normals(d, ex):
    k = (RELIEF / hmax) * ex
    ux = (BBOX["lng1"] - BBOX["lng0"]) * COS * SCALE / d.shape[1]; uz = (BBOX["lat1"] - BBOX["lat0"]) * SCALE / d.shape[0]
    dydx = np.gradient(d, axis=1) * k / ux; dydz = np.gradient(d, axis=0) * k / uz
    nrm = np.sqrt(dydx ** 2 + 1.0 + dydz ** 2)
    return -dydx / nrm, -dydz / nrm, nrm
dem_n = ndimage.gaussian_filter(resize_f(dem_cond, NW, NH), 0.7)
nx, nz, _ = normals(dem_n, 1.5)
water_n = resize_f(water_tex, NW, NH)
nx = nx * (1 - water_n); nz = nz * (1 - water_n)
bx, bz, bn = normals(ndimage.gaussian_filter(dem_n, 4.5), 2.3)
shade = 0.5 + 0.5 * (bx * LIGHT[0] - bz * LIGHT[1] + (1.0 / bn) * LIGHT[2])
shade = np.clip(0.72 + 0.38 * np.clip(shade, 0, 1), 0.72, 1.10)
normal = np.zeros((NH, NW, 3), np.uint8)
normal[..., 0] = np.clip((nx * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)
normal[..., 1] = np.clip((nz * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)
normal[..., 2] = np.clip((ndimage.gaussian_filter(shade, 7.0) - 0.72) / 0.38 * 255, 0, 255).astype(np.uint8)
Image.fromarray(normal, "RGB").save(os.path.join(BUILD, "normal.jpg"), quality=84, subsampling=0, optimize=True)

# ---------------- vector map layers ----------------
province_rings = []
for p in geoms(prov):
    for ring in [p.exterior] + list(p.interiors): province_rings.append(simplify(ring.coords, 0.002))
pref_out = []
for nm, g in pref_geoms:
    rings = []
    for p in geoms(g):
        for ring in [p.exterior] + list(p.interiors): rings.append(simplify(ring.coords, 0.0035))
    pref_out.append({"name": nm.replace("市", ""), "rings": rings})
print("BOUNDARY rings", len(province_rings), "prefs", len(pref_out), flush=True)

# rivers
riv_feats = load("data", "geo", "osm", "clipped", "waterway.geojson")["features"]
riv_feats.sort(key=lambda f: -f.get("len_km", 0))
TIER1 = {"长江", "淮河"}
TIER2 = {"黄河故道", "射阳河", "废黄河", "滁河", "盐河", "通启运河", "如泰运河", "串场河", "徐洪河", "古泊善后河", "黄沙港", "栟茶运河", "长江北支", "通吕运河", "三阳河", "通扬运河", "濉河", "望虞河", "总六塘河", "老濉河", "吴淞江", "灌河"}
def lines_of(g): return [q for q in geoms(g) if q.geom_type == "LineString"]
rivers_out = []; river_labels = []
for f in riv_feats[:170]:
    if f.get("len_km", 0) < 12: continue
    g = shape(f["geometry"]); parts = lines_of(g)
    if not parts: continue
    nm = f["name"]; tier = 1 if nm in TIER1 else 2 if nm in TIER2 else 3
    lines = []
    for q in parts:
        s = q.simplify(0.0012, preserve_topology=False)
        if len(s.coords) >= 2: lines.append([[round(p[0], 5), round(p[1], 5)] for p in s.coords])
    if not lines: continue
    rivers_out.append({"name": nm, "tier": tier, "len": int(round(f["len_km"])), "lines": lines})
# labels for tier1 + selected tier2
label_names = list(TIER1) + [f["name"] for f in riv_feats if f["name"] in TIER2][:12]
done = set()
for f in riv_feats:
    nm = f["name"]
    if nm in done or nm not in label_names: continue
    parts = lines_of(shape(f["geometry"]))
    if not parts: continue
    g = max(parts, key=lambda q: q.length)
    a, b, m = g.interpolate(0.44, normalized=True), g.interpolate(0.56, normalized=True), g.interpolate(0.5, normalized=True)
    tier = 1 if nm in TIER1 else 2
    river_labels.append({"text": nm, "tier": tier, "lng": round(m.x,5), "lat": round(m.y,5), "a": [round(a.x,5), round(a.y,5)], "b": [round(b.x,5), round(b.y,5)]}); done.add(nm)
print("RIVERS", len(rivers_out), "labels", [(x["text"], x["tier"]) for x in river_labels], flush=True)

# lakes with real OSM water_name labels inside polygons
wl = load("data", "geo", "osm", "clipped", "water_name.geojson")["features"]
wl_pts = [(x["name"], x["lng"], x["lat"], Point(x["lng"], x["lat"])) for x in wl]
lakes_named = []
for row in wp["lakes"]:
    g = shape(row["geometry"]); area = row["area_km2"]; c = g.representative_point()
    inside_names = [nm for nm, x, y, p in wl_pts if g.contains(p)]
    if not inside_names: continue
    cnt = collections.Counter(inside_names)
    best = max(cnt.items(), key=lambda kv: (kv[1], -min(abs(kv[0]) if False else 0, 0)))
    # most frequent; tie-break by shortest name (broader waterbody label)
    maxc = max(cnt.values()); cands = [k for k, v in cnt.items() if v == maxc]; nm = sorted(cands, key=lambda s: (len(s), s))[0]
    lakes_named.append({"name": nm, "lng": round(c.x,5), "lat": round(c.y,5), "area": round(area,1), "votes": maxc})
lakes_named.sort(key=lambda x: -x["area"])
seen = set(); lakes_out = []
for x in lakes_named:
    if x["name"] in seen: continue
    seen.add(x["name"]); lakes_out.append({k: x[k] for k in ("name","lng","lat","area")})
    if len(lakes_out) >= 18: break
print("LAKES", [(x["name"], x["area"]) for x in lakes_out], flush=True)

# peaks
pk_feats = load("data", "geo", "osm", "clipped", "mountain_peak.geojson")["features"]
cands = []
seen = set()
for f in pk_feats:
    nm = f.get("name"); ele = f.get("ele")
    if not nm or ele is None: continue
    key = (nm, round(f["lng"], 3), round(f["lat"], 3))
    if key in seen: continue
    seen.add(key); cands.append({"name": nm, "ele": float(ele), "lng": f["lng"], "lat": f["lat"]})
cands.sort(key=lambda x: -x["ele"])
FORCED = ["玉女峰", "北高峰", "大茅峰", "葡萄岭", "海上云台山", "宝华山", "丫髻山"]
peaks = []
for nm in FORCED:
    rows = [x for x in cands if x["name"] == nm]
    if rows:
        p = rows[0]
        if all(math.hypot((p["lng"] - q["lng"]) * KM_LNG, (p["lat"] - q["lat"]) * KM_LAT) >= 8 for q in peaks): peaks.append(p)
for p in cands:
    if len(peaks) >= 16: break
    if p["ele"] < 250: break
    if any(q["name"] == p["name"] for q in peaks): continue
    if all(math.hypot((p["lng"] - q["lng"]) * KM_LNG, (p["lat"] - q["lat"]) * KM_LAT) >= 13 for q in peaks): peaks.append(p)
peaks = [{"name": x["name"], "ele": int(round(x["ele"])), "lng": round(x["lng"],5), "lat": round(x["lat"],5)} for x in peaks]
print("PEAKS", [(x["name"], x["ele"]) for x in peaks], flush=True)

# cities
place_feats = load("data", "geo", "osm", "clipped", "place.geojson")["features"]
by_name = collections.defaultdict(list)
for f in place_feats: by_name[f["name"]].append(f)
PREF = ["南京市","无锡市","徐州市","常州市","苏州市","南通市","连云港市","淮安市","盐城市","扬州市","镇江市","泰州市","宿迁市"]
cities = []
for nm in PREF:
    rows = by_name.get(nm, [])
    if not rows: sys.exit("missing city " + nm)
    best = max(rows, key=lambda x: (x.get("capital", 0), -x.get("rank", 99)))
    cities.append({"name": nm.replace("市",""), "lng": best["lng"], "lat": best["lat"], "level": 1})
COUNTIES = ["昆山","江阴","宜兴","张家港","常熟","太仓","溧阳","如皋","海安","启东","海门","东台","高邮","仪征","丹阳","扬中","句容","靖江","泰兴","兴化","沭阳","泗阳","泗洪","涟水","盱眙","金湖","灌云","灌南","东海","丰县","沛县","睢宁","新沂","邳州"]
for nm in COUNTIES:
    rows = []
    for suf in ("市","县"):
        rows += [x for x in by_name.get(nm + suf, []) if x.get("class") in ("city","town")]
    if rows:
        cities.append({"name": nm, "lng": rows[0]["lng"], "lat": rows[0]["lat"], "level": 2})
    if sum(1 for c in cities if c["level"] == 2) >= 22: break
print("CITIES", [(c["name"], c["level"]) for c in cities], flush=True)

# parks
park_feats = load("data", "geo", "osm", "clipped", "park.geojson")["features"]
best_parks = {}
for f in park_feats:
    nm = f["name"]; area = f.get("area_km2", 0)
    if area < 5: continue
    if nm not in best_parks or area > best_parks[nm]["area_km2"]: best_parks[nm] = f
parks = sorted(best_parks.values(), key=lambda x: -x.get("area_km2", 0))[:10]
parks_out = [{"name": x["name"], "lng": x["lng"], "lat": x["lat"], "area": round(x.get("area_km2", 0), 1), "cls": x.get("class", "")} for x in parks]
print("PARKS", [(x["name"], x["area"]) for x in parks_out], flush=True)

# ---------------- stations ----------------
cfg = load("data", "attractions.json"); facts = {x["id"]: x for x in load("research", "facts.json")["items"]}; coords = {x["id"]: x for x in load("research", "coords.json")}; sel = load("photos", "selected.json")
order = cfg["order"]; ATTR = {a["id"]: a for a in cfg["attractions"]}
assert len(order) == 20 and len(ATTR) == 20 and set(order) == set(ATTR) == set(facts) == set(coords) == set(sel["selected"])
attractions = []
for sid in order:
    a = ATTR[sid]; f = facts[sid]; c = coords[sid]; ph = sel["selected"][sid]
    pt = Point(a["lng"], a["lat"])
    if not prov.buffer(0.003).contains(pt): sys.exit("outside Jiangsu: " + sid)
    if len(f["highlights"]) < 5 or len(f["tips"]) < 3: sys.exit("content short: " + sid)
    for k in ("ticket","booking","hours","transport","bestSeason","duration"):
        if not f.get(k): sys.exit("missing practical " + sid + " " + k)
    if not ph.get("checked") or not ph.get("page") or not ph.get("artist") or not ph.get("license"): sys.exit("photo provenance missing: " + sid)
    photo_file = os.path.join(ROOT, ph["file"])
    im = Image.open(photo_file); im.load()
    if im.format != "JPEG" or im.width < 400: sys.exit("bad final JPEG: " + sid)
    photo = {"file": ph["file"], "w": im.width, "h": im.height, "title": ph["title"], "artist": ph["artist"], "license": ph["license"], "licenseUrl": ph.get("licenseUrl",""), "licenseStatus": ph["licenseStatus"], "licenseWarning": ph.get("licenseWarning",""), "page": ph["page"], "desc": ph.get("description",""), "note": ph.get("visualNote",""), "sourceType": ph.get("sourceType",""), "checked": True, "checkMethod": ph.get("checkMethod",""), "rawSha256": ph.get("rawSha256",""), "finalSha256": ph.get("finalSha256","")}
    practical = {k: f[k] for k in ("ticket","booking","hours","transport","bestSeason","duration")}
    attractions.append({"id": sid, "name": a["name"], "tier": a["tier"], "city": a["city"], "county": a["county"], "lat": a["lat"], "lng": a["lng"], "objectKind": a["objectKind"], "coordSource": a["coordSource"], "coordNotes": a["coordNotes"], "coordAccuracy": a["coordAccuracy"], "level": a["level"], "summary": a["summary"], "highlights": f["highlights"], "tips": f["tips"], "practical": practical, "sources": f.get("sources", []), "photo": photo})
print("STATIONS OK", len(attractions), "unconfirmed", [a["id"] for a in attractions if a["photo"]["licenseStatus"] == "unconfirmed"], flush=True)

# ---------------- preview ----------------
try: FONT = lambda sz: ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", sz)
except Exception: FONT = lambda sz: ImageFont.load_default()
pv = rgb.astype(np.float32) * ndimage.gaussian_filter(resize_f(shade, TW, TH), 1.0)[..., None]
wm_f, pm_f = ndimage.gaussian_filter(water_tex, 0.6)[..., None], prov_tex[..., None]
pv = pv * (1 - wm_f) + np.array([52, 137, 176], np.float32) * wm_f
pv = pv * pm_f + np.array([14, 25, 36], np.float32) * (1 - pm_f)
pim = Image.fromarray(np.clip(pv, 0, 255).astype(np.uint8)); pd_ = ImageDraw.Draw(pim)
for pr in pref_out:
    for ring in pr["rings"]: pd_.line([l2p(q[0], q[1], TW, TH) for q in ring], fill=(196, 226, 236), width=2)
for r in rivers_out:
    for line in r["lines"]: pd_.line([l2p(q[0], q[1], TW, TH) for q in line], fill=(92, 203, 240), width={1: 5, 2: 3, 3: 2}[r["tier"]])
for ring in province_rings: pd_.line([l2p(q[0], q[1], TW, TH) for q in ring], fill=(245, 252, 255), width=5)
for c in cities:
    x, y = l2p(c["lng"], c["lat"], TW, TH); rr = 7 if c["level"] == 1 else 4
    pd_.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 220, 120) if c["level"] == 1 else (210, 220, 225))
    pd_.text((x + 10, y - 13), c["name"], fill=(255, 235, 170) if c["level"] == 1 else (215, 225, 230), font=FONT(24 if c["level"] == 1 else 17))
for p in peaks:
    x, y = l2p(p["lng"], p["lat"], TW, TH); pd_.polygon([(x, y - 12), (x - 10, y + 7), (x + 10, y + 7)], fill=(255, 255, 255)); pd_.text((x + 14, y - 10), f"{p['name']} {p['ele']}m", fill=(255, 255, 255), font=FONT(18))
for l in lakes_out:
    x, y = l2p(l["lng"], l["lat"], TW, TH); pd_.text((x - 20, y - 10), l["name"], fill=(190, 235, 255), font=FONT(20))
for l in river_labels:
    x, y = l2p(l["lng"], l["lat"], TW, TH); pd_.text((x - 20, y - 10), l["text"], fill=(150, 225, 252), font=FONT(19))
for a in attractions:
    x, y = l2p(a["lng"], a["lat"], TW, TH); pd_.ellipse([x - 8, y - 8, x + 8, y + 8], outline=(255, 194, 75), width=3); pd_.text((x + 11, y + 2), a["name"], fill=(255, 255, 255), font=FONT(19))
pim.resize((1200, int(1200 * TH / TW)), Image.LANCZOS).save(os.path.join(BUILD, "preview_basemap.jpg"), quality=88)

# ---------------- output data.json ----------------
h16 = dem_grid.astype(np.int16)
data = {"bbox": BBOX, "grid": {"nx": int(len(gx)), "ny": int(len(gy)), "step": STEP, "lng0": BBOX["lng0"], "lat0": BBOX["lat0"], "hmax": hmax, "heights": base64.b64encode(h16.tobytes()).decode("ascii")}, "relief": RELIEF, "elevMax": ELEV_MAX, "center": {"lng": CENTER_LNG, "lat": CENTER_LAT}, "province": province_rings, "prefectures": pref_out, "rivers": rivers_out, "riverLabels": river_labels, "lakes": lakes_out, "peaks": peaks, "parks": parks_out, "cities": cities, "attractions": attractions, "order": order, "tiers": cfg["tiers"], "credits": {"boundary": "高德 DataV.GeoAtlas（GCJ-02 原始留档，标准迭代转 WGS84；江苏省 13 市）", "dem": "Mapzen Terrarium 高程瓦片（AWS Open Data，z9，江苏独立下载）", "water": "© OpenStreetMap 贡献者（ODbL）；OpenFreeMap z10 真实矢量瓦片，按实际 z/x/y 展开并裁剪到江苏", "coordinates": "中文维基百科 / Wikidata / OSM Nominatim 逐站核验，代表点类型与精度见各站说明", "photo": "真实实拍；作者、来源与许可逐站标注。授权未确认图片仅作地点示意，公开再利用前须获权利人许可。"}}
json.dump(data, open(os.path.join(BUILD, "data.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
for fn in ("terrain.jpg","normal.jpg","mask.png","data.json"):
    print(fn, os.path.getsize(os.path.join(BUILD, fn)) // 1024, "KB", flush=True)
print("BUILD_DATA_DONE stations", len(attractions), "rivers", len(rivers_out), "lakes", len(lakes_out), "peaks", len(peaks), "parks", len(parks_out), "cities", len(cities), flush=True)
