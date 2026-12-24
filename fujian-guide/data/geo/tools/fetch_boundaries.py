# -*- coding: utf-8 -*-
import hashlib, json, os, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT / 'data' / 'geo'; OUT.mkdir(parents=True, exist_ok=True)
UA = 'FujianGuideGeoInput/1.0 (independent offline educational 3D map)'
def fetch(url, out, validate):
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                ct = r.headers.get('Content-Type', '')
            data = json.loads(raw.decode('utf-8'))
            validate(data)
            tmp = out.with_suffix(out.suffix + '.part'); tmp.write_bytes(raw); os.replace(tmp, out)
            print('OK', out.name, len(raw), 'sha', hashlib.sha256(raw).hexdigest()[:12], flush=True)
            return data, ct
        except Exception as exc:
            print('Retry', out.name, attempt + 1, repr(exc), flush=True); time.sleep(2 + attempt * 2)
    raise RuntimeError('failed ' + url)
def coords(g):
    for poly in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
        for ring in poly:
            for p in ring: yield p
rows = []
prov, ct = fetch('https://geo.datav.aliyun.com/areas_v3/bound/350000.json', OUT / 'fujian_outline.json', lambda d: (_ for _ in ()).throw(ValueError('no features')) if len(d.get('features', [])) != 1 else None)
vals = [p for f in prov['features'] for p in coords(f['geometry'])]
def describe(name, url, data, out, ct):
    vals = [p for f in data['features'] for p in coords(f['geometry'])]
    rows.append({'file': 'data/geo/' + out.name, 'url': url, 'contentType': ct, 'bytes': out.stat().st_size, 'sha256': hashlib.sha256(out.read_bytes()).hexdigest(), 'featureCount': len(data['features']), 'bbox': {'lng0': min(p[0] for p in vals), 'lat0': min(p[1] for p in vals), 'lng1': max(p[0] for p in vals), 'lat1': max(p[1] for p in vals)}, 'names': [f['properties'].get('name') for f in data['features']], 'adcode': [f['properties'].get('adcode') for f in data['features']], 'parents': [f['properties'].get('parent', {}).get('adcode') for f in data['features']]})
describe('fujian_outline.json', 'https://geo.datav.aliyun.com/areas_v3/bound/350000.json', prov, OUT / 'fujian_outline.json', ct)
full_url = 'https://geo.datav.aliyun.com/areas_v3/bound/350000_full.json'
full, ct = fetch(full_url, OUT / 'fujian_full.json', lambda d: (_ for _ in ()).throw(ValueError('full features')) if len(d.get('features', [])) < 9 else None)
describe('fujian_full.json', full_url, full, OUT / 'fujian_full.json', ct)
print('full features:', [(f['properties'].get('name'), f['properties'].get('adcode')) for f in full['features']], flush=True)
for f in full['features']:
    ad = f['properties'].get('adcode'); nm = f['properties'].get('name')
    if not ad: continue
    url = f'https://geo.datav.aliyun.com/areas_v3/bound/{ad}_full.json'; out = OUT / f'{ad}_full.json'
    try:
        d, ct2 = fetch(url, out, lambda d: (_ for _ in ()).throw(ValueError('empty')) if not d.get('features') else None)
        describe(out.name, url, d, out, ct2); time.sleep(0.5)
    except Exception as e:
        rows.append({'file': 'data/geo/' + out.name, 'url': url, 'error': str(e)})
        print('SKIP', ad, nm, e, flush=True)
report = {'downloadedAt': datetime.now(timezone.utc).isoformat(), 'source': '高德 DataV.GeoAtlas areas_v3', 'coordinateSystem': 'GCJ-02（原始字节未改动；构建脚本另派生 WGS84 副本）', 'boundaries': rows}
(ROOT / 'research' / 'geo-boundaries-sources.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('BOUNDARIES DONE', len(rows), flush=True)