import json, math
from pathlib import Path
import mapbox_vector_tile as m
from shapely.geometry import shape, Point
p=shape(json.load(open('data/geo/taiwan-wgs84.geojson',encoding='utf8'))['features'][0]['geometry'])
rows=[]
for f in Path('data/osm/raw/10').glob('*/*.pbf'):
    d=m.decode(f.read_bytes(),default_options={'y_coord_down':True}).get('place')
    if not d: continue
    for a in d['features']:
        pr=a['properties']
        if pr.get('class')=='city' and pr.get('name:en') in ('Taipei','Taichung','Kaohsiung'):
            x=int(f.parent.name); y=int(f.stem); q=a['geometry']['coordinates']; e=d['extent']
            xx=x+q[0]/e; yy=y+q[1]/e; lon=xx/1024*360-180; lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*yy/1024))))
            pt=Point(lon,lat)
            rows.append({'name':pr['name:en'],'lon':lon,'lat':lat,'tile':str(f),'coords':q,'extent':e,'distanceToProvince':p.distance(pt),'covered':p.covers(pt)})
seen=set(); uniq=[]
for r in rows:
    key=(r['name'],round(r['lon'],7),round(r['lat'],7))
    if key not in seen: seen.add(key); uniq.append(r)
print(json.dumps(uniq,ensure_ascii=False,indent=1))
