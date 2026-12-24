import json,math
from pathlib import Path
from shapely.geometry import shape,Point
from shapely.ops import transform
import mapbox_vector_tile as m
p=shape(json.load(open('data/geo/taiwan-wgs84.geojson',encoding='utf8'))['features'][0]['geometry'])
f=Path('data/osm/raw/10/856/437.pbf')
for down in (True,False):
 d=m.decode(f.read_bytes(),default_options={'y_coord_down':down})
 l=d['place']; feat=next(f for f in l['features'] if f['properties'].get('name:en')=='Taipei' and f['properties'].get('class')=='city')
 print('down',down,'extent',l['extent'],'feature',feat)
 for opts in ({'x':856,'y':437,'ext':4096,'z':10,'ifMVTDownShiftTile':down},):
  local=transform(lambda a,b,c=None,tx=opts['x'],ty=opts['y'],ee=opts['ext']:(a+tx/ee,b+ty/ee),shape(feat['geometry']))
  world=transform(lambda a,b,c=None,zz=opts['z']:(a/2**zz*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*b/2**zz))))),local)
  print('local',local,'world',world,'distance',world.distance(p),'intersection',world.intersection(p),'contains',p.buffer(1e-8).contains(world))
print('pointRawGeometry',shape(next(f for f in m.decode(f.read_bytes(),default_options={'y_coord_down':True})['place']['features'] if f['properties'].get('name:en')=='Taipei' and f['properties'].get('class')=='city')['geometry']))
