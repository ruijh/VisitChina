# -*- coding: utf-8 -*-
"""Download Hunan DataV boundaries and Mapzen Terrarium DEM tiles.
This file lives at the project root because the existing extensionless
"scripts" file belongs to the host project's verification tooling.
"""
import concurrent.futures
import datetime as dt
import hashlib
import io
import json
import math
from pathlib import Path
import time
import urllib.request
from PIL import Image

ROOT = Path(__file__).resolve().parent
GEO = ROOT / "data" / "geo"
DEM = ROOT / "data" / "dem"
RESEARCH = ROOT / "research"
BBOX = {"lng0": 108.35, "lat0": 24.05, "lng1": 114.75, "lat1": 30.65}
ZOOM = 9
UA = "HunanGuideGeoInput/1.0 (offline educational map)"
DATAV = "https://geo.datav.aliyun.com/areas_v3/bound"
DEM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium"


def get(url, attempts=5):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=90) as response:
                if response.status != 200:
                    raise RuntimeError("HTTP " + str(response.status))
                data = response.read()
            if not data:
                raise RuntimeError("empty response")
            return data
        except Exception:
            if attempt + 1 == attempts:
                raise
            time.sleep(1.5 * (attempt + 1))


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def utc_now():
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def main():
    generated = utc_now()
    boundary_sources = {}
    for code, filename in (("430000_full", "hunan_full.json"), ("430000", "hunan_outline.json")):
        url = f"{DATAV}/{code}.json"
        raw = get(url)
        doc = json.loads(raw)
        assert doc.get("type") == "FeatureCollection", url
        if code == "430000_full":
            assert len(doc["features"]) == 14, "Hunan must have 14 prefecture-level administrative units"
            codes = {f["properties"]["adcode"] for f in doc["features"]}
            assert len(codes) == 14 and all(430100 <= code <= 439999 and code % 100 == 0 for code in codes), "Expected 14 Hunan prefecture-level adcodes, including 433100 Xiangxi"
        else:
            assert [f["properties"]["adcode"] for f in doc["features"]] == [430000]
        GEO.mkdir(parents=True, exist_ok=True)
        (GEO / filename).write_bytes(raw)
        boundary_sources[filename] = {
            "source": "Gaode DataV.GeoAtlas areas_v3", "url": url,
            "coordinateSystem": "GCJ-02 (source GeoJSON; build converts to WGS84)",
            "contentType": "GeoJSON FeatureCollection", "featureCount": len(doc["features"]),
            "downloadedAt": generated, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        }
        print(filename, "features", len(doc["features"]), "bytes", len(raw), flush=True)

    n = 2 ** ZOOM
    def tx(lng):
        return math.floor((lng + 180) / 360 * n)
    def ty(lat):
        r = math.radians(lat)
        return math.floor((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n)
    x0, x1, y0, y1 = tx(BBOX["lng0"]) - 1, tx(BBOX["lng1"]) + 1, ty(BBOX["lat1"]) - 1, ty(BBOX["lat0"]) + 1
    DEM.mkdir(parents=True, exist_ok=True)

    def fetch_tile(pos):
        x, y = pos
        name = f"{ZOOM}_{x}_{y}.png"
        path = DEM / name
        raw = None
        if path.is_file() and path.stat().st_size > 100:
            try:
                with Image.open(path) as image:
                    assert image.size == (256, 256)
                    image.verify()
                raw = path.read_bytes()
            except Exception:
                raw = None
        if raw is None:
            raw = get(f"{DEM_URL}/{ZOOM}/{x}/{y}.png")
            with Image.open(io.BytesIO(raw)) as image:
                assert image.size == (256, 256)
                image.verify()
            path.write_bytes(raw)
        return {"x": x, "y": y, "file": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    coords = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    print("DEM tiles", len(coords), "z", ZOOM, "x", x0, x1, "y", y0, y1, flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        records = []
        for record in pool.map(fetch_tile, coords):
            records.append(record)
            if len(records) % 20 == 0:
                print("DEM", len(records), "/", len(coords), flush=True)
    meta = {
        "zoom": ZOOM, "x0": x0, "x1": x1, "y0": y0, "y1": y1,
        "bbox": BBOX, "encoding": "Terrarium: R*256 + G + B/256 - 32768 metres",
        "source": "Mapzen Terrain Tiles on AWS Open Data",
        "urlTemplate": f"{DEM_URL}/{{z}}/{{x}}/{{y}}.png",
        "downloadedAt": generated, "tiles": records,
    }
    save_json(DEM / "tiles.json", meta)
    dem_source = {
        "source": "Mapzen Terrain Tiles (AWS Open Data)",
        "urlTemplate": f"{DEM_URL}/{{z}}/{{x}}/{{y}}.png",
        "encoding": meta["encoding"], "downloadedAt": generated,
        "bbox": BBOX, "zoom": ZOOM, "x0": x0, "x1": x1, "y0": y0, "y1": y1,
        "tileCount": len(records), "bytes": sum(t["bytes"] for t in records),
        "pixelWidth": (x1 - x0 + 1) * 256, "pixelHeight": (y1 - y0 + 1) * 256,
        "metadataFile": "data/dem/tiles.json",
    }
    print("DONE DEM", len(records), "tiles", dem_source["bytes"], "bytes", flush=True)
    return generated, boundary_sources, dem_source


if __name__ == "__main__":
    generated, boundaries, dem = main()
    path = RESEARCH / "geo-sources.json"
    base = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    base.update({
        "province": "湖南省", "adcode": 430000, "generatedAt": generated,
        "commonBbox": BBOX,
        "coordinatePolicy": "DataV source coordinates are GCJ-02; OSM and DEM geographic sampling are WGS84/Web Mercator. The build converts DataV to WGS84.",
        "boundaries": boundaries, "dem": dem,
    })
    save_json(path, base)
