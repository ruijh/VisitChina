import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1]
b=json.loads((R/'data/boundary/boundary-audit.json').read_text('utf-8'))
o=json.loads((R/'data/geo/osm-audit.json').read_text('utf-8'))
d=json.loads((R/'data/dem/tiles.json').read_text('utf-8'))
f=json.loads((R/'data/ofm/tiles.json').read_text('utf-8'))
h=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
ev={'stage':1,'province':'重庆市',
 'boundary':{'raw':b['raw'],'checks':b['checks'],'files':{p:h(p) for p in ['data/boundary/chongqing_province_wgs84.geojson','data/boundary/chongqing_districts_wgs84.geojson','data/geo/boundary.json']}},
 'terrain':{'source':d['source'],'formula':d['formula'],'zoom':d['zoom'],'count':d['count'],'decode_complete':d['decode_complete'],'elevation_samples_range_m':[min(min(t['terrarium_samples_m']) for t in d['tiles']),max(max(t['terrarium_samples_m']) for t in d['tiles'])],'total_bytes':sum(t['bytes'] for t in d['tiles']),'tiles_manifest':'data/dem/tiles.json'},
 'osm':{'tilejson_url':f['tilejson_url'],'tilejson_sha256':f['tilejson_sha256'],'tiles_template':f['tiles_template'],'zoom':f['zoom'],'count':f['count'],'decode_complete':f['decode_complete'],'attribution':f['attribution'],'checks':o['checks'],'layers':o['layers'],'place_display_filter':o['place_display_filter'],'tiles_manifest':'data/ofm/tiles.json','outputs':{p:h(p) for p in ['data/geo/osm_map_place.json','data/geo/osm_map_water.json','data/geo/osm_map_waterway.json','data/geo/osm_map_water_name.json','data/geo/osm_map_mountain_peak.json','data/geo/osm_map_park.json']}}}
(R/'research').mkdir(exist_ok=True)
(R/'research/stage1-geo-evidence.json').write_text(json.dumps(ev,ensure_ascii=False,indent=1),'utf-8')
print('evidence written; osm features',o['checks']['total_features'],'layers',list(o['layers']))