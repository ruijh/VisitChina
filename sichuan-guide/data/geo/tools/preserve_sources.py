"""Capture exact bytes read for current online licenses and formats.

Run independently: py -3 data/geo/tools/preserve_sources.py
This is documentation, not an assertion that every DataV redistribution is licensed.
"""
import json
from datetime import datetime, timezone
from geo_utils import ROOT, session, sha256, write_json

DOCS = {
 'openfreemap_tos':'https://openfreemap.org/tos/',
 'openfreemap_home':'https://openfreemap.org/',
 'openfreemap_license':'https://raw.githubusercontent.com/hyperknot/openfreemap/main/LICENSE.md',
 'openstreetmap_copyright':'https://www.openstreetmap.org/copyright',
 'openmaptiles_schema_license':'https://raw.githubusercontent.com/openmaptiles/openmaptiles/master/LICENSE.md',
 'mapzen_attribution':'https://raw.githubusercontent.com/tilezen/joerd/master/docs/attribution.md',
 'mapzen_sources':'https://raw.githubusercontent.com/tilezen/joerd/master/docs/data-sources.md',
 'mapzen_terrarium_format':'https://raw.githubusercontent.com/tilezen/joerd/master/docs/formats.md',
 'aws_terrain_registry':'https://registry.opendata.aws/terrain-tiles/',
 'mvt_21_spec':'https://raw.githubusercontent.com/mapbox/vector-tile-spec/master/2.1/vector_tile.proto'
}
evidence={}
for name,url in DOCS.items():
    r=session().get(url,timeout=60)
    p=ROOT/'research'/'upstream-evidence'/(name+'.txt')
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(r.content)
    evidence[name]={'url':url,'final_url':r.url,'http_status':r.status_code,
        'bytes':len(r.content),'sha256':sha256(r.content),
        'evidence_file':p.relative_to(ROOT).as_posix(),'content_type':r.headers.get('Content-Type'),
        'downloaded_at':datetime.now(timezone.utc).iso.isoformat() if False else datetime.now(timezone.utc).isoformat()}
    print(name,r.status_code,len(r.content),flush=True)
write_json(ROOT/'research'/'upstream-documents.json',evidence)
