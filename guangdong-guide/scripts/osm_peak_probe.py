# -*- coding: utf-8 -*-
import json, math
from pathlib import Path
import mapbox_vector_tile as mvt
from shapely.geometry import shape, Point
from shapely.ops import unary_union
from shapely.prepared import prep
ROOT=Path(r'E:\3D地图\guangdong-guide'); OFM=ROOT/'data/geo/ofm'
full=json.loads((ROOT/'data/geo/wgs84/440000_full_wgs84.geojson').read_text(encoding='utf-8'))
prov=unary_union([shape(f['geometry']) for f in full['features']]).buffer(0); P=prep(prov)
print('prov contains test guangxi?',prov.contains(Point(110.1,24.0)),'hunan?',prov.contains(Point(112.0,25.3)),'guangzhou?',prov.contains(Point(113.26,23.13)))
man=json.loads((OFM/'tiles.json').read_text(encoding='utf-8'))
want={'圣堂山','韭菜岭','石坑崆','五指山','天门山'}
for rec in man['tiles']:
    data=mvt.decode((ROOT/rec['file']).read_bytes()); obj=data.get('mountain_peak')
    if not obj: continue
    ext=obj['extent']
    for f in obj['features']:
        p=f.get('properties') or {}; nm=p.get('name')
        if nm in want:
            v=f['geometry']['coordinates']; tx,ty=rec['x'],rec['y']
            gx=tx+v[0]/ext; gy=ty+(1-v[1]/ext); lon=gx/1024*360-180; lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*gy/1024))))
            print(nm,p.get('ele'),'tile',tx,ty,'raw',v,'->',round(lon,5),round(lat,5),'covers',P.covers(Point(lon,lat)),'bounds',round(prov.bounds[0],3),round(prov.bounds[1],3),round(prov.bounds[2],3),round(prov.bounds[3],3))
