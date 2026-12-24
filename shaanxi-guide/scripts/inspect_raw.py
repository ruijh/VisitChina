import json
d=json.load(open(r'E:\3D地图\shaanxi-guide\data\raw_boundary_probe.json',encoding='utf-8'))
print('datav keys',list(d.keys()),'n',len(d['features']))
for f in d['features']: p=f['properties']; print(p.get('adcode'),p.get('name'),f['geometry']['type'],len(f['geometry']['coordinates']))
t=json.load(open(r'E:\3D地图\shaanxi-guide\data\raw_ofm_planet.json',encoding='utf-8'))
print('tilejson keys',list(t.keys()))
for k in ('tilejson','name','version','attribution','scheme','minzoom','maxzoom','tiles','bounds','center'): print(k,str(t.get(k))[:300])
print('vector_layers',[v.get('id') for v in t.get('vector_layers',[])])
