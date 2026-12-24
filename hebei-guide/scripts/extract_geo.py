# 由已完整下载的 GeoFabrik PBF 直接抽取真实河北地图层；不使用其他项目缓存
import json,time
from pathlib import Path
from pyrosm import OSM
root=Path(__file__).resolve().parents[1]
import os
os.environ['TMPDIR']='E:/hb-osm-work'
os.environ['TMP']='E:/hb-osm-work'
os.environ['TEMP']='E:/hb-osm-work'
osm=OSM('E:/hb-osm-work/china.osm.pbf',bounding_box=[113.3,35.9,120.1,42.8], keep_metadata=False, progress=True)

def props(r):
 return {k:r.get(k) for k in ('name','name:zh','natural','waterway','water','place','capital','ele') if r.get(k) is not None and str(r.get(k))!='nan'}

def fmt(f,nm):
 rows=[]
 for _,r in f.iterrows():
  g=r.geometry
  if not g or g.is_empty:continue
  p=props(r);name=p.get('name');
  if nm=='waterway' and (not name or g.geom_type=='Point' or r.get('length',0)<2200):continue
  if nm=='natural' and name!='白洋淀':continue
  if nm in ('place','peak') and (g.geom_type!='Point' or not name):continue
  p['class']='river' if p.get('water')=='river' else p.get('natural') or p.get('place') or p.get('water') or p.get('waterway')
  rs=[]
  def rings(g):
   if g.geom_type=='Point':return [[g.x,g.y]]
   if 'LineString' in g.geom_type:return [list(p[:2]) for p in g.coords]
   if g.geom_type=='Polygon':return [[list(p[:2]) for p in g.exterior.coords]]+[[list(p[:2]) for p in ring.coords] for ring in g.interiors]
   if hasattr(g,'geoms'):return sum([rings(x) for x in g.geoms],[])
   return []
  rs=rings(g)
  if rs:rows.append({'type':1 if g.geom_type=='Point' else 2 if 'Line' in g.geom_type else 3,'props':p,'rings':rs})
 d={'source':'© OpenStreetMap contributors, ODbL / GeoFabrik china-latest.osm.pbf; actual non-empty geometry clipped to Hebei bbox; WGS84','features':rows}
 (root/'data/geo'/f'osm_map_{nm}.json').write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf-8')
 print(nm,len(rows),flush=True)

t=time.time();f=osm.get_data_by_custom_criteria(custom_filter={'place':['city','town']},keep_nodes=True,keep_ways=False,keep_relations=False);fmt(f,'place');del f;print('place_seconds',time.time()-t,flush=True)
t=time.time();f=osm.get_data_by_custom_criteria(custom_filter={'natural':['peak']},keep_nodes=True,keep_ways=False,keep_relations=False);fmt(f,'mountain_peak');del f;print('peak_seconds',time.time()-t,flush=True)
t=time.time();f=osm.get_data_by_custom_criteria(custom_filter={'natural':['water','bay','coastline']},keep_ways=True);fmt(f,'natural');fmt(f.assign(**{'water':'river'}),'water');del f;print('water_seconds',time.time()-t,flush=True)
t=time.time();f=osm.get_network(network_type='waterway');fmt(f,'waterway');del f;print('network_seconds',time.time()-t,flush=True)
print('LAYERS_READY',flush=True)
