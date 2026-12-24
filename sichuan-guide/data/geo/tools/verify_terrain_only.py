"""Read-only physical verification of all terrain PNGs before full feature audit."""
import json
from collections import Counter
from pathlib import Path
from PIL import Image
from geo_utils import ROOT,WORK,padded_tiles,load_json,sha256,write_json
index=load_json(ROOT/'terrain'/'tiles.json')
expected=padded_tiles(WORK,.45,9)
seen=set();values=[];report=[];sources=Counter()
for rec in index['records']:
    if (rec['z'],rec['x'],rec['y']) not in expected:continue
    p=ROOT/rec['path'];raw=p.read_bytes()
    if sha256(raw)!=rec['sha256']:raise RuntimeError('hash mismatch '+rec['path'])
    with Image.open(p) as im:
        im.load();assert im.size==(256,256)
        heights=[a*256+b+c/256.0-32768 for a,b,c in im.convert('RGB').getdata()]
    a=min(heights);b=max(heights)
    assert len(heights)==65536
    values.extend([a,b])
    report.append({'tile':[rec['z'],rec['x'],rec['y']],'sha256':rec['sha256'],'bytes':len(raw),'minimum_m':a,'maximum_m':b,
      'outside_documented_range_count':sum(h < -11000 or h > 8900 for h in heights)})
    sources[rec['imagery_sources']]+=1;seen.add((rec['z'],rec['x'],rec['y']))
out={'complete':seen==set(expected),'tile_count':len(expected),'verified_count':len(seen),
 'bbox':index['bbox'],'formula':'R*256+G+B/256-32768','elevation_range_m':[min(values),max(values)],
 'pixel_count_per_tile':65536,'imagery_prefixes':{k.split('/')[0].split(',')[0]:sum(1 for r in index['records'] if (r.get('imagery_sources') or '').startswith(k.split('/')[0].split(',')[0])) for k in sources},
 'all_source_headers':dict(sources),'tiles':report,'outlier_policy':'Raw values preserved verbatim, no clamping/normalization/vanish',
 'sha256_per_tile':True}
write_json(ROOT/'research'/'terrain-validation.json',out)
print(json.dumps({k:v for k,v in out.items() if k not in ('tiles','all_source_headers')},indent=2))
print('negatives', [x for x in report if x['minimum_m'] < 0])
if not out['complete']:raise SystemExit(2)
