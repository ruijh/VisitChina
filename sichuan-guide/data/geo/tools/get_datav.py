"""Preserve exact DataV GCJ-02 responses and request evidence."""
import json
from geo_utils import ROOT, session, sha256, write_json
specs = [('510000_full', 'sichuan_full.json'), ('510000', 'sichuan_outline.json')]
records = []
for suffix, name in specs:
    url = 'https://geo.datav.aliyun.com/areas_v3/bound/' + suffix + '.json'
    r = session().get(url, timeout=90)
    r.raise_for_status()
    raw = r.content
    data = json.loads(raw)
    assert data['type'] == 'FeatureCollection'
    if suffix == '510000':
        assert len(data['features']) == 1
        assert data['features'][0]['properties']['adcode'] == 510000
    else:
        assert len(data['features']) == 21
        assert all(f['properties']['parent']['adcode'] == 510000 for f in data['features'])
    (ROOT / name).write_bytes(raw)
    records.append({'url': url, 'file': name, 'http_status': r.status_code,
        'bytes': len(raw), 'sha256': sha256(raw),
        'response_headers': dict(r.headers), 'features': len(data['features']),
        'names': [f['properties']['name'] for f in data['features']],
        'coordinate_system': 'GCJ-02: exact upstream bytes, no conversion'})
    print(name, len(raw), sha256(raw), len(data['features']), flush=True)
write_json(ROOT / 'research' / 'datav-download.json', {'complete': True, 'records': records})
