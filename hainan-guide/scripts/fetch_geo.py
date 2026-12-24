# -*- coding: utf-8 -*-
"""Independent Hainan geo data: DataV boundaries (raw GCJ-02), Mapzen Terrarium z10 DEM.
Raw bytes saved untouched; manifest with sha256. No other province data used."""
import os, sys, json, time, hashlib, io, math, urllib.request, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo')
DEM = os.path.join(ROOT, 'data', 'dem')
RAW = os.path.join(GEO, 'raw')
for d in (GEO, DEM, RAW, os.path.join(GEO, 'cities_raw')):
    os.makedirs(d, exist_ok=True)

ADCODE = '460000'
# Hainan Island main extent (Sansha island groups are kept in raw province bytes but excluded from island map extent)
BBOX = dict(lng0=108.55, lng1=111.20, lat0=18.10, lat1=20.25)
UA = 'HainanTravelMapResearch/1.0 (independent local research)'

def fetch(url, tries=5, timeout=45, headers=None, expect=None):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read(); ctype = r.headers.get('Content-Type', '')
            if expect and not expect(data, ctype):
                raise ValueError('unexpected content %s %d bytes' % (ctype, len(data)))
            return data
        except Exception as e:
            last = e; time.sleep(1.2 * (k + 1))
    raise RuntimeError('fetch failed: %s :: %s' % (url, last))

def save(path, data):
    with open(path, 'wb') as f: f.write(data)

def sha(b): return hashlib.sha256(b).hexdigest()

def is_json(data, ctype):
    try:
        j = json.loads(data.decode('utf-8')); return len(data) > 100 and isinstance(j, dict)
    except Exception: return False

def lon2tile(lon, z): return int(math.floor((lon + 180.0) / 360.0 * (1 << z)))
def lat2tile(lat, z):
    r = math.radians(lat)
    return int(math.floor((1.0 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2.0 * (1 << z)))

def do_datav():
    man_path = os.path.join(GEO, 'datav_manifest.json')
    man = json.load(open(man_path, encoding='utf-8')) if os.path.exists(man_path) else {'source': 'https://geo.datav.aliyun.com/areas_v3/bound/', 'items': []}
    targets = [('460000.json', '460000.json'), ('460000_full.json', '460000_full.json')]
    out = {}
    for name, remote in targets:
        url = 'https://geo.datav.aliyun.com/areas_v3/bound/' + remote
        fp = os.path.join(RAW, name)
        if os.path.exists(fp) and os.path.getsize(fp) > 500:
            b = open(fp, 'rb').read(); via = 'cache'
        else:
            b = fetch(url, expect=is_json); save(fp, b); via = 'download'
        rec = {'file': 'raw/' + name, 'url': url, 'bytes': len(b), 'sha256': sha(b), 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'via': via, 'coordSys': 'GCJ-02 raw bytes untouched'}
        man['items'] = [x for x in man['items'] if x['file'] != rec['file']] + [rec]
        out[name] = b
        print('datav', name, len(b), via)
    full = json.loads(out['460000_full.json'].decode('utf-8'))
    feats = full['features']
    print('features:', [(f['properties'].get('adcode'), f['properties'].get('name'), f['properties'].get('center')) for f in feats])
    pj = json.loads(out['460000.json'].decode('utf-8'))
    for f in pj['features']:
        print('prov feature', f['properties'].get('name'), f['properties'].get('adcode'))
    man['bbox'] = BBOX
    man['fetchedAt'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    json.dump(man, open(man_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def do_dem():
    z = 10
    x0, x1 = lon2tile(BBOX['lng0'], z), lon2tile(BBOX['lng1'], z)
    y0, y1 = lat2tile(BBOX['lat1'], z), lat2tile(BBOX['lat0'], z)
    jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    print('DEM z%d x %d..%d y %d..%d count=%d' % (z, x0, x1, y0, y1, len(jobs)))
    def one(xy):
        x, y = xy
        url = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png' % (z, x, y)
        rel = '%d/%d/%d.png' % (z, x, y)
        fp = os.path.join(DEM, rel); os.makedirs(os.path.dirname(fp), exist_ok=True)
        if os.path.exists(fp) and os.path.getsize(fp) > 100:
            b = open(fp, 'rb').read(); via = 'cache'
        else:
            b = fetch(url, expect=lambda d, c: d[:8] == b'\x89PNG\r\n\x1a\n' and len(d) > 200); save(fp, b); via = 'download'
        from PIL import Image
        im = Image.open(io.BytesIO(b)); im.load()
        return {'z': z, 'x': x, 'y': y, 'file': rel, 'url': url, 'bytes': len(b), 'sha256': sha(b), 'size': list(im.size), 'via': via}
    def safe(xy):
        try: return one(xy)
        except Exception as e: return e
    items, errors = [], []
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for xy, res in zip(jobs, ex.map(safe, jobs)):
            (errors if isinstance(res, Exception) else items).append({'tile': xy, 'error': str(res)} if isinstance(res, Exception) else res)
    man = {'source': 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', 'encoding': 'elevation_m = R*256 + G + B/256 - 32768', 'zoom': z, 'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1, 'bbox': BBOX, 'tiles': sorted(items, key=lambda t: (t['y'], t['x'])), 'errors': errors, 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z')}
    json.dump(man, open(os.path.join(DEM, 'tiles.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DEM tiles ok', len(items), 'errors', len(errors), 'cache', sum(1 for t in items if t['via'] == 'cache'))

if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if which in ('all', 'datav'): do_datav()
    if which in ('all', 'dem'): do_dem()
