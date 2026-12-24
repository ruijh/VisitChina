"""OpenFreeMap planet z10 cache: real TOS rules, resumable <=8 tile batches.

Run: py -3 data/geo/tools/get_ofm.py
No request beyond 3 concurrent; raw PBF and SHA256 saved per tile. No empty
placeholders. A release's tile template is locked in the saved state.
"""
import gzip
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from geo_utils import ROOT, WORK, padded_tiles, session, sha256, write_json, bbox_dict

BASE = ROOT / 'ofm'
BBOX = (96.75, 25.25, 109.35, 35.1)
LIMIT = 8 * 1024 * 1024


def validate(raw):
    payload = gzip.decompress(raw) if raw[:2] == bytes.fromhex('1f8b') else raw
    assert payload[:1] != b'' and payload[0] == 26
    return payload


def fetch(c, template):
    z, x, y = c
    p = BASE / str(z) / str(x) / (str(y) + '.pbf')
    r = session().get(template.format(z=z, x=x, y=y), timeout=90)
    r.raise_for_status()
    raw = r.content
    payload = validate(raw)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    return {'z': z, 'x': x, 'y': y, 'path': p.relative_to(ROOT).as_posix(),
            'url': r.url, 'bytes': len(raw), 'body_sha256': sha256(raw),
            'payload_sha256': sha256(payload), 'content_encoding': r.headers.get('Content-Encoding'),
            'content_type': r.headers.get('Content-Type'), 'response_headers': dict(r.headers)}


def main():
    meta = session().get('https://tiles.openfreemap.org/planet', timeout=60)
    meta.raise_for_status()
    tilejson = meta.json()
    template = tilejson['tiles'][0]
    write_json(BASE / 'planet.json', {'url': 'https://tiles.openfreemap.org/planet',
        'bytes': len(meta.content), 'body_sha256': sha256(meta.content),
        'response_headers': dict(meta.headers), 'tilejson': tilejson})
    statefile = ROOT / 'research' / 'ofm-download-state.json'
    old = json.loads(statefile.read_text(encoding='utf-8')) if statefile.exists() else {}
    if old.get('url_template', template) != template:
        raise RuntimeError('Release changed; preserve locked old download, explicit audit needed')
    records = {(r['z'], r['x'], r['y']): r for r in old.get('records', [])}
    for rec in records.values():
        p = ROOT / rec['path']
        assert p.exists() and p.stat().st_size and sha256(p.read_bytes()) == rec['body_sha256']
        validate(p.read_bytes())
    coords = padded_tiles(WORK, 0.5, 10)
    todo = [c for c in coords if c not in records]
    batch = todo[:8]
    errors = []
    actual_bytes = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        fs = {pool.submit(fetch, c, template): c for c in batch}
        for f in as_completed(fs):
            c = fs[f]
            try:
                records[c] = f.result()
                actual_bytes += records[c]['bytes']
            except Exception as e:
                errors.append({'tile': c, 'error': str(e)})
                print('OFM ERROR', c, str(e), flush=True)
            write_json(statefile, {'unix_time': time.time(), 'url_template': template,
                'tilejson': tilejson, 'tile_count': len(coords), 'complete_count': len(records),
                'records': list(records.values()), 'incomplete_tiles': len(coords)-len(records)})
            print('OFM', len(records), '/', len(coords), flush=True)
    if actual_bytes >= LIMIT:
        raise RuntimeError('Batch >=8MiB: source data saved; do not represent as compliant')
    ordered = [records[c] for c in coords if c in records]
    raw_total = sum(r['bytes'] for r in ordered)
    bp = ROOT / 'research' / 'ofm-batches.json'
    batches = json.loads(bp.read_text(encoding='utf-8'))['batches'] if bp.exists() else []
    if batch:
        batches.append({'tiles': len(batch), 'actual_response_bytes': actual_bytes,
            'concurrency': 3, 'unique_user_agent': session().headers['User-Agent'],
            'compliant': len(batch) <= 8 and actual_bytes < LIMIT,
            'errors': errors, 'total_cached_bytes_at_end': raw_total})
        write_json(bp, {'batches': batches, 'total_network_bytes': sum(b['actual_response_bytes'] for b in batches)})
    write_json(BASE / 'tiles.json', {
        'when': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'url': template, 'tilejson': tilejson, 'zoom': 10,
        'bbox': bbox_dict(BBOX), 'work_bbox': bbox_dict(WORK), 'padding_degrees': 0.5,
        'tile_count': len(coords), 'verified_count': len(ordered),
        'tile_bytes': raw_total, 'complete': len(ordered) == len(coords),
        'records': ordered,
        'coverage_semantics': 'Actual full padded tile rectangle; per-tile unclipped geometries including buffers/neighbouring provinces.',
        'attribution': '<a href="https://openfreemap.org">OpenFreeMap</a> <a href="https://www.openmaptiles.org/">© OpenMapTiles</a> Data from <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'})
    print('SAVED', len(ordered), 'TILES', raw_total, 'BYTES', flush=True)
    if len(ordered) != len(coords):
        raise SystemExit('INCOMPLETE %d/%d. Re-run for next batch.' % (len(ordered), len(coords)))

if __name__ == '__main__':
    main()
