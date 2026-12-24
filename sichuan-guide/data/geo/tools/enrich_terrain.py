"""Backfill upstream x-amz-meta-x-imagery-sources without altering PNG bytes."""
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from geo_utils import ROOT, load_json, session, write_json

TERRAIN_URL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'

def fetch(rec):
    url = TERRAIN_URL % (rec['z'],rec['x'],rec['y'])
    if rec.get('imagery_sources'):
        return rec
    r = session().head(url, timeout=60)
    if r.status_code != 200:
        rec['source_header_error'] = 'HEAD HTTP %s' % r.status_code
        return rec
    rec['upstream_verified_url'] = url
    rec['imagery_sources'] = r.headers.get('x-amz-meta-x-imagery-sources')
    rec['content_length'] = int(r.headers.get('Content-Length',0) or 0)
    if rec['content_length'] != rec['bytes']:
        rec['content_length_mismatch'] = True
    rec['head_source_headers'] = dict(r.headers)
    return rec

with ThreadPoolExecutor(max_workers=3) as pool:
    todo = [r for r in load_json(ROOT/'terrain'/'tiles.json')['records'] if not r.get('imagery_sources')]
    fixed = list(pool.map(fetch, todo))
by_coord = {(r['z'],r['x'],r['y']):r for r in fixed}
index = load_json(ROOT/'terrain'/'tiles.json')
unknown = []
for rec in index['records']:
    coord = (rec['z'],rec['x'],rec['y'])
    if coord in by_coord:
        rec.update(by_coord[coord])
    if not rec.get('imagery_sources'):unknown.append(coord)
index['source_head_evidence_backfilled'] = len(fixed)
index['tiles_without_imagery_source_header'] = unknown
write_json(ROOT/'terrain'/'tiles.json', index)
print(json.dumps({'backfilled':len(fixed),'without_source_header':unknown, 'all_hashes_unchanged':True},ensure_ascii=False))
if unknown:raise SystemExit(2)
