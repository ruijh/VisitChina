# -*- coding: utf-8 -*-
"""Convert DataV GCJ-02 boundaries to WGS84 with Shapely shape/mapping/ops.transform, validate topology."""
import json, math, os, hashlib, time
import numpy as np
from shapely.geometry import shape, mapping, Point
from shapely.ops import transform, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "geo", "datav", "raw")
OUT = os.path.join(ROOT, "data", "geo")
os.makedirs(OUT, exist_ok=True)
A, EE = 6378245.0, 0.00669342162296594323

def _tlat(x, y):
    r = -100.0 + 2.0*x + 3.0*y + 0.2*y*y + 0.1*x*y + 0.2*np.sqrt(np.abs(x))
    r += (20.0*np.sin(6.0*x*np.pi) + 20.0*np.sin(2.0*x*np.pi)) * 2.0/3.0
    r += (20.0*np.sin(y*np.pi) + 40.0*np.sin(y/3.0*np.pi)) * 2.0/3.0
    r += (160.0*np.sin(y/12.0*np.pi) + 320.0*np.sin(y*np.pi/30.0)) * 2.0/3.0
    return r

def _tlon(x, y):
    r = 300.0 + x + 2.0*y + 0.1*x*x + 0.1*x*y + 0.1*np.sqrt(np.abs(x))
    r += (20.0*np.sin(6.0*x*np.pi) + 20.0*np.sin(2.0*x*np.pi)) * 2.0/3.0
    r += (20.0*np.sin(x*np.pi) + 40.0*np.sin(x/3.0*np.pi)) * 2.0/3.0
    r += (150.0*np.sin(x/12.0*np.pi) + 300.0*np.sin(x/30.0*np.pi)) * 2.0/3.0
    return r

def wgs2gcj(lon, lat):
    lon = np.asarray(lon, dtype=np.float64); lat = np.asarray(lat, dtype=np.float64)
    dlat = _tlat(lon - 105.0, lat - 35.0); dlon = _tlon(lon - 105.0, lat - 35.0)
    radlat = lat / 180.0 * np.pi
    magic = 1 - EE * np.sin(radlat)**2
    sq = np.sqrt(magic)
    dlat = (dlat * 180.0) / ((A * (1 - EE)) / (magic * sq) * np.pi)
    dlon = (dlon * 180.0) / (A / sq * np.cos(radlat) * np.pi)
    return lon + dlon, lat + dlat

def gcj2wgs_arr(lon, lat):
    lon = np.asarray(lon, dtype=np.float64); lat = np.asarray(lat, dtype=np.float64)
    wlon, wlat = lon.copy(), lat.copy()
    for _ in range(10):
        glon, glat = wgs2gcj(wlon, wlat)
        wlon += lon - glon; wlat += lat - glat
    return wlon, wlat

def gcj2wgs_scalar(lon, lat):
    a, b = gcj2wgs_arr(np.array([lon]), np.array([lat]))
    return float(a[0]), float(b[0])

def conv_geom(gj):
    """Shapely shape() -> ops.transform (iterative GCJ02->WGS84) -> mapping(); holes & MultiPolygon preserved."""
    g = shape(gj)
    def fn(x, y, z=None):
        a, b = gcj2wgs_arr(x, y)
        return (a, b) if z is None else (a, b, z)
    return transform(fn, g)

def rings_of(g):
    out = []
    if g.geom_type == "Polygon": out.append(g)
    elif g.geom_type == "MultiPolygon": out.extend(list(g.geoms))
    return out

def validate(name, g):
    polys = rings_of(g)
    bad_reasons = []
    rec = {"name": name, "type": g.geom_type, "valid": bool(g.is_valid), "empty": bool(g.is_empty), "polygons": len(polys), "holes": 0, "rings": 0, "min_ring_points": 999999, "degenerate_rings": 0, "ring_area_nonpositive": 0, "area_deg2": g.area}
    for p in polys:
        if not p.is_valid: bad_reasons.append("invalid polygon")
        for r_i, ring in enumerate([p.exterior] + list(p.interiors)):
            n = len(ring.coords)
            rec["rings"] += 1; rec["min_ring_points"] = min(rec["min_ring_points"], n)
            if r_i > 0: rec["holes"] += 1
            if n < 4: bad_reasons.append("ring<%d pts" % 4)
            # signed ring area via shoelace
            c = np.asarray(ring.coords)
            sa = 0.5 * float(np.sum(c[:-1,0]*c[1:,1] - c[1:,0]*c[:-1,1]))
            if abs(sa) <= 1e-12: rec["degenerate_rings"] += 1; bad_reasons.append("zero-area ring")
            if r_i == 0 and sa <= 0: rec["ring_area_nonpositive"] += 1
            if r_i > 0 and sa >= 0: rec["ring_area_nonpositive"] += 1
    # area in km2 (local equirectangular at 33N)
    rec["area_km2"] = round(g.area * (111.32 * math.cos(math.radians(23.7))) * 110.57, 1)
    rec["reasons"] = sorted(set(bad_reasons))
    rec["ok"] = rec["valid"] and not rec["empty"] and rec["polygons"] > 0 and rec["min_ring_points"] >= 4 and rec["degenerate_rings"] == 0 and not rec["reasons"]
    return rec

