# -*- coding: utf-8 -*-
"""Download OpenFreeMap z10 MVT tiles for Guangxi bbox using the live versioned TileJSON template."""
import hashlib, json, math, os, time, requests
from concurrent.futures import ThreadPoolExecutor, as_completed
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "geo", "osm")
os.makedirs(OUT, exist_ok=True)
tj = json.load(open(os.path.join(OUT, "tilejson.json"), encoding="utf-8"))
tpl = tj["tiles"][0]
print("TEMPLATE", tpl, flush=True)
Z = 10
b = json.load(open(os.path.join(ROOT, "data", "geo", "boundary_wgs84.json"), encoding="utf-8"))["province"]
# bbox from province geometry
coords = []
def collect(c):
    if isinstance(c[0], (int, float)): coords.append(c)
    else:
        for x in c: collect(x)
collect(b["geometry"]["coordinates"])
minx = min(c[0] for c in coords); maxx = max(c[0] for c in coords); miny = min(c[1] for c in coords); maxy = max(c[1] for c in coords)
M = 0.06
lng0, lng1, lat0, lat1 = minx - M, maxx + M, miny - M, maxy + M
def lon2x(lon, z): return int(math.floor((lon + 180.0) / 360.0 * (2 ** z)))
def lat2y(lat, z):
    rad = math.radians(lat)
    return int(math.floor((1.0 - math.log(math.tan(rad) + 1.0 / math.cos(rad)) / math.pi) / 2.0 * (2 ** z)))
x0, x1 = lon2x(lng0, Z), lon2x(lng1, Z); y0, y1 = lat2y(lat1, Z), lat2y(lat0, Z)
jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
print("BBOX", lng0, lng1, lat0, lat1, "z", Z, "x", x0, x1, "y", y0, y1, "tiles", len(jobs), flush=True)
H = {"User-Agent": "GuangxiTravelMap/1.0 (offline map; independent Guangxi OSM data)", "Accept": "application/x-protobuf,*/*"}
def fetch(x, y):
    url = tpl.replace("{z}", str(Z)).replace("{x}", str(x)).replace("{y}", str(y))
    fn = os.path.join(OUT, "z%d" % Z, str(x), "%d.pbf" % y)
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    for attempt in range(4):
        try:
            r = requests.get(url, headers=H, timeout=35)
            body = r.content; ct = r.headers.get("content-type", "")
            empty_ok = r.status_code in (200, 204) and (len(body) > 0 or r.status_code == 204 or ct.startswith("application/x-protobuf"))
            is_html = b"<html" in body[:300].lower() or b"<!doctype" in body[:300].lower()
            if r.status_code == 200 and not is_html:
                open(fn, "wb").write(body)
                return {"z": Z, "x": x, "y": y, "url": url, "file": os.path.relpath(fn, ROOT).replace("\\", "/"), "status": r.status_code, "contentType": ct, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "downloadedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "empty": len(body) == 0, "ok": True, "attempt": attempt + 1}
            print("BAD", x, y, r.status_code, len(body), ct[:30], flush=True)
        except Exception as e:
            print("ERR", x, y, attempt, repr(e)[:80], flush=True)
        time.sleep(1.0 + attempt * 1.2)
    return {"z": Z, "x": x, "y": y, "url": url, "ok": False, "attempts": 4}
res = []
with ThreadPoolExecutor(max_workers=10) as ex:
    futs = {ex.submit(fetch, x, y): (x, y) for x, y in jobs}
    for f in as_completed(futs):
        res.append(f.result())
res.sort(key=lambda t: (t["y"], t["x"]))
ok = [r for r in res if r.get("ok")]; empties = [r for r in ok if r["empty"]]
print("DOWNLOADED", len(ok), "/", len(res), "bytes", sum(r["bytes"] for r in ok), "empty", len(empties), flush=True)
manifest = {"generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "tilejsonUrl": "https://tiles.openfreemap.org/planet", "tilejsonFile": "data/geo/osm/tilejson.json", "template": tpl, "release": tpl.split("/planet/")[1].split("/")[0] if "/planet/" in tpl else "", "zoom": Z, "bbox": [lng0, lat0, lng1, lat1], "xRange": [x0, x1], "yRange": [y0, y1], "tileCount": len(jobs), "okCount": len(ok), "emptyCount": len(empties), "failedCount": len(res) - len(ok), "totalBytes": sum(r["bytes"] for r in ok), "tiles": res}
json.dump(manifest, open(os.path.join(OUT, "tiles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("OK" if len(ok) == len(res) else "INCOMPLETE", "empty tiles", [(r["x"], r["y"]) for r in empties][:20])
