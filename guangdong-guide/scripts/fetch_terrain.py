# -*- coding: utf-8 -*-
"""Download real Mapzen Terrarium tiles (z9 and z10) for the Guangdong bbox and audit every tile."""
import io, json, math, time, hashlib, datetime, urllib.request, threading, concurrent.futures
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BBOX = [109.55, 20.12, 117.45, 25.65]  # lon_min, lat_min, lon_max, lat_max (research bbox, covers Guangdong)
URL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
UA = 'Guangdong20StopOfflineMap/1.0 (terrain research; independent province project)'
OUT = ROOT / 'data/terrain'
ZV = [9, 10]

def tile_range(z):
    x0 = int(math.floor((BBOX[0] + 180) / 360 * (2 ** z)))
    x1 = int(math.floor((BBOX[2] + 180) / 360 * (2 ** z)))
    y0 = int(math.floor((1 - math.asinh(math.tan(math.radians(BBOX[3]))) / math.pi) / 2 * (2 ** z)))
    y1 = int(math.floor((1 - math.asinh(math.tan(math.radians(BBOX[1]))) / math.pi) / 2 * (2 ** z)))
    return x0, x1, y0, y1

def fetch_one(z, x, y, tries=5):
    url = URL.format(z=z, x=x, y=y)
    dest = OUT / ('z%d' % z) / ('%d_%d.png' % (x, y)); dest.parent.mkdir(parents=True, exist_ok=True)
    last = None; t0 = time.time()
    for att in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                b = r.read(); status = getattr(r, 'status', 200); ct = r.headers.get('Content-Type')
            if not b: raise ValueError('empty response')
            im = Image.open(io.BytesIO(b)); im.load()
            if im.size != (256, 256): raise ValueError('unexpected tile size %s' % (im.size,))
            im = im.convert('RGB'); arr = np.asarray(im).astype(np.float64)
            elev = arr[..., 0] * 256.0 + arr[..., 1] + arr[..., 2] / 256.0 - 32768.0
            dest.write_bytes(b)
            return {'z': z, 'x': x, 'y': y, 'url': url, 'file': str(dest.relative_to(ROOT)), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(),
                    'status': status, 'contentType': ct, 'attempts': att, 'downloadSeconds': round(time.time() - t0, 3), 'decoded': True, 'pixelSize': [256, 256],
                    'elevationMin': round(float(elev.min()), 2), 'elevationMax': round(float(elev.max()), 2), 'elevationMean': round(float(elev.mean()), 2),
                    'encoding': 'R*256 + G + B/256 - 32768 (metres)'}
        except Exception as e:
            last = repr(e)
            if att < tries: time.sleep(0.8 * (2 ** (att - 1)))
    return {'z': z, 'x': x, 'y': y, 'url': url, 'file': str(dest.relative_to(ROOT)) if dest.exists() else None, 'status': 'failed', 'attempts': tries, 'error': last}

def main():
    jobs = []
    for z in ZV:
        x0, x1, y0, y1 = tile_range(z)
        print('z%d range x=%d..%d y=%d..%d count=%d' % (z, x0, x1, y0, y1, (x1-x0+1)*(y1-y0+1)), flush=True)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): jobs.append((z, x, y))
    records = []; failures = []; lock = threading.Lock(); done = [0]
    def work(job):
        rec = fetch_one(*job)
        with lock:
            done[0] += 1
            if rec.get('status') == 'failed': failures.append(rec)
            else: records.append(rec)
            if done[0] % 30 == 0 or done[0] == len(jobs):
                print('progress %d/%d ok=%d fail=%d' % (done[0], len(jobs), len(records), len(failures)), flush=True)
                manifest = {'auditedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'provider': 'Mapzen Terrarium via AWS Terrain Tiles (elevation-tiles-prod)', 'urlTemplate': URL, 'bboxLonLat': BBOX, 'encoding': 'elevation_m = R*256 + G + B/256 - 32768', 'zoomLevels': ZV,
                            'plannedCount': len(jobs), 'completedCount': len(records), 'failedCount': len(failures), 'tiles': sorted(records, key=lambda r: (r['z'], r['x'], r['y'])), 'failures': failures}
                (OUT / 'tiles-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        list(ex.map(work, jobs))
    manifest = json.loads((OUT / 'tiles-manifest.json').read_text(encoding='utf-8'))
    manifest['completedAt'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    manifest['summary'] = {'byZoom': {str(z): {'ok': sum(1 for r in records if r['z'] == z), 'failed': sum(1 for r in failures if r['z'] == z), 'range': tile_range(z)} for z in ZV}}
    (OUT / 'tiles-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print('DONE terrain ok=%d failed=%d' % (len(records), len(failures)), flush=True)

if __name__ == '__main__':
    main()
