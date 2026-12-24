import json,os
from shapely.geometry import shape
B=r'E:\3D地图\shaanxi-guide'
prov=shape(json.load(open(B+r'\data\boundary\shaanxi-province-wgs84.geojson',encoding='utf-8'))['features'][0]['geometry'])
buf=prov.buffer(0.0015)
d=json.load(open(B+r'\data\osm\osm-layers.json',encoding='utf-8'))['layers']
bad=[]
for layer in ('water','park'):
    for i,r in enumerate(d[layer]):
        if 'geom' not in r: continue
        g=shape(r['geom']); o=g.difference(buf).area; ratio=o/max(g.area,1e-12)
        if ratio>1e-3: bad.append((round(ratio,4),layer,r['name'],r['cls'],g.geom_type,round(g.area,5),g.bounds))
for layer in ('waterway',):
    for r in d[layer]:
        if 'geom' not in r: continue
        g=shape(r['geom']); ratio=g.difference(buf).length/max(g.length,1e-12)
        if ratio>1e-3: bad.append((round(ratio,4),layer,r['name'],r['cls'],g.geom_type,round(g.length,4),g.bounds))
bad.sort(reverse=True); print('bad count',len(bad)); [print(x) for x in bad[:8]]
print('park with geom types',{t:sum(1 for r in d['park'] if 'geom' in r and r['geom']['type']==t) for t in set(r['geom']['type'] for r in d['park'] if 'geom' in r)})
