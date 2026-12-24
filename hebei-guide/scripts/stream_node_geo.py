import json,time,osmium
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=r'E:\hb-osm-work\china.osm.pbf'
class H(osmium.SimpleHandler):
 def __init__(self):
  super().__init__();self.n=0;self.t=time.time();self.features=[];self.count=0
 def node(self,o):
  self.n+=1
  if self.n%500000==0:
   (root/'data/geo/osm_node_subset.json').write_text(json.dumps({'source':'GeoFabrik china-latest direct Reader incremental checkpoint','nodes':self.count,'features':self.features,'complete':False},ensure_ascii=False),'utf8')
  if self.n%1000000==0:print('nodes',self.n,'matched',self.count,'seconds',round(time.time()-self.t),flush=True)
  p=o.tags.get('place'); name=o.tags.get('name');lon=o.location.lon;lat=o.location.lat
  if p not in ('city','town') and o.tags.get('natural')!='peak' and name!='白洋淀':return
  if not(113.05<lon<120.4 and 35.6<lat<43.2):return
  self.features.append({'id':o.id,'name':name,'lon':lon,'lat':lat,'place':p,'capital':o.tags.get('capital'),'ele':o.tags.get('ele'),'natural':o.tags.get('natural')});self.count+=1
h=H()
with osmium.io.Reader(src) as f:
 print('STREAM_NODES_START',flush=True);osmium.apply(f,h)
(root/'data/geo/osm_node_subset.json').write_text(json.dumps({'source':'GeoFabrik china-latest.osm.pbf direct Reader; WGS84; actual matching regional nodes','nodes':h.features},ensure_ascii=False,indent=1),'utf8')
print('DONE',h.n,h.count,round(time.time()-h.t),flush=True)
