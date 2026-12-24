# -*- coding: utf-8 -*-
"""Download real OpenFreeMap z10 MVT tiles for the Guangdong research bbox using the actual versioned TileJSON template."""
import json, math, time, hashlib, datetime, urllib.request, threading, concurrent.futures
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; OFM = ROOT / 'data/geo/ofm'; TILES = OFM / 'tiles'
TILES.mkdir(parents=True, exist_ok=True)
BBOX = [109.55, 20.12, 117.45, 25.65]; Z = 10
UA = 'Guangdong20StopOfflineMap/1.0 (OSM vector tile research; independent province project)'
tj = json.loads((OFM / 'planet-tilejson.json').read_text(encoding='utf-8'))
template = tj['tiles'][0]
assert '{z}' in template and '{x}' in template and '{y}' in template

def tile_range(z):
    x0 = int(math.floor((BBOX[0] + 180) / 360 * (2 ** z))); x1 = int(math.floor((BBOX[2] + 180) / 360 * (2 ** z)))
    y0 = int(math.floor((1 - math.asinh(math.tan(math.radians(BBOX[3]))) / math.pi) / 2 * (2 ** z))); y1 = int(math.floor((1 - math.asinh(math.tan(math.radians(BBOX[1]))) / math.pi) / 2 * (2 ** z)))
    return x0, x1, y0, y1

def fetch_one(x, y, tries=5):
    url = template.replace('{z}', str(Z)).replace('{x}', str(x)).replace('{y}', str(y))
    dest = TILES / str(x) / (str(y) + '.pbf'); dest.parent.mkdir(parents=True, exist_ok=True)
    last = None; t0 = time.time()
    for att in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/x-protobuf,*/*'})
            with urllib.request.urlopen(req, timeout=40) as r:
                b = r.read(); status = getattr(r, 'status', 200); ct = r.headers.get('Content-Type', '')
            if status == 204:
                rec = {'z': Z, 'x': x, 'y': y, 'url': url, 'file': None, 'bytes': 0, 'sha256': None, 'status': 204, 'contentType': ct, 'attempts': att, 'downloadSeconds': round(time.time()-t0, 3), 'emptyResponse': True}
                return rec
            if not b:
                return {'z': Z, 'x': x, 'y': y, 'url': url, 'file': None, 'bytes': 0, 'sha256': None, 'status': status, 'contentType': ct, 'attempts': att, 'downloadSeconds': round(time.time()-t0, 3), 'emptyResponse': True}
            dest.write_bytes(b)
            return {'z': Z, 'x': x, 'y': y, 'url': url, 'file': str(dest.relative_to(ROOT)), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'status': status, 'contentType': ct, 'attempts': att, 'downloadSeconds': round(time.time()-t0, 3), 'emptyResponse': False}
        except Exception as e:
            last = repr(e)
            if att < tries: time.sleep(0.8 * (2 ** (att - 1)))
    return {'z': Z, 'x': x, 'y': y, 'url': url, 'file': str(dest.relative_to(ROOT)) if dest.exists() else None, 'status': 'failed', 'attempts': tries, 'error': last}

def main():
    x0, x1, y0, y1 = tile_range(Z); jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    print('z%d range x=%d..%d y=%d..%d count=%d template=%s' % (Z, x0, x1, y0, y1, len(jobs), template), flush=True)
    records = []; failures = []; lock = threading.Lock(); done = [0]
    def work(job):
        rec = fetch_one(*job)
        with lock:
            done[0] += 1
            if rec.get('status') == 'failed': failures.append(rec)
            else: records.append(rec)
            if done[0] % 30 == 0 or done[0] == len(jobs):
                print('progress %d/%d ok=%d fail=%d empty=%d' % (done[0], len(jobs), len(records), len(failures), sum(1 for r in records if r.get('emptyResponse'))), flush=True)
                manifest = {'updatedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'tileJsonUrl': 'https://tiles.openfreemap.org/planet', 'tileJsonRaw': 'data/geo/ofm/planet-tilejson.json', 'tileJsonSha256': hashlib.sha256((OFM / 'planet-tilejson.json').read_bytes()).hexdigest(),
                            'tileJsonVersion': tj.get('version'), 'template': template, 'zoom': Z, 'bboxLonLat': BBOX, 'plannedCount': len(jobs), 'completedCount': len(records), 'failedCount': len(failures), 'emptyCount': sum(1 for r in records if r.get('emptyResponse')), 'tiles': sorted(records, key=lambda r: (r['x'], r['y'])), 'failures': failures}
                (OFM / 'tiles.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(work, jobs))
    manifest = json.loads((OFM / 'tiles.json').read_text(encoding='utf-8'))
    manifest['completedAt'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    manifest['nonEmptyTileCount'] = sum(1 for r in records if not r.get('emptyResponse'))
    manifest['emptyTileCount'] = sum(1 for r in records if r.get('emptyResponse'))
    manifest['summary'] = {'zoom': Z, 'range': {'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1}, 'downloadOk': len(records), 'failed': len(failures), 'empty': manifest['emptyTileCount'], 'nonEmpty': manifest['nonEmptyTileCount'], 'bytes': sum(r.get('bytes', 0) for r in records)}
    (OFM / 'tiles.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print('DONE osm', manifest['summary'], flush=True)

if __name__ == '__main__':
    main()
