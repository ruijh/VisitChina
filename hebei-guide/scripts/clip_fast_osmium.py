from pathlib import Path
import json,osmium,hashlib,time
root=Path(r'E:\3D地图\hebei-guide');work=Path('E:/hb-osm-work')
work.mkdir(exist_ok=True)
src=work/'china.osm.pbf';dst=work/'hebei-bbox.osm.pbf'
import shutil
if not src.exists() or src.stat().st_size!=1674241325:
 shutil.copyfile(root/'data/osm/china-latest.osm.pbf',src)
assert src.stat().st_size==1674241325
class OnePass(osmium.SimpleHandler):
 def __init__(self):
  super().__init__();self.w=osmium.SimpleWriter(str(dst));self.count=0;self.box=osmium.osm.Box(113.3,35.9,120.1,42.8);self.geom=osmium.geom.WKBFactory()
 def add(self,o):
  self.w.add(o);self.count+=1
 def node(self,o):
  if self.box.contains(o.location):self.add(o)
 def way(self,o):
  try:
   b=osmium.geom.WKBFactory().create_linestring(o)
  except: return
  if b:
   # Bounding from node refs (present in input with location-on-ways).
   for n in o.nodes:
    if n.location.valid() and self.box.contains(n.location):self.add(o);break
 def relation(self,o):
  # Province relations handled in separate pass only if needed.
  pass
h=OnePass();start=time.time();h.apply_file(str(src),locations=True);h.w.close();print('nodes/ways',h.count,'seconds',time.time()-start,'bytes',dst.stat().st_size,flush=True)
(root/'data/osm'/'hebei-bbox-source.json').write_text(json.dumps({'source':'https://download.geofabrik.de/asia/china-latest.osm.pbf','bytes':dst.stat().st_size,'bbox':[113.3,35.9,120.1,42.8],'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'method':'osmium single-pass bbox membership of node-referenced ways; WGS84','license':'ODbL © OpenStreetMap contributors'},ensure_ascii=False,indent=2),'utf8')
