"""Download independent Guizhou DataV GeoAtlas boundaries, preserving raw GCJ-02 bytes."""
import os, json, hashlib, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw')
UA = 'guizhou-guide-research/1.0 (geographic study; contact: local)'
JOBS = {'province': 'https://geo.datav.aliyun.com/areas_v3/bound/520000.json',
        'province_full': 'https://geo.datav.aliyun.com/areas_v3/bound/520000_full.json'}
def sha(b): return hashlib.sha256(b).hexdigest()
os.makedirs(RAW, exist_ok=True)
items = {}
for key, url in JOBS.items():
    path = os.path.join(RAW, 'guizhou_520000' + ('_full' if key == 'province_full' else '') + '.json')
    if not os.path.exists(path) or os.path.getsize(path) < 1000:
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=40) as r:
            b = r.read(); status = r.status; ct = r.headers.get('Content-Type')
        assert status == 200 and len(b) > 1000
        open(path, 'wb').write(b)
    b = open(path, 'rb').read()
    data = json.loads(b.decode('utf-8'))
    assert data.get('type') == 'FeatureCollection' and data.get('features')
    items[key] = {'url': url, 'path': os.path.relpath(path, ROOT).replace('\\', '/'), 'bytes': len(b),
                  'sha256': sha(b), 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                  'crs': 'GCJ-02 (DataV GeoAtlas, raw bytes preserved untouched)',
                  'featureCount': len(data['features']),
                  'names': [f.get('properties', {}).get('name') for f in data['features']]}
    print(key, len(b), sha(b), items[key]['names'])
json.dump({'source': 'DataV GeoAtlas areas_v3', 'items': items}, open(os.path.join(ROOT, 'data', 'raw', 'source_manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
