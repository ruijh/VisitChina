import osmium,time,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
class S(osmium.SimpleHandler):
 def __init__(self):
  super().__init__();self.w=0;self.t=time.time();self.routes=[];self.waters=[];self.need=set()
 def way(self,w):
  self.w+=1
  if self.w%1000000==0:print('WAYS',self.w,'seconds',round(time.time()-self.t),'routes',len(self.routes),'waters',len(self.waters),flush=True)
  kind=w.tags.get('waterway');natural=w.tags.get('natural');name=w.tags.get('name')
  if kind=='river' or natural in ('water','bay') or (name=='白洋淀' and natural=='water'):
   if not w.nodes:return
   # PBF way lacks node locations until joined; preserve tagged objects for actual node-ref join.
   refs=[n.ref for n in w.nodes]
   self.need.update(refs)
   row={'id':w.id,'name':name,'kind':kind or natural,'closed':w.is_closed(),'nodes':refs}
   if natural in ('water','bay'):self.waters.append(row)
   else:self.routes.append(row)
  if self.w%5000000==0:
   tmp=root/'data/geo/osm_water_refs.checkpoint.json'
   tmp.write_text(json.dumps({'ways':self.routes,'waters':self.waters,'complete':False},ensure_ascii=False),'utf8')
   tmp.replace(root/'data/geo/osm_water_refs-generated.json')
s=S()
with osmium.io.Reader(r'E:\hb-osm-work\china.osm.pbf') as f: osmium.apply(f,s)
(root/'data/geo/osm_water_refs.json').write_text(json.dumps({'ways':s.routes,'waters':s.waters,'complete':True},ensure_ascii=False),'utf8')
print('WAYS_DONE',s.w,len(s.routes),len(s.waters),round(time.time()-s.t),flush=True)
