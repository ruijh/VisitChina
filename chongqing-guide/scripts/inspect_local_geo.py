import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def bbox(ring):
  xs=[p[0] for p in ring]; ys=[p[1] for p in ring]; return [round((min(xs)+max(xs))/2,5),round((min(ys)+max(ys))/2,5),round(max(xs)-min(xs),3),round(max(ys)-min(ys),3)]
pk=json.loads((R/'data/geo/osm_map_park.json').read_text('utf-8'))['features']
print('PARK',len(pk))
for f in pk:
  if f['type']!=3: print(' ',f['props'].get('name'),'type',f['type']); continue
  b=bbox(f['polygons'][0][0]); print(' ',f['props'].get('name'),f['props'].get('class'),b)
mp=json.loads((R/'data/geo/osm_map_mountain_peak.json').read_text('utf-8'))['features']
tgt=[f for f in mp if any(k in (f['props'].get('name') or '') for k in ('金佛','仙女','白马','缙云','歌乐','四面','黑山','巫山','桃源'))]
print('PEAKS',[(f['props'].get('name'),f['props'].get('ele'),f['points'][0]) for f in tgt])
pl=json.loads((R/'data/geo/osm_map_place.json').read_text('utf-8'))['features']
t2=[f for f in pl if any(k in (f['props'].get('name') or '') for k in ('桃花源','仙女山','宝顶','金佛山','天生'))]
print('PLACES',[(f['props'].get('name'),f['props'].get('class'),f['points'][0]) for f in t2][:20])