# -*- coding: utf-8 -*-
import hashlib, io, json, math, os, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT / 'data' / 'dem'; OUT.mkdir(parents=True, exist_ok=True)
BBOX = dict(lng0=115.6, lng1=121.0, lat0=23.2, lat1=28.7)
Z = 9; N = 2 ** Z
SOURCE = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
UA = 'FujianGuideGeoInput/1.0 (independent offline educational 3D map)'
def tx(lng): return int((lng + 180) / 360 * N)
def ty(lat): return int((1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * N)
x0, x1 = tx(BBOX['lng0']) - 1, tx(BBOX['lng1']) + 1; y0, y1 = ty(BBOX['lat1']) - 1, ty(BBOX['lat0']) + 1
positions = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
def inspect(path):
    try:
        with Image.open(path) as im:
            if im.size != (256, 256) or im.mode != 'RGB': return None
            im.verify()
        return path.stat().st_size
    except Exception: return None
def one(pos):
    x, y = pos; file = OUT / f'{Z}_{x}_{y}.png'; size = inspect(file)
    if size: return dict(x=x, y=y, file=file.name, bytes=size, sha256=hashlib.sha256(file.read_bytes()).hexdigest(), status='cached')
    url = SOURCE.format(z=Z, x=x, y=y)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=75) as response:
                data = response.read(8 * 1024 * 1024 + 1); ct = response.headers.get('Content-Type', '')
            if len(data) > 8 * 1024 * 1024: raise ValueError('DEM 响应过大')
            if 'image/png' not in ct and not data[:8].startswith(b'\x89PNG'): raise ValueError('非 PNG: ' + ct)
            with Image.open(io.BytesIO(data)) as im:
                if im.size != (256, 256) or im.mode != 'RGB': raise ValueError('DEM 尺寸或颜色模式错误')
                im.verify()
            tmp = OUT / (file.name + '.part'); tmp.write_bytes(data); os.replace(tmp, file)
            return dict(x=x, y=y, file=file.name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), status='downloaded')
        except Exception as exc:
            print('Retry', file.name, attempt + 1, repr(exc), flush=True); time.sleep(2 + attempt * 2)
    raise RuntimeError('DEM failed: ' + url)
records = []; failures = []
with ThreadPoolExecutor(max_workers=4) as pool:
    jobs = {pool.submit(one, pos): pos for pos in positions}
    for future in as_completed(jobs):
        try: records.append(future.result())
        except Exception as exc:
            failures.append(dict(x=jobs[future][0], y=jobs[future][1], error=str(exc))); print(exc, flush=True)
records.sort(key=lambda t: (t['x'], t['y']))
meta = dict(source='Mapzen Terrarium / AWS Open Data (Terrain Tiles)', urlTemplate=SOURCE, accessedAt=datetime.now(timezone.utc).isoformat(), userAgent=UA, zoom=Z, x0=x0, x1=x1, y0=y0, y1=y1, bbox=BBOX, expectedTiles=len(positions), complete=not failures and len(records) == len(positions), failures=failures, decode='elevation_m = R*256 + G + B/256 - 32768', tiles=records)
(OUT / 'tiles.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print('DEM', len(records), '/', len(positions), 'failures', len(failures), flush=True)
if failures: raise SystemExit(1)