# -*- coding: utf-8 -*-
"""DEM 审计：独立下载的 Mapzen Terrarium z9 瓦片，按 R*256+G+B/256-32768 解码，统计安徽境内像元。"""
import json, os, hashlib
import numpy as np
from PIL import Image
R = r"E:\3D地图\anhui-guide"
meta = json.load(open(os.path.join(R, "data", "dem", "tiles.json"), encoding="utf-8"))
Z, x0, x1, y0, y1 = meta["zoom"], meta["x0"], meta["x1"], meta["y0"], meta["y1"]
M = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
N = len(meta["tiles"]); bad = []; hashes_ok = 0
for t in meta["tiles"]:
    fp = os.path.join(R, "data", "dem", t["file"])
    b = open(fp, "rb").read()
    if hashlib.sha256(b).hexdigest() == t.get("sha256"): hashes_ok += 1
    a = np.asarray(Image.open(fp).convert("RGB"), np.float32)
    if a.shape[:2] != (256, 256): bad.append(t)
    M[(t["y"] - y0) * 256:(t["y"] - y0 + 1) * 256, (t["x"] - x0) * 256:(t["x"] - x0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
n = 2 ** Z
# 省界像元掩膜（WGS84 outline）
from PIL import ImageDraw
outline = json.load(open(os.path.join(R, "data", "geo", "anhui_outline_wgs84.json"), encoding="utf-8"))
geom = outline["features"][0]["geometry"]
polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
im = Image.new("L", (M.shape[1], M.shape[0]), 0); dr = ImageDraw.Draw(im)
def px(lng, lat):
    x = (lng + 180.0) / 360.0 * n * 256 - x0 * 256
    rad = np.radians(lat)
    y = (1 - np.log(np.tan(rad) + 1 / np.cos(rad)) / np.pi) / 2 * n * 256 - y0 * 256
    return (float(x), float(y))
for poly in polys:
    dr.polygon([px(c[0], c[1]) for c in poly[0]], fill=1)
    for hole in poly[1:]:
        dr.polygon([px(c[0], c[1]) for c in hole], fill=0)
mask = np.asarray(im) > 0
vals = M[mask]
pos = vals[vals > -900]
res = {"generatedAt": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
       "source": meta.get("source", "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"),
       "zoom": Z, "tileRange": {"x": [x0, x1], "y": [y0, y1]}, "tileCount": N, "tileSize": [256, 256], "allTiles256": len(bad) == 0,
       "sha256VerifiedTiles": hashes_ok, "mosaicSize": [int(M.shape[1]), int(M.shape[0])],
       "decodeFormula": "elevation_m = R*256 + G + B/255... → R*256 + G + B/256 - 32768",
       "fullMosaicMinMax": [float(M.min()), float(M.max())],
       "provincePixels": int(mask.sum()), "provinceValidPixels": int(pos.size),
       "provinceVoidPixels": int((vals <= -100).sum()),
       "provinceValidStats_m": {"min": float(pos.min()), "p1": float(np.percentile(pos, 1)), "p50": float(np.percentile(pos, 50)), "p99": float(np.percentile(pos, 99)), "mean": float(pos.mean()), "max": float(pos.max())},
       "voidThreshold_m": -100, "note": "省域外像元（含安徽 bbox 内邻省瓦片）不用于地形渲染；水体/空值像元（约 -1000 以下）在 build_data.py 中裁剪为 0；DEM 为 Mapzen Terrarium 公共瓦片，仅作地形示意，不作测绘依据。"}
json.dump(res, open(os.path.join(R, "data", "dem", "audit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: res[k] for k in ("tileCount", "allTiles256", "sha256VerifiedTiles", "mosaicSize", "provincePixels", "provinceVoidPixels", "provinceValidStats_m")}, ensure_ascii=False))
