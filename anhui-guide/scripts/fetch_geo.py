# -*- coding: utf-8 -*-
"""Download independent Anhui geo data: DataV boundaries (raw GCJ-02), Mapzen Terrarium z9, OpenFreeMap z10 MVT.
All network fetches retried; raw bytes saved untouched; manifest with sha256."""
import os, sys, json, time, hashlib, io, math, urllib.request, urllib.error, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo')
DEM = os.path.join(ROOT, 'data', 'dem')
RAW = os.path.join(GEO, 'raw')
for d in (GEO, DEM, RAW, os.path.join(GEO, 'cities_raw')):
    os.makedirs(d, exist_ok=True)

BBOX = dict(lng0=114.80, lng1=119.75, lat0=29.30, lat1=34.75)
UA = 'AnhuiTravelMapResearch/1.0 (independent local research; contact: none)'
DATA = os.path.join(ROOT, 'data')

def fetch(url, tries=5, timeout=45, headers=None, expect=None):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                ctype = r.headers.get('Content-Type', '')
            if expect and not expect(data, ctype):
                raise ValueError('unexpected content type/size: %s %d bytes' % (ctype, len(data)))
            return data
        except Exception as e:
            last = e
            time.sleep(1.2 * (k + 1))
    raise RuntimeError('fetch failed after %d tries: %s :: %s' % (tries, url, last))

def save(path, data):
    with open(path, 'wb') as f:
        f.write(data)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def is_json(data, ctype):
    try:
        j = json.loads(data.decode('utf-8'))
        return len(data) > 100 and isinstance(j, dict)
    except Exception:
        return False

def lon2tile(lon, z): return int(math.floor((lon + 180.0) / 360.0 * (1 << z)))
def lat2tile(lat, z):
    r = math.radians(lat)
    return int(math.floor((1.0 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2.0 * (1 << z)))

# ---------------- 1. DataV boundaries ----------------
def do_datav():
    man_path = os.path.join(GEO, 'datav_manifest.json')
    man = json.load(open(man_path, encoding='utf-8')) if os.path.exists(man_path) else {'source': 'https://geo.datav.aliyun.com/areas_v3/bound/', 'items': []}
    have = {x['file']: x for x in man['items']}
    targets = [('340000.json', '340000.json'), ('340000_full.json', '340000_full.json')]
    out = {}
    for name, remote in targets:
        url = 'https://geo.datav.aliyun.com/areas_v3/bound/' + remote
        fp = os.path.join(RAW, name)
        if os.path.exists(fp) and os.path.getsize(fp) > 500:
            b = open(fp, 'rb').read()
            src = 'cache'
        else:
            b = fetch(url, expect=is_json); save(fp, b); src = 'download'
        rec = {'file': 'raw/' + name, 'url': url, 'bytes': len(b), 'sha256': sha(b), 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'via': src, 'coordSys': 'GCJ-02 raw bytes untouched'}
        if name not in have or have[name]['sha256'] != rec['sha256']:
            man['items'] = [x for x in man['items'] if x['file'] != rec['file']] + [rec]
        out[name] = b
    full = json.loads(out['340000_full.json'].decode('utf-8'))
    cities = [(f['properties'].get('adcode'), f['properties'].get('name')) for f in full['features']]
    print('DataV 340000_full features:', len(cities), [c[1] for c in cities])
    for ad, nm in cities:
        name = '%s_full.json' % ad
        url = 'https://geo.datav.aliyun.com/areas_v3/bound/' + name
        fp = os.path.join(GEO, 'cities_raw', name)
        try:
            if os.path.exists(fp) and os.path.getsize(fp) > 500:
                b = open(fp, 'rb').read(); via = 'cache'
            else:
                b = fetch(url, expect=is_json); save(fp, b); via = 'download'
            rec = {'file': 'cities_raw/' + name, 'adcode': ad, 'name': nm, 'url': url, 'bytes': len(b), 'sha256': sha(b), 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'via': via, 'coordSys': 'GCJ-02 raw bytes untouched'}
            man['items'] = [x for x in man['items'] if x['file'] != rec['file']] + [rec]
            print('  city', ad, nm, len(b), via)
        except Exception as e:
            man['items'].append({'file': 'cities_raw/' + name, 'adcode': ad, 'name': nm, 'url': url, 'error': str(e)})
            print('  city FAILED', ad, nm, e)
    man['bbox'] = BBOX
    man['fetchedAt'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    json.dump(man, open(man_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DataV manifest items:', len(man['items']))

# ---------------- 2. Terrarium DEM z9 ----------------
def do_dem():
    z = 9
    x0, x1 = lon2tile(BBOX['lng0'], z), lon2tile(BBOX['lng1'], z)
    y0, y1 = lat2tile(BBOX['lat1'], z), lat2tile(BBOX['lat0'], z)
    print('DEM z%d tiles x %d..%d y %d..%d count=%d' % (z, x0, x1, y0, y1, (x1 - x0 + 1) * (y1 - y0 + 1)))
    man_path = os.path.join(DEM, 'tiles.json')
    jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    def one(xy):
        x, y = xy
        url = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png' % (z, x, y)
        rel = '%d/%d/%d.png' % (z, x, y)
        fp = os.path.join(DEM, rel)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        if os.path.exists(fp) and os.path.getsize(fp) > 100:
            b = open(fp, 'rb').read(); via = 'cache'
        else:
            b = fetch(url, expect=lambda d, c: d[:8] == b'\x89PNG\r\n\x1a\n' and len(d) > 200); save(fp, b); via = 'download'
        from PIL import Image
        im = Image.open(io.BytesIO(b)); im.load()
        return {'z': z, 'x': x, 'y': y, 'file': rel, 'url': url, 'bytes': len(b), 'sha256': sha(b), 'size': list(im.size), 'via': via}
    items, errors = [], []
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for xy, res in zip(jobs, ex.map(lambda xy: _safe(one, xy), jobs)):
            if isinstance(res, Exception):
                errors.append({'tile': xy, 'error': str(res)})
            else:
                items.append(res)
    man = {'source': 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', 'encoding': 'elevation_m = R*256 + G + B/256 - 32768', 'zoom': z, 'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1, 'bbox': BBOX, 'tiles': sorted(items, key=lambda t: (t['y'], t['x'])), 'errors': errors, 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z')}
    json.dump(man, open(man_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DEM tiles ok', len(items), 'errors', len(errors), 'cache', sum(1 for t in items if t['via'] == 'cache'))

def _safe(fn, arg):
    try: return fn(arg)
    except Exception as e: return e

if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if which in ('all', 'datav'): do_datav()
    if which in ('all', 'dem'): do_dem()
