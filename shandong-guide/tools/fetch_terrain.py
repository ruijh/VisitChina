# -*- coding: utf-8 -*-
"""下载 AWS Terrain Tiles (terrarium) 并重采样为等经纬度网格高程，保存 .npy 与预览 PNG。"""
import os, math, io, sys
from concurrent.futures import ThreadPoolExecutor
import urllib.request
import numpy as np
from PIL import Image

ROOT = r"E:\3D地图\shandong-guide"
TILE_DIR = os.path.join(ROOT, "data", "terrain", "tiles")
os.makedirs(TILE_DIR, exist_ok=True)

Z = 8
LON0, LON1 = 114.6, 123.0
LAT0, LAT1 = 34.2, 38.8
W, H = 2048, 1396
UA = "Shandong3DGuide/1.0 (local build script; contact: local)"


def lon2x(lon, z):
    return (lon + 180.0) / 360.0 * 256 * (2 ** z)


def lat2y(lat, z):
    r = math.radians(lat)
    return (1.0 - math.asinh(math.tan(r)) / math.pi) / 2.0 * 256 * (2 ** z)


def fetch(x, y):
    p = os.path.join(TILE_DIR, f"{Z}_{x}_{y}.png")
    if os.path.exists(p) and os.path.getsize(p) > 100:
        return p
    url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read()
            with open(p, "wb") as f:
                f.write(data)
            return p
        except Exception as e:  # noqa
            err = e
    raise RuntimeError(f"failed {url}: {err}")


def main():
    x0, x1 = int(lon2x(LON0, Z) // 256), int(lon2x(LON1, Z) // 256)
    y0, y1 = int(lat2y(LAT1, Z) // 256), int(lat2y(LAT0, Z) // 256)
    jobs = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    print("tiles", x0, x1, y0, y1, len(jobs))
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda t: fetch(*t), jobs))

    mw, mh = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
    mosaic = np.zeros((mh, mw, 3), dtype=np.float32)
    for (x, y) in jobs:
        im = np.asarray(Image.open(os.path.join(TILE_DIR, f"{Z}_{x}_{y}.png")).convert("RGB"), dtype=np.float32)
        mosaic[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = im
    elev = (mosaic[..., 0] * 256.0 + mosaic[..., 1] + mosaic[..., 2] / 256.0) - 32768.0
    print("mosaic", mosaic.shape, "elev range", float(elev.min()), float(elev.max()))

    lon = LON0 + (np.arange(W) + 0.5) / W * (LON1 - LON0)
    lat = LAT1 - (np.arange(H) + 0.5) / H * (LAT1 - LAT0)
    X = (lon + 180.0) / 360.0 * 256 * (2 ** Z) - x0 * 256 - 0.5
    r = np.radians(lat)
    Y = (1.0 - np.arcsinh(np.tan(r)) / math.pi) / 2.0 * 256 * (2 ** Z) - y0 * 256 - 0.5
    x0i = np.clip(np.floor(X).astype(int), 0, mw - 2); fx = np.clip(X - x0i, 0, 1)
    y0i = np.clip(np.floor(Y).astype(int), 0, mh - 2); fy = np.clip(Y - y0i, 0, 1)
    e00 = elev[np.ix_(y0i, x0i)]; e01 = elev[np.ix_(y0i, x0i + 1)]
    e10 = elev[np.ix_(y0i + 1, x0i)]; e11 = elev[np.ix_(y0i + 1, x0i + 1)]
    fx = fx[None, :]; fy = fy[:, None]
    grid = (e00 * (1 - fx) + e01 * fx) * (1 - fy) + (e10 * (1 - fx) + e11 * fx) * fy
    grid = grid.astype(np.float32)
    np.save(os.path.join(ROOT, "data", "terrain", "dem.npy"), grid)
    print("grid", grid.shape, "min", float(grid.min()), "max", float(grid.max()))
    prev = np.clip((grid + 50) / 1700.0, 0, 1)
    Image.fromarray((prev * 255).astype(np.uint8)).save(os.path.join(ROOT, "data", "terrain", "dem_preview.png"))


if __name__ == "__main__":
    main()
