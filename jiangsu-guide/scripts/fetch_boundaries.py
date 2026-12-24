# -*- coding: utf-8 -*-
"""Download Jiangsu DataV boundaries (raw GCJ-02 bytes preserved) and OpenFreeMap TileJSON."""
import hashlib, json, os, time, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "geo", "datav", "raw")
os.makedirs(RAW, exist_ok=True)
H = {"User-Agent": "JiangsuTravelMap/1.0 (offline map; independent Jiangsu data)"}
manifest = []
def fetch(url, dest, kind="json"):
    for attempt in range(4):
        try:
            r = requests.get(url, headers=H, timeout=40)
            ct = r.headers.get("content-type", "")
            body = r.content
            ok = r.status_code == 200 and len(body) > 100 and (b"<html" not in body[:500].lower())
            if kind == "json":
                try: parsed = r.json(); ok = ok and isinstance(parsed, (dict, list))
                except Exception: ok = False
            if ok:
                with open(dest, "wb") as f: f.write(body)
                rec = {"url": url, "file": os.path.relpath(dest, ROOT).replace("\\", "/"), "status": r.status_code, "contentType": ct, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "downloadedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "attempt": attempt + 1, "ok": True}
                manifest.append(rec); print("OK", rec["file"], rec["bytes"], rec["sha256"][:12], flush=True); return rec
            print("BAD", r.status_code, len(body), url, flush=True)
        except Exception as e:
            print("ERR", attempt, url, repr(e)[:100], flush=True)
        time.sleep(1.5 * (attempt + 1))
    rec = {"url": url, "file": os.path.relpath(dest, ROOT).replace("\\", "/"), "ok": False, "attempts": 4}
    manifest.append(rec); print("FAILED", url, flush=True); return rec

prov = fetch("https://geo.datav.aliyun.com/areas_v3/bound/320000.json", os.path.join(RAW, "320000.json"))
full = fetch("https://geo.datav.aliyun.com/areas_v3/bound/320000_full.json", os.path.join(RAW, "320000_full.json"))
if not full.get("ok"): raise SystemExit("320000_full download failed")
data = json.load(open(os.path.join(RAW, "320000_full.json"), encoding="utf-8"))
cities = []
for feat in data["features"]:
    p = feat["properties"]; code = str(p.get("adcode")); nm = p.get("name")
    cities.append({"adcode": code, "name": nm})
    fetch("https://geo.datav.aliyun.com/areas_v3/bound/%s_full.json" % code, os.path.join(RAW, code + "_full.json"))
# OpenFreeMap TileJSON: use the real versioned template returned now
r = requests.get("https://tiles.openfreemap.org/planet", headers=H, timeout=30)
tj = r.json()
os.makedirs(os.path.join(ROOT, "data", "geo", "osm"), exist_ok=True)
with open(os.path.join(ROOT, "data", "geo", "osm", "tilejson.json"), "wb") as f: f.write(r.content)
print("TILEJSON", r.status_code, len(r.content), tj.get("tiles"))
meta = {"datav": manifest, "cities": cities, "tilejson": {"url": "https://tiles.openfreemap.org/planet", "file": "data/geo/osm/tilejson.json", "tiles": tj.get("tiles"), "rawSha256": hashlib.sha256(r.content).hexdigest()}}
json.dump(meta, open(os.path.join(ROOT, "data", "geo", "datav", "download-manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("CITIES", [(c["adcode"], c["name"]) for c in cities])
