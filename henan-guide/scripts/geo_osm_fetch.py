# -*- coding: utf-8 -*-
"""OSM vector tiles: read real OpenFreeMap TileJSON, use its versioned template, download z10 tiles for Henan bbox."""
import os, json, time, math, hashlib, datetime, requests
from concurrent.futures import ThreadPoolExecutor, as_completed
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSM = os.path.join(ROOT, 'data', 'geo', 'osm'); TILES = os.path.join(OSM, 'tiles', '10'); os.makedirs(TILES, exist_ok=True)
Z = 10; NOW = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
S = requests.Session(); S.headers.update({'User-Agent': 'henan-guide-research/1.0 (independent OSM vector audit)'})
def lon2x(lon): return int(math.floor((lon + 180.0) / 360.0 * (1 << Z)))
def lat2y(lat):
    r = math.radians(lat); return int(math.floor((1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0 * (1 << Z)))
def sha(b): return hashlib.sha256(b).hexdigest()

def get_tilejson():
    p = os.path.join(OSM, 'planet-tilejson.json'); mp = p + '.meta.json'
    if os.path.exists(p) and os.path.exists(mp):
        return json.load(open(p, encoding='utf-8')), json.load(open(mp, encoding='utf-8'))
    err = None
    for i in range(5):
        try:
            r = S.get('https://tiles.openfreemap.org/planet', timeout=40)
            if r.status_code != 200: raise RuntimeError('HTTP %s' % r.status_code)
            tj = r.json(); assert tj.get('tiles') and '{z}' in tj['tiles'][0] and '{x}' in tj['tiles'][0] and '{y}' in tj['tiles'][0]
            b = r.content; open(p, 'wb').write(b)
            meta = {'url': 'https://tiles.openfreemap.org/planet', 'httpStatus': r.status_code, 'contentType': r.headers.get('content-type'), 'bytes': len(b), 'sha256': sha(b), 'fetchedAt': NOW(), 'template': tj['tiles'][0], 'version': tj.get('version'), 'attribution': tj.get('attribution')}
            json.dump(meta, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return tj, meta
        except Exception as e:
            err = str(e)[:140]; time.sleep(2.0 * (i + 1))
    raise RuntimeError('TileJSON fetch failed: %s' % err)

def fetch_one(tpl, x, y, tries=4):
    d = os.path.join(TILES, str(x)); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, '%d.pbf' % y); mp = p + '.meta.json'; url = tpl.replace('{z}', str(Z)).replace('{x}', str(x)).replace('{y}', str(y))
    if os.path.exists(p) and os.path.exists(mp):
        try:
            m = json.load(open(mp, encoding='utf-8')); b = open(p, 'rb').read()
            if sha(b) == m.get('sha256'): return m
        except Exception: pass
    errs = []
    for i in range(1, tries + 1):
        try:
            r = S.get(url, timeout=35); ct = r.headers.get('content-type', ''); b = r.content
            if r.status_code in (204, 404) or len(b) == 0:
                m = {'z': Z, 'x': x, 'y': y, 'url': url, 'status': 'empty', 'httpStatus': r.status_code, 'bytes': len(b), 'contentType': ct, 'recordedAt': NOW(), 'attempts': i}
                json.dump(m, open(mp, 'w', encoding='utf-8')); 
                if os.path.exists(p): os.remove(p)
                return m
            if r.status_code != 200: raise RuntimeError('HTTP %s' % r.status_code)
            if 'html' in ct.lower() or b.lstrip()[:1] == b'<': raise RuntimeError('HTML error page returned')
            open(p, 'wb').write(b)
            m = {'z': Z, 'x': x, 'y': y, 'url': url, 'status': 'ok', 'httpStatus': 200, 'bytes': len(b), 'sha256': sha(b), 'contentType': ct, 'downloadedAt': NOW(), 'attempts': i}
            json.dump(m, open(mp, 'w', encoding='utf-8')); return m
        except Exception as e:
            errs.append('%s: %s' % (type(e).__name__, str(e)[:100])); time.sleep(1.2 * i)
    m = {'z': Z, 'x': x, 'y': y, 'url': url, 'status': 'failed', 'errors': errs, 'recordedAt': NOW()}
    json.dump(m, open(mp, 'w', encoding='utf-8')); return m

def main():
    tj, tjmeta = get_tilejson(); tpl = tj['tiles'][0]
    br = json.load(open(os.path.join(ROOT, 'data', 'geo', 'boundary-report.json'), encoding='utf-8'))
    b = br['province']['bounds']; pad = 0.02
    lon0, lon1, lat0, lat1 = b[0] - pad, b[2] + pad, b[1] - pad, b[3] + pad
    x0, x1, y0, y1 = lon2x(lon0), lon2x(lon1), lat2y(lat1), lat2y(lat0)
    tiles = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    print('TileJSON template:', tpl, '| version', tj.get('version'), '| layers', len(tj.get('vector_layers', [])), flush=True)
    print('z=%d x=%d..%d y=%d..%d tiles=%d' % (Z, x0, x1, y0, y1, len(tiles)), flush=True)
    res = []; done = 0; mpath = os.path.join(OSM, 'tiles-manifest.json')
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_one, tpl, x, y): (x, y) for x, y in tiles}
        for f in as_completed(futs):
            res.append(f.result()); done += 1
            if done % 20 == 0 or done == len(tiles):
                print('tiles', done, '/', len(tiles), 'ok', sum(1 for r in res if r['status'] == 'ok'), 'empty', sum(1 for r in res if r['status'] == 'empty'), 'failed', sum(1 for r in res if r['status'] == 'failed'), flush=True)
                json.dump({'template': tpl, 'tilejsonMeta': tjmeta, 'z': Z, 'bbox': [lon0, lat0, lon1, lat1], 'range': {'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1}, 'count': len(tiles), 'ok': sum(1 for r in res if r['status'] == 'ok'), 'empty': sum(1 for r in res if r['status'] == 'empty'), 'failed': sum(1 for r in res if r['status'] == 'failed'), 'results': sorted(res, key=lambda r: (r['y'], r['x']))}, open(mpath, 'w', encoding='utf-8'), ensure_ascii=False)
    print('DONE ok=%d empty=%d failed=%d bytes=%d' % (sum(1 for r in res if r['status'] == 'ok'), sum(1 for r in res if r['status'] == 'empty'), sum(1 for r in res if r['status'] == 'failed'), sum(r.get('bytes', 0) for r in res)), flush=True)
    for r in res:
        if r['status'] == 'failed': print('FAILED', r['x'], r['y'], r.get('errors'))
if __name__ == '__main__':
    main()
