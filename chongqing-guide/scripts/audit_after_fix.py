import json
from pathlib import Path
R=Path(r'E:/3D地图/chongqing-guide')
a=json.loads((R/'data/geo/osm-audit.json').read_text('utf-8'))
print('checks',a['checks'])
print('filter',{k:v for k,v in a['place_display_filter'].items() if k!='nonlocal_admin_names'})
print('nonlocal',a['place_display_filter']['nonlocal_admin_names'])
mp=json.loads((R/'data/geo/osm_map_mountain_peak.json').read_text('utf-8'))['features']
for f in mp:
  n=f['props'].get('name') or ''
  if any(k in n for k in ('金佛山','缙云山','歌乐山','仙女山','白马山','四面山')): print('peak',n,f['props'].get('ele'),f['points'][0])
pl=json.loads((R/'data/geo/osm_map_place.json').read_text('utf-8'))['features']
print('place classes',{c:sum(1 for f in pl if f['props'].get('class')==c) for c in sorted({f['props'].get('class') for f in pl})})
print('sample places',[f['props'].get('name') for f in pl if f['props'].get('class')=='city'][:12])