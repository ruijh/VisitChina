import json,time,osmium
from pathlib import Path
root=Path(__file__).resolve().parents[1]
r=root/'data/geo/osm_water_refs.json';d=json.loads(r.read_text('utf8'))
needed=set()
for row in d.get('ways',[])+d.get('waters',[]):needed.update(row['nodes'])
if not needed:raise SystemExit('No real refs are available yet, stop; do not synthesize water.')
found={};t=time.time()
class Join(osmium.SimpleHandler):
 def node(self,n):
  if n.id in needed:found[n.id]=[n.location.lon,n.location.lat]
with osmium.io.Reader(r'E:\hb-osm-work\china.osm.pbf') as f:
 print('WATER_REF_JOIN',len(needed),flush=True);osmium.apply(f,Join())

def use(rows,kind):
 out=[]
 for w in rows:
  rings=[[found[n] for n in w['nodes'] if n in found]]
  if not any(113.05<q[0]<120.4 and 35.6<q[1]<43.2 for q in rings[0]):continue
  out.append({'type':2 if kind=='waterway' else 3,'props':{'name':w.get('name'),'class':w.get('kind'),'osm_id':w['id']},'rings':rings})
 return out
for nm,kind,rows in [('waterway','waterway',d.get('ways',[])),('water','water',d.get('waters',[]))]:
 fs=use(rows,kind)
 if kind=='water':fs=[x for x in fs if len(x['rings'][0])>=4 and x['rings'][0][0]==x['rings'][0][-1]]
 (root/'data/geo'/('osm_map_'+nm+'.json')).write_text(json.dumps({'source':'© OpenStreetMap ODbL from GeoFabrik china-latest, direct node-ref join actual geometry WGS84','features':fs,'complete':True},ensure_ascii=False),'utf8');print(nm,len(fs),flush=True)
