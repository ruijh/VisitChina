import json,collections
from pathlib import Path
from shapely.geometry import shape
fs=json.load(open('data/osm/layers/place.geojson',encoding='utf8'))['features']
p=shape(json.load(open('data/geo/taiwan-wgs84.geojson',encoding='utf8'))['features'][0]['geometry'])
rows=[]
for f in fs:
    pr=f['properties']; n=pr.get('name:en','')
    if n in ('Taipei','Taichung','Kaohsiung'):
        g=shape(f['geometry']); rows.append({'name':n,'class':pr.get('class'),'featureClass':pr.get('featureClass'),'geom':g.geom_type,'lon':g.bounds[0],'lat':g.bounds[1],'inside':p.buffer(1e-8).contains(g)})
print(json.dumps({'placeFeatures':len(fs),'cityRows':rows,'cityNames':[(f['properties'].get('name'),f['properties'].get('name:en')) for f in fs if f['properties'].get('class')=='city'][:30]},ensure_ascii=False,indent=1))