prov_raw = json.load(open(os.path.join(RAW, "450000.json"), encoding="utf-8"))
full_raw = json.load(open(os.path.join(RAW, "450000_full.json"), encoding="utf-8"))
# 450000.json has a single province feature; full has 13 prefectures
prov_feat = prov_raw["features"][0]
prov = conv_geom(prov_feat["geometry"]).buffer(0)
cities = []
city_geoms = []
for f in full_raw["features"]:
    g = conv_geom(f["geometry"]).buffer(0)
    rec = validate(f["properties"].get("name", ""), g)
    rec["adcode"] = f["properties"].get("adcode")
    rec["geometry"] = mapping(g)
    # raw GCJ area for shift evidence
    rg = shape(f["geometry"])
    c0 = rg.representative_point(); w0 = Point(*gcj2wgs_scalar(c0.x, c0.y))
    rec["gcj_wgs_shift_m"] = round(math.hypot((c0.x - w0.x) * 111320 * math.cos(math.radians(c0.y)), (c0.y - w0.y) * 110570), 1)
    cities.append(rec); city_geoms.append(g)
union_cities = unary_union(city_geoms).buffer(0)
prov_rec = validate("广西壮族自治区(450000.json)", prov)
union_rec = validate("广西壮族自治区(13市并集)", union_cities)
area_prov = prov_rec["area_km2"]; area_union = union_rec["area_km2"]
# hole/ring counts
out = {
  "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
  "coordinateSystem": "WGS84 (EPSG:4326), degrees",
  "source": {"provider": "DataV.GeoAtlas (高德)", "rawCrs": "GCJ-02", "provinceUrl": "https://geo.datav.aliyun.com/areas_v3/bound/450000.json", "citiesUrl": "https://geo.datav.aliyun.com/areas_v3/bound/450000_full.json", "cityFullPattern": "https://geo.datav.aliyun.com/areas_v3/bound/{adcode}_full.json"},
  "conversion": {"method": "标准 GCJ-02 正算 + 定点迭代反解（10 次）", "formula": "wgs2gcj(a=6378245.0, ee=0.00669342162296594323); iterate w += gcj - wgs2gcj(w)", "shapely": "shape(raw_geometry) -> shapely.ops.transform(iterative gcj2wgs) -> mapping(); 保留外环、内洞与 MultiPolygon", "rounding": "no rounding; full float precision"},
  "province": {"name": "广西壮族自治区", "adcode": 450000, "area_km2": area_prov, "geometry": mapping(prov), "validation": prov_rec},
  "cities": cities,
  "unionOfCities": {"area_km2": area_union, "validation": union_rec},
  "checks": {
    "all_cities_ok": all(c["ok"] for c in cities),
    "province_ok": prov_rec["ok"], "union_ok": union_rec["ok"],
    "city_count": len(cities),
    "area_sum_cities_km2": round(sum(c["area_km2"] for c in cities), 1),
    "province_vs_union_area_ratio": round(area_prov / area_union, 5),
    "area_plausible_jiangsu": bool(220000 <= area_union <= 255000),
    "all_rings_ge4_points": all(c["min_ring_points"] >= 4 for c in cities) and prov_rec["min_ring_points"] >= 4,
    "no_degenerate_rings": all(c["degenerate_rings"] == 0 for c in cities) and prov_rec["degenerate_rings"] == 0,
    "all_valid_topology": all(c["valid"] for c in cities) and prov_rec["valid"] and union_rec["valid"],
    "holes_preserved_cities": sum(c["holes"] for c in cities),
    "holes_preserved_province": prov_rec["holes"],
    "multipolygon_cities": [c["name"] for c in cities if c["type"] == "MultiPolygon"],
    "gcj_wgs_shift_m_range": [min(c["gcj_wgs_shift_m"] for c in cities), max(c["gcj_wgs_shift_m"] for c in cities)]
  }
}
json.dump(out, open(os.path.join(OUT, "boundary_wgs84.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump({"generatedAt": out["generatedAt"], "province": prov_rec, "union": union_rec, "checks": out["checks"], "cities": [{k: v for k, v in c.items() if k != "geometry"} for c in cities]}, open(os.path.join(OUT, "boundary-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
# bbox
minx, miny, maxx, maxy = prov.bounds
print("PROV", prov_rec)
print("UNION", union_rec)
print("BBOX", minx, miny, maxx, maxy)
for c in cities: print(c["adcode"], c["name"], c["type"], c["area_km2"], "holes", c["holes"], "ok", c["ok"], "reasons", c["reasons"])
print("CHECKS", json.dumps(out["checks"], ensure_ascii=False))
