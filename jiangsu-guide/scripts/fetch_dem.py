# -*- coding: utf-8 -*-
"""Download Mapzen Terrarium z9 elevation tiles covering Jiangsu; validate/decode."""
import hashlib, json, math, os, time, io, requests
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "dem")
os.makedirs(OUT, exist_ok=True)
Z = 9
MARGIN = 0.08
BBOX = {"lng0": 116.3581799162313 - MARGIN, "lng1": 121.97095441318233 + MARGIN, "lat0": 30.760269873353064 - MARGIN, "lat1": 35.12343447532816 + MARGIN}
def lon2tile(lon, z): return int(math.floor((lon + 180.0) / 360.0 * (2 ** z)))
def lat2tile(lat, z):
    rad = math.radians(lat)
    return int(math.floor((1.0 - math.log(math.tan(rad) + 1.0 / math.cos(rad)) / math.pi) / 2.0 * (2 ** z)))
x0, x1 = lon2tile(BBOX["lng0"], Z), lon2tile(BBOX["lng1"], Z)
y0, y1 = lat2tile(BBOX["lat1"], Z), lat2tile(BBOX["lat0"], Z)
print("BBOX", BBOX, "z", Z, "x", x0, x1, "y", y0, y1, "tiles", (x1-x0+1)*(y1-y0+1), flush=True)
H = {"User-Agent": "JiangsuTravelMap/1.0 (offline map; independent Jiangsu DEM)"}

def fetch(x, y):
    url = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png" % (Z, x, y)
    fn = os.path.join(OUT, "%d_%d_%d.png" % (Z, x, y))
    for attempt in range(4):
        try:
            r = requests.get(url, headers=H, timeout=35)
            b = r.content
            if r.status_code == 200 and b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) > 200:
                im = Image.open(io.BytesIO(b)); im.load()
                if im.size == (256, 256) and im.mode in ("RGB", "RGBA"):
                    open(fn, "wb").write(b)
                    return {"z": Z, "x": x, "y": y, "url": url, "file": "data/dem/%d_%d_%d.png" % (Z, x, y), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "downloadedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "ok": True, "attempt": attempt + 1}
            print("BAD", x, y, r.status_code, len(b), flush=True)
        except Exception as e:
            print("ERR", x, y, attempt, repr(e)[:80], flush=True)
        time.sleep(1.0 + attempt)
    return {"z": Z, "x": x, "y": y, "url": url, "ok": False, "attempts": 4}

jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
res = []
with ThreadPoolExecutor(max_workers=5) as ex:
    futs = {ex.submit(fetch, x, y): (x, y) for x, y in jobs}
    for f in as_completed(futs):
        res.append(f.result())
res.sort(key=lambda t: (t["y"], t["x"]))
ok = [r for r in res if r.get("ok")]
print("DOWNLOADED", len(ok), "/", len(res), "bytes", sum(r["bytes"] for r in ok), flush=True)
if len(ok) != len(res):
    missing = [(r["x"], r["y"]) for r in res if not r.get("ok")]; print("MISSING", missing)
# build mosaic and decode
W = (x1 - x0 + 1) * 256; Hh = (y1 - y0 + 1) * 256
mosaic = np.full((Hh, W), np.nan, np.float32)
for t in ok:
    im = Image.open(os.path.join(ROOT, t["file"])).convert("RGB")
    a = np.asarray(im, dtype=np.float32)
    elev = a[..., 0] * 256.0 + a[..., 1] + a[..., 2] / 256.0 - 32768.0
    mosaic[(t["y"] - y0) * 256:(t["y"] - y0 + 1) * 256, (t["x"] - x0) * 256:(t["x"] - x0 + 1) * 256] = elev
valid = mosaic[np.isfinite(mosaic)]
def sample(lng, lat):
    n = 2 ** Z
    px = (lng + 180.0) / 360.0 * n * 256.0 - x0 * 256.0 - 0.5
    rad = math.radians(lat)
    py = (1.0 - math.log(math.tan(rad) + 1.0 / math.cos(rad)) / math.pi) / 2.0 * n * 256.0 - y0 * 256.0 - 0.5
    ix, iy = int(round(px)), int(round(py))
    ix = max(0, min(W - 1, ix)); iy = max(0, min(Hh - 1, iy))
    return float(mosaic[iy, ix])
manifest = {"generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "source": "Mapzen Terrarium elevation tiles (AWS Open Data)", "urlTemplate": "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png", "zoom": Z, "bbox": BBOX, "xRange": [x0, x1], "yRange": [y0, y1], "tileCount": len(jobs), "okCount": len(ok), "decode": "elevation_m = R*256 + G + B/256 - 32768", "mosaic": {"width": W, "height": Hh}, "elevationMinM": round(float(valid.min()), 2), "elevationMaxM": round(float(valid.max()), 2), "elevationMeanM": round(float(valid.mean()), 2), "tiles": res}
json.dump(manifest, open(os.path.join(OUT, "tiles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("ELEV min/max/mean", manifest["elevationMinM"], manifest["elevationMaxM"], manifest["elevationMeanM"], flush=True)
# quick traversal sanity points
for nm, lng, lat in [("南京中山陵附近", 118.8483, 32.0644), ("苏州拙政园附近", 120.6239, 31.3261), ("连云港花果山附近", 119.2949, 34.6454), ("盐城沿海", 120.5655, 33.5961), ("太湖", 120.2, 31.2)]:
    print("SAMPLE", nm, round(sample(lng, lat), 1), "m")
