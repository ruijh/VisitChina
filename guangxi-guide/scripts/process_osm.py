# -*- coding: utf-8 -*-
"""Clip decoded OpenFreeMap MVT layers to Guangxi WGS84 boundary, validate topology, extract map layers."""
import json, math, os, collections, time
import numpy as np
import shapely
from shapely.geometry import shape, mapping, Point, LineString, Polygon, MultiPolygon, MultiLineString, GeometryCollection
from shapely.ops import unary_union, linemerge
from shapely.validation import make_valid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSM = os.path.join(ROOT, "data", "geo", "osm")
DEC = os.path.join(OSM, "decoded")
OUT = os.path.join(OSM, "clipped"); os.makedirs(OUT, exist_ok=True)
prov_raw = json.load(open(os.path.join(ROOT, "data", "geo", "boundary_wgs84.json"), encoding="utf-8"))["province"]
prov = shape(prov_raw["geometry"])
prov_buf = prov.buffer(0.0015, join_style=2)
KM_LNG = 111.32 * math.cos(math.radians(23.7)); KM_LAT = 110.57
TARGET = ["place","water","waterway","water_name","mountain_peak","park"]
report = {"generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "boundaryBufferDeg": 0.0015, "source": "OpenFreeMap z10 MVT (actual versioned template in data/geo/osm/tiles.json)", "layers": {}}
clipped_out = {}

def iter_ndjson(name):
    with open(os.path.join(DEC, name + ".ndjson"), encoding="utf-8") as f:
        for line in f:
            if line.strip(): yield json.loads(line)

def geoms(g):
    if g.is_empty: return []
    if g.geom_type in ("Polygon","LineString","Point"): return [g]
    if hasattr(g, "geoms"):
        out = []
        for x in g.geoms: out.extend(geoms(x))
        return out
    return []

def round_coords(o, nd=5):
    if isinstance(o, (list, tuple)):
        if o and isinstance(o[0], (int, float)): return [round(float(x), nd) for x in o]
        return [round_coords(x, nd) for x in o]
    return o

def clip_geom(gj, mode):
    try:
        g = shape(gj)
        if not g.is_valid: g = make_valid(g)
        if mode == "point":
            if g.geom_type == "MultiPoint": g = max(g.geoms, key=lambda p: 0) if g.geoms else g
            g = Point(g.x, g.y)
            return g if prov_buf.contains(g) else None
        g = g.intersection(prov_buf if mode in ("line","poly") else prov_buf)
        if g.is_empty: return None
        if not g.is_valid: g = make_valid(g)
        return g
    except Exception:
        return None

# ---------------- place ----------------
places_all, places_in, place_seen = [], 0, set()
place_by_name = collections.defaultdict(list)
for rec in iter_ndjson("place"):
    g = clip_geom(rec["geometry"], "point")
    if g is None: continue
    places_in += 1
    p = rec["props"]; nm = p.get("name") or p.get("name:zh")
    if not nm: continue
    key = (nm, round(g.x, 4), round(g.y, 4))
    if key in place_seen: continue
    place_seen.add(key)
    item = {"name": nm, "lng": round(g.x, 5), "lat": round(g.y, 5), "class": p.get("class",""), "capital": int(p.get("capital") or 0), "rank": int(p.get("rank") or 99)}
    places_all.append(item); place_by_name[nm].append(item)
report["layers"]["place"] = {"decoded": 72584, "insideOrBuffer": places_in, "uniqueNamed": len(places_all), "classes": dict(collections.Counter(x["class"] for x in places_all).most_common()), "withCapital": sum(1 for x in places_all if x["capital"] > 0)}
for nm in ["南宁市","柳州市","桂林市","梧州市","北海市","防城港市","钦州市","贵港市","玉林市","百色市","贺州市","河池市","来宾市","崇左市"]:
    rows = place_by_name.get(nm, [])
    print("CITY", nm, [(round(x["lng"],4), round(x["lat"],4), x["class"], x["capital"], x["rank"]) for x in rows[:4]], flush=True)

# ---------------- water polygons ----------------
water_total = 0; water_valid_invalid = 0; water_outside = 0
water_polys = []; water_by_class = collections.Counter(); water_raw = []
for rec in iter_ndjson("water"):
    g = clip_geom(rec["geometry"], "poly")
    if g is None: water_outside += 1; continue
    parts = [q for q in geoms(g) if q.geom_type == "Polygon" and q.area > 0]
    for q in parts:
        if not q.is_valid: q = q.buffer(0); water_valid_invalid += 1
        if q.is_empty or q.area <= 0: continue
        cl = (rec["props"].get("class") or "water"); water_by_class[cl] += 1
        water_total += 1
        water_polys.append((q, cl))
        water_raw.append({"class": cl, "area_km2": round(q.area * KM_LNG * KM_LAT, 4), "geometry": mapping(q)})
print("WATER in", water_total, "outside", water_outside, "classes", dict(water_by_class.most_common()), flush=True)
# union by class family
lake_polys = [q for q, cl in water_polys if cl in ("lake","reservoir","basin","pond","reflecting_pool","wastewater")]
river_polys = [q for q, cl in water_polys if cl in ("river","canal","stream","ditch","drain")]
lake_union = unary_union([q.buffer(0) for q in lake_polys]).buffer(0) if lake_polys else Polygon()
river_union = unary_union([q.buffer(0) for q in river_polys]).buffer(0) if river_polys else Polygon()
def polygons_of(g, min_area_km2):
    out = []
    for q in geoms(g):
        if q.geom_type != "Polygon": continue
        a = q.area * KM_LNG * KM_LAT
        if a >= min_area_km2: out.append((q, a))
    out.sort(key=lambda t: -t[1]); return out
lakes_keep = polygons_of(lake_union, 0.25)
rivers_keep = polygons_of(river_union, 0.05)
print("LAKES >=0.25km2", len(lakes_keep), "top", [round(a,1) for _,a in lakes_keep[:10]], "RIVER POLYS >=0.05km2", len(rivers_keep), "top", [round(a,1) for _,a in rivers_keep[:10]], flush=True)

# ---------------- waterway lines ----------------
by_name = collections.defaultdict(list); ww_in = 0; ww_out = 0; ww_classes = collections.Counter()
for rec in iter_ndjson("waterway"):
    g = clip_geom(rec["geometry"], "line")
    if g is None: ww_out += 1; continue
    nm = rec["props"].get("name")
    lines = [q for q in geoms(g) if q.geom_type == "LineString" and q.length > 0]
    if not lines: continue
    ww_in += 1
    cl = rec["props"].get("class",""); ww_classes[cl] += 1
    if not nm: continue
    by_name[nm].append((lines, cl))
rivers = []
for nm, rows in by_name.items():
    lines = [l for ls, cl in rows for l in ls]; cls = collections.Counter(cl for ls, cl in rows for _ in ls).most_common(1)[0][0]
    try:
        u = linemerge(unary_union(lines))
        u = u.intersection(prov_buf)
    except Exception:
        continue
    parts = [q for q in geoms(u) if q.geom_type == "LineString" and q.length * KM_LAT >= 1.0]
    if not parts: continue
    L = sum(q.length for q in parts) * KM_LAT
    rivers.append({"name": nm, "class": cls, "len_km": round(L, 1), "parts": parts})
rivers.sort(key=lambda r: -r["len_km"])
print("RIVERWAYS in", ww_in, "outside", ww_out, "named", len(rivers), "top", [(r["name"], r["len_km"], r["class"]) for r in rivers[:25]], flush=True)

# ---------------- water_name labels ----------------
wn_in = 0; wn_classes = collections.Counter(); wn_labels = []
for rec in iter_ndjson("water_name"):
    p = rec["props"]; nm = p.get("name"); cls = p.get("class","")
    gj = rec["geometry"]
    g = None
    try:
        raw = shape(gj)
        if raw.geom_type == "LineString":
            # labels are often short line features; midpoint
            m = raw.interpolate(0.5, normalized=True); g = Point(m.x, m.y)
        elif raw.geom_type in ("Point","MultiPoint"):
            g = raw if raw.geom_type == "Point" else max(raw.geoms, key=lambda q: 0)
        if g is not None and prov_buf.contains(g):
            wn_in += 1; wn_classes[cls] += 1
            if nm: wn_labels.append({"name": nm, "class": cls, "lng": round(g.x, 5), "lat": round(g.y, 5)})
    except Exception: pass
# dedupe water labels by name+rounded coords
seen=set(); wl=[]
for x in wn_labels:
    k=(x["name"], round(x["lng"],2), round(x["lat"],2))
    if k in seen: continue
    seen.add(k); wl.append(x)
print("WATER_NAME in", wn_in, "classes", dict(wn_classes.most_common()), "unique", len(wl), "sample", [(x["name"],x["class"]) for x in wl[:20]], flush=True)

# ---------------- mountain peaks ----------------
peaks_in = 0; peaks = []
for rec in iter_ndjson("mountain_peak"):
    g = clip_geom(rec["geometry"], "point")
    if g is None: continue
    peaks_in += 1
    p = rec["props"]
    try: ele = float(p.get("ele")) if p.get("ele") not in (None, "") else None
    except Exception: ele = None
    peaks.append({"name": p.get("name") or "", "ele": ele, "lng": round(g.x, 5), "lat": round(g.y, 5), "rank": int(p.get("rank") or 99), "class": p.get("class","")})
# dedupe
seen=set(); pk=[]
for x in peaks:
    k=(x["name"], round(x["lng"],3), round(x["lat"],3))
    if k in seen: continue
    seen.add(k); pk.append(x)
named_pk = [x for x in pk if x["name"]]
named_pk.sort(key=lambda x: (-(x["ele"] or -1), x["rank"]))
print("PEAKS in", peaks_in, "unique", len(pk), "named", len(named_pk), "top", [(x["name"],x["ele"],x["lng"],x["lat"]) for x in named_pk[:25]], flush=True)

# ---------------- park ----------------
parks_in = 0; parks = []
for rec in iter_ndjson("park"):
    g = clip_geom(rec["geometry"], "poly" if rec["geomType"] == 3 else "point")
    if g is None: continue
    parks_in += 1
    p = rec["props"]; nm = p.get("name")
    if not nm: continue
    c = g.representative_point(); area = (g.area * KM_LNG * KM_LAT) if g.geom_type in ("Polygon","MultiPolygon") else 0.0
    parks.append({"name": nm, "class": p.get("class",""), "lng": round(c.x,5), "lat": round(c.y,5), "area_km2": round(area,3), "geomType": g.geom_type})
seen=set(); pr=[]
for x in parks:
    k=(x["name"], round(x["lng"],2), round(x["lat"],2))
    if k in seen: continue
    seen.add(k); pr.append(x)
pr.sort(key=lambda x: -x["area_km2"])
print("PARKS in", parks_in, "unique named", len(pr), "top", [(x["name"],x["area_km2"],x["class"]) for x in pr[:20]], flush=True)

report["layers"]["water"] = {"decoded": 13102, "clippedPolygons": water_total, "outsideDropped": water_outside, "classes": dict(water_by_class.most_common()), "lakesKept": len(lakes_keep), "riverPolygonsKept": len(rivers_keep), "lakeAreaKm2": round(sum(a for _,a in lakes_keep),1), "riverPolyAreaKm2": round(sum(a for _,a in rivers_keep),1)}
report["layers"]["waterway"] = {"decoded": 2634, "clippedFeatures": ww_in, "outsideDropped": ww_out, "classes": dict(ww_classes.most_common()), "namedRiversMerged": len(rivers)}
report["layers"]["water_name"] = {"decoded": 1118, "insideOrBuffer": wn_in, "classes": dict(wn_classes.most_common()), "uniqueLabels": len(wl)}
report["layers"]["mountain_peak"] = {"decoded": 2554, "insideOrBuffer": peaks_in, "namedUnique": len(named_pk)}
report["layers"]["park"] = {"decoded": 821, "insideOrBuffer": parks_in, "uniqueNamed": len(pr)}
# Save clipped GeoJSON per layer (audit; not all shipped)
for layer in TARGET:
    feats = []
    if layer == "water":
        feats = water_raw
    elif layer == "waterway":
        feats = [{"name": r["name"], "class": r["class"], "len_km": r["len_km"], "geometry": mapping(MultiLineString(r["parts"]) if len(r["parts"])>1 else r["parts"][0])} for r in rivers]
    elif layer == "mountain_peak": feats = pk
    elif layer == "place": feats = places_all
    elif layer == "water_name": feats = wl
    elif layer == "park": feats = pr
    json.dump({"type":"FeatureCollection","features":feats}, open(os.path.join(OUT, layer + ".geojson"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
report["clippedFeatureCounts"] = {k: len(json.load(open(os.path.join(OUT, k + ".geojson"), encoding="utf-8"))["features"]) for k in TARGET}
json.dump(report, open(os.path.join(OSM, "clip-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("SAVED", json.dumps(report["clippedFeatureCounts"]))
# dump helpers for next step
json.dump({"lakes": [{"area_km2": round(a,2), "geometry": mapping(q)} for q,a in lakes_keep], "rivers_poly": [{"area_km2": round(a,2), "geometry": mapping(q)} for q,a in rivers_keep]}, open(os.path.join(OSM, "water_polygons_kept.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
