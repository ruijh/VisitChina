import mapbox_vector_tile as mvt, math, json
from pathlib import Path
p=Path(r'E:\3D地图\guangdong-guide\data\geo\ofm\tiles\834\444.pbf')
for ycd in [False, True, None]:
    kw={} if ycd is None else {'y_coord_down':ycd}
    d=mvt.decode(p.read_bytes(),**kw); obj=d['place']; ext=obj['extent']
    hits=[]
    for f in obj['features']:
        pr=f.get('properties',{})
        if pr.get('name')=='广州市':
            hits.append(f['geometry']['coordinates'])
    print('y_coord_down',ycd,'hits',hits[:3])
    for v in hits[:1]:
        for mode in ['plus','flip']:
            gx=834+v[0]/ext; gy=444+(v[1]/ext if mode=='plus' else 1-v[1]/ext)
            lon=gx/1024*360-180; lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*gy/1024))))
            print('  ',mode,round(lon,5),round(lat,5))
