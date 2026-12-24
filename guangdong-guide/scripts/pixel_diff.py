# -*- coding: utf-8 -*-
"""Compare two frozen-frame screenshots pixel by pixel (Pillow + numpy) and bind result to HTML SHA-256."""
import sys, json, hashlib, datetime
from pathlib import Path
from PIL import Image, ImageChops
import numpy as np

a_path, b_path, out_path, html_sha = sys.argv[1:5]
a = Image.open(a_path).convert('RGB')
b = Image.open(b_path).convert('RGB')
if a.size != b.size:
    raise SystemExit('size mismatch: %s vs %s' % (a.size, b.size))
arr = np.asarray(ImageChops.difference(a, b), dtype=np.int16)
per_pixel = arr.max(axis=2)
changed = int((per_pixel > 0).sum())
obvious = int((per_pixel > 8).sum())
res = {
    'tool': 'PIL ' + Image.__version__ + ' + numpy ' + np.__version__,
    'when': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'width': a.size[0], 'height': a.size[1], 'pixels': a.size[0] * a.size[1],
    'changedPixels': changed, 'obviousThreshold': 8, 'obviousChangedPixels': obvious,
    'maxChannelDiff': int(arr.max()) if arr.size else 0,
    'identical': bool(changed == 0 and int(arr.max()) == 0),
    'screenshotA': {'file': Path(a_path).name, 'sha256': hashlib.sha256(Path(a_path).read_bytes()).hexdigest(), 'bytes': Path(a_path).stat().st_size},
    'screenshotB': {'file': Path(b_path).name, 'sha256': hashlib.sha256(Path(b_path).read_bytes()).hexdigest(), 'bytes': Path(b_path).stat().st_size},
    'htmlSha256': html_sha,
}
Path(out_path).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding='utf-8')
print('PIXEL ' + json.dumps({k: res[k] for k in ('width', 'height', 'pixels', 'changedPixels', 'obviousChangedPixels', 'maxChannelDiff', 'identical')}))
