# -*- coding: utf-8 -*-
"""Download Guangxi DataV boundaries (raw GCJ-02 bytes preserved) and live OpenFreeMap TileJSON."""
import hashlib, json, os, time, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "geo", "datav", "raw")
os.makedirs(RAW, exist_ok=True)
H = {"User-Agent": "GuangxiTravelMap/1.0 (offline map; independent Guangxi data)"}
manifest = []
def fetch(url, dest, kind="json"):
    for attempt in range(5):
        try:
            r = requests.get(url, headers=H, timeout=45)
            ct = r.headers.get("content-type", "")
            body = r.content
            ok = r.status_code == 200 and len(body) > 100 and (b"<html" not in body[:500].lower())
            if kind == "json":
                try:
                    parsed = r.json(); ok = ok and isinstance(parsed, (dict, list))
                except Exception: ok = False
            if ok:
                with open(dest, "wb") as f: f.write(body)
                rec = {"url": url, "file": os.path.relpath(dest, ROOT).replace("\\", "/"), "status": r.status_code, "contentType": ct, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "downloadedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "attempt": attempt + 1, "ok": True}
                manifest.append(rec); print("OK", rec["file"], rec["bytes"], rec["sha256"][:12], flush=True); return rec
            print("BAD", r.status_code, len(body), url, flush=True)
        except Exception as e:
            print("ERR", attempt, url, repr(e)[:100], flush=True)
        time.sleep(1.5 * (attempt + 1))
    rec = {"url": url, "file": os.path.relpath(dest, ROOT).replace("\\", "/"), "ok": False, "attempts": 5}
    manifest.append(rec); print("FAILED", url, flush=True); return rec

prov = fetch("https://geo.datav.aliyun.com/areas_v3/bound/450000.json", os.path.join(RAW, "450000.json"))
full = fetch("https://geo.datav.aliyun.com/areas_v3/bound/450000_full.json", os.path.join(RAW, "450000_full.json"))
if not full.get("ok"): raise SystemExit("450000_full download failed")
data = json.load(open(os.path.join(RAW, "450000_full.json"), encoding="utf-8"))
cities = []
for feat in data["features"]:
    p = feat["properties"]; code = str(p.get("adcode")); nm = p.get("name")
    cities.append({"adcode": code, "name": nm})
    fetch("https://geo.datav.aliyun.com/areas_v3/bound/%s_full.json" % code, os.path.join(RAW, code + "_full.json"))
r = None
for attempt in range(5):
    try:
        r = requests.get("https://tiles.openfreemap.org/planet", headers=H, timeout=40)
        tj = r.json()
        if r.status_code == 200 and tj.get("tiles"): break
    except Exception as e:
        print("TILEJSON ERR", attempt, repr(e)[:100], flush=True)
    time.sleep(2 * (attempt + 1))
if not r or r.status_code != 200: raise SystemExit("tilejson failed")
os.makedirs(os.path.join(ROOT, "data", "geo", "osm"), exist_ok=True)
with open(os.path.join(ROOT, "data", "geo", "osm", "tilejson.json"), "wb") as f: f.write(r.content)
print("TILEJSON", r.status_code, len(r.content), tj.get("tiles"), flush=True)
meta = {"datav": manifest, "cities": cities, "tilejson": {"url": "https://tiles.openfreemap.org/planet", "file": "data/geo/osm/tilejson.json", "tiles": tj.get("tiles"), "rawSha256": hashlib.sha256(r.content).hexdigest()}}
json.dump(meta, open(os.path.join(ROOT, "data", "geo", "datav", "download-manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(meta, open(os.path.join(ROOT, "research", "datav-osm-source-manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("CITIES", [(c["adcode"], c["name"]) for c in cities])
