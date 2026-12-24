# -*- coding: utf-8 -*-
import json,math,hashlib
from pathlib import Path
from PIL import Image
from shapely.geometry import Polygon
from shapely.ops import unary_union
root=Path(r'E:/3D地图/hunan-guide'); geo=root/'data'/'geo'
def load(n):return json.loads((geo/n).read_text(encoding='utf-8'))
rivers=load('osm_waterway.json')['features']
for name in ('长江','湘江','资水','沅江','澧水'):
 fs=[f for f in rivers if f['props'].get('name')==name]
 edges={tuple(sorted((tuple(a),tuple(b)))) for f in fs for r in f['rings'] for a,b in zip(r,r[1:])}
 segments={}
 for a,b in edges:
  length=math.hypot((b[0]-a[0])*math.cos(math.radians((a[1]+b[1])/2)),b[1]-a[1])*111.32
  segments[(a,b)]=length
 # clipped tiles with padded bbox duplicate the same segments. Deduplication is approximate across rounding.
 print('river',name,'features',len(fs),'uniqueEdges',len(edges),'totalKm',round(sum(segments.values())))
# Largest water polygons in familiar lake region. Tile polygons are clipped; output their major tiles.
hits=[]
for f in load('osm_water.json')['features']:
 for r in f['rings']:
  interior=[p for p in r if 111.5<=p[0]<=113.3 and 28.4<=p[1]<=29.9]
  if not interior:continue
  g=Polygon(r)
  if not g.is_valid:g=g.buffer(0)
  if not g.is_empty:
   km=g.area*math.cos(math.radians(29.4))*111.32*110.574
   if km>5:hits.append((round(km,1),len(r),f['props'],[min(p[0] for p in r),min(p[1] for p in r),max(p[0] for p in r),max(p[1] for p in r)]))
print('large Dongting-adjacent water polygons')
for x in sorted(hits,reverse=True)[:18]:print(x)
# Individual named Hunan parks and peaks.
for layer,terms in [('osm_park.json',('武陵源','崀山','张家界','衡山','莽山')),('osm_mountain_peak.json',('崀山','莽山','大围山'))]:
 rows=[f for f in load(layer)['features'] if any(t in f['props'].get('name','') for t in terms)]
 seen=set();print('POIs',layer)
 for f in rows:
  k=(f['props'].get('name'),str(f['rings'][0][:1]))
  if k not in seen:print(f['type'],f['props'],f['rings'][0][:2]);seen.add(k)
# DEM coverage, checksum, and heights at each raster tile pixel.
meta=json.loads((root/'data'/'dem'/'tiles.json').read_text(encoding='utf-8'))
lo,hi=float('inf'),-float('inf');total=0;count=0
for t in meta['tiles']:
 p=root/'data'/'dem'/t['file'];raw=p.read_bytes()
 assert hashlib.sha256(raw).hexdigest()==t['sha256']
 im=Image.open(p).convert('RGB');a=list(im.getdata());vals=[r*256+g+b/256-32768 for r,g,b in a];lo=min(lo,min(vals));hi=max(hi,max(vals));total+=sum(vals);count+=len(vals)
print('DEM verified',len(meta['tiles']),'tiles','decoded elevation min/max/mean',lo,hi,round(total/count,1))
def extent(g):
 pts=[p for poly in g['coordinates'] for ring in poly for p in ring] if g['type']=='MultiPolygon' else [p for ring in g['coordinates'] for p in ring]
 return [min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)]
for fn in ('hunan_full.json','hunan_outline.json'):
 d=load(fn)
 print(fn,'DataVGCJextent',extent(d['features'][0]['geometry']) if fn.endswith('outline.json') else [min(extent(f['geometry'])[i] for f in d['features']) for i in range(2)]+[max(extent(f['geometry'])[i] for f in d['features']) for i in range(2,4)])
