# -*- coding: utf-8 -*-
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
from shapely.geometry import shape,mapping
G=Path(__file__).resolve().parents[1]/'data'/'geo'
d=json.loads((G/'beijing_full.json').read_text(encoding='utf-8'))
f=d['features'][0]
print(type(f), f['geometry']['type'],len(f['geometry']['coordinates']))
x={'type':f['geometry']['type'],'coordinates':f['geometry']['coordinates']}
g=shape(x)
print(type(g),g.geom_type,g.is_valid,len(g.geoms))
u=__import__('shapely.ops',fromlist=['unary_union']).unary_union(list(g.geoms))
print(type(u),u.is_valid,u.area)
