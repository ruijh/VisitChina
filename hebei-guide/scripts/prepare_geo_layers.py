import json
from pathlib import Path
from shapely.geometry import Point,shape
root=Path(__file__).resolve().parents[1]
node=root/'data/geo/osm_node_subset.json'
d=json.loads(node.read_text('utf8'))
poly=shape(json.loads((root/'data/geo/hebei_outline_gcj02.json').read_text('utf8'))['features'][0]['geometry'])
# Province keep is finalized by build_data GCJ->WGS conversion; integer node file is derived directly WGS.
places=[];peaks=[]
for x in d['features']:
 feature={'type':1,'props':{'name':x.get('name'),'capital':x.get('capital'),'ele':x.get('ele'),'class':x.get('place') or x.get('natural')},'rings':[[x['lon'],x['lat']]],'osm_id':x['id']}
 if x.get('place') in ('city','town'):places.append(feature)
 elif x.get('natural')=='peak':peaks.append(feature)
for nm,features in [('place',places),('mountain_peak',peaks)]:
 if not features:raise SystemExit('No real features '+nm)
 (root/'data/geo'/('osm_map_'+nm+'.json')).write_text(json.dumps({'source':'GeoFabrik china-latest.osm.pbf actual WGS nodes, source IDs retained; local Reader direct spatial filter [113.05..120.4,35.6..43.2]','features':features},ensure_ascii=False,indent=1),'utf8');print(nm,len(features))
r=root/'data/geo/osm_water_refs.json'
if r.exists():
 w=json.loads(r.read_text('utf8'));print('WATER REF RECORDS',len(w.get('ways',[])),len(w.get('waters',[])),w.get('complete'))
