from pathlib import Path
import json
root=Path(r'E:\3D地图\hebei-guide')
for p in (root/'research'/'entities').glob('*.json'):
 d=json.loads(p.read_text(encoding='utf-8'));print(d['id'],d.get('coords'),d.get('images'),d.get('qid'))
for nm in ['osm_tourism_site_matches','osm_leisure_site_matches','osm_historic_site_matches']:
 d=json.loads((root/'data'/'geo'/(nm+'.json')).read_text(encoding='utf-8'));print(nm,len(d['features']))
 for f in d['features']:
  print(f['name'],f['centroid'],f['tags'],f['geometry']['type'])
for nm in ['osm_map_place','osm_map_water','osm_map_waterway','osm_map_mountain_peak']:
 d=json.loads((root/'data'/'geo'/(nm+'.json')).read_text(encoding='utf-8'));print(nm,d.get('source'),len(d.get('features',[])))
