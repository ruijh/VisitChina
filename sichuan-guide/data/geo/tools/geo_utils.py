"""Shared Web-Mercator, HTTP and atomic JSON helpers (Sichuan only)."""
import hashlib
import json
import math
import os
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
WORK = (97.25, 25.75, 108.85, 34.6)
UA = "SichuanGuideGeoInput/1.0 (offline z10 download for sichuan-guide; 3 workers)"


def tile_x(lon, zoom):
    return (lon + 180.0) / 360.0 * (2 ** zoom)


def tile_y(lat, zoom):
    lat = max(-85.0511287798, min(85.0511287798, lat))
    return (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * (2 ** zoom)


def lon_at(x, z):
    return x / (2 ** z) * 360.0 - 180.0


def lat_at(y, z):
    return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / (2 ** z)))))


def padded_tiles(bbox, padding, z):
    x0, y0, x1, y1 = bbox
    return [(z, x, y)
            for x in range(math.floor(tile_x(x0 - padding, z)), math.floor(tile_x(x1 + padding, z)) + 1)
            for y in range(math.floor(tile_y(y1 + padding, z)), math.floor(tile_y(y0 - padding, z)) + 1)]


def bbox_dict(bbox):
    return {"west": bbox[0], "south": bbox[1], "east": bbox[2], "north": bbox[3],
            "lng0": bbox[0], "lat0": bbox[1], "lng1": bbox[2], "lat1": bbox[3]}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    with Path(path).open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write(chr(10))
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def session():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Encoding": "gzip, deflate"})
    return s
