import json
from pathlib import Path
from shapely.geometry import shape,Point,Polygon
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1]
prov=shape(json.loads((R/'data/boundary/chongqing_province_wgs84.geojson').read_text('utf-8'))['features'][0]['geometry'])
w=json.loads((R/'data/geo/osm_map_water.json').read_text('utf-8'))['features']
polys=[Polygon(p[0],p[1:]) for f in w for p in f['polygons']]
from shapely.strtree import STRtree
tree=STRtree(polys)
def inwater(p):
  for i in tree.query(p):
    if polys[i].contains(p): return True
  return False
raw=json.loads((R/'research/coords-raw.json').read_text('utf-8'))
for r in raw:
  print('##',r['id'],r['name'])
  for x in r['wiki']:
    if x.get('lat') is None: continue
    p=Point(x['lon'],x['lat']); print('  W',x['title'],round(x['lat'],5),round(x['lon'],5),'inProv' if prov.contains(p) else 'OUT','inWater' if inwater(p) else '-')
  for x in r['nominatim']:
    if 'lat' not in x: continue
    p=Point(x['lon'],x['lat']); print('  N',round(x['lat'],5),round(x['lon'],5),x['osm_type']+'/'+str(x['osm_id']),'inProv' if prov.contains(p) else 'OUT','inWater' if inwater(p) else '-',x['display_name'][:34])