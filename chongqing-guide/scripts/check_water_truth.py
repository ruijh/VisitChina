import json
from pathlib import Path
R=Path(r'E:/3D地图/chongqing-guide')
w=json.loads((R/'data/geo/osm_map_water.json').read_text('utf-8'))['features']
def bb(f):
  xs=[];ys=[]
  for poly in f['polygons']:
    for r in poly:
      xs+=[p[0] for p in r]; ys+=[p[1] for p in r]
  return min(xs),min(ys),max(xs),max(ys)
cnt=0
for f in w:
  b=bb(f)
  if b[0]<106.60 and b[2]>106.55 and b[1]<29.62 and b[3]>29.52:
    print('water near yuzhong',[round(v,4) for v in b]); cnt+=1
    if cnt>6: break
ww=json.loads((R/'data/geo/osm_map_waterway.json').read_text('utf-8'))['features']
for f in ww:
  if f['props'].get('name') in ('长江','嘉陵江','乌江'):
    l=f['lines'][0]; pts=[l[0],l[len(l)//2],l[-1]]; print('waterway',f['props'].get('name'),len(f['lines']),pts)
wn=json.loads((R/'data/geo/osm_map_water_name.json').read_text('utf-8'))['features']
for f in wn[:12]:
  print('water_name',f['props'].get('name'),f['type'],f.get('points') or (f.get('lines') or [['-']])[0][0])