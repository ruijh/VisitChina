import json,time,os
from pathlib import Path
import osmium
os.environ['OMP_NUM_THREADS']='4'
root=Path(__file__).resolve().parents[1];src=r'E:\hb-osm-work\china.osm.pbf'
class Water(osmium.SimpleHandler):
 def __init__(self):
  super().__init__();self.t=time.time();self.ways=0;self.routes=[]
 def way(self,w):
  self.ways+=1
  if self.ways%1000000==0:print('WAYS',self.ways,'matched',len(self.routes),'seconds',round(time.time()-self.t),flush=True)
  if not w.tags.get('waterway') or not w.tags.get('name') or len(w.nodes)<2:return
  coords=[]
  try:
   for n in w.nodes:
    if n.location.valid():coords.append([n.location.lon,n.location.lat])
  except:return
  if not any(113.05<c[0]<120.4 and 35.6<c[1]<43.2 for c in coords):return
  if any(not n.location.valid() for n in w.nodes):return
  length=sum(((coords[i][0]-coords[i-1][0])*111.32)**2+((coords[i][1]-coords[i-1][1])*110.574)**2 for i in range(1,len(coords)))**.5
  if length<0.1:return
  self.routes.append({'id':w.id,'name':w.tags['name'],'waterway':w.tags.get('waterway'),'lan':length,'coordinates':coords})
  if len(self.routes)<20:print('MATCH',w.id,w.tags['name'],len(coords),round(length),flush=True)
h=Water()
with osmium.io.Reader(src) as f:
 print('RIVER_STREAM_START',flush=True);loc=osmium.NodeLocationsForWays(osmium.index.create_map('sparse_mem_map'));loc.ignore_errors();osmium.apply(f,loc,h)
root2={'source':'© OpenStreetMap contributors ODbL / Geofabrik china-latest; Direct NodeLocationsForWays, regional named actual lines WGS84','features':[]}
for row in h.routes:
 root2['features'].append({'type':2,'props':{'name':row['name'],'class':row['waterway'],'osm_id':row['id']},'rings':row['coordinates']})
(root/'data/geo/osm_map_waterway.json').write_text(json.dumps(root2,ensure_ascii=False,indent=1),'utf8')
print('RIVERS_DONE',h.ways,len(h.routes),round(time.time()-h.t),flush=True)
