# -*- coding: utf-8 -*-
"""比较两张 PNG 截图的明显变化像素数（逐像素 RGB 绝对差之和 > 阈值）。用法: pixel_diff.py a.png b.png [阈值]"""
import sys, json
from PIL import Image, ImageChops
import numpy as np
a = Image.open(sys.argv[1]).convert("RGB"); b = Image.open(sys.argv[2]).convert("RGB")
thr = int(sys.argv[3]) if len(sys.argv) > 3 else 30
if a.size != b.size:
    print(json.dumps({"changed": -1, "error": "size mismatch", "sizeA": a.size, "sizeB": b.size})); sys.exit(2)
d = np.abs(np.asarray(a, np.int16) - np.asarray(b, np.int16)).sum(axis=2)
changed = int((d > thr).sum())
print(json.dumps({"changed": changed, "totalPixels": int(d.size), "size": a.size, "threshold": thr, "maxDelta": int(d.max()), "meanDelta": float(d.mean())}))
