import collections,glob,json
from pathlib import Path
import mapbox_vector_tile as m
hits=[]; extent=collections.Counter(); examples=[]
for f in glob.glob('data/osm/raw/10/*/*.pbf'):
    pt=Path(f); z,x,y=int(pt.parent.parent.name),int(pt.parent.name),int(pt.stem)
    d=m.decode(open(f,'rb').read(),default_options={'y_coord_down':True})
    l=d.get('place'); extent[l['extent'] if l else None]+=1
    for a in (l or {}).get('features',[]):
        p=a['properties']; n=p.get('name','')
        if any(s in str(p) for s in ('台北市','臺中','台中','高雄市','Taichung','Kaohsiung')):
            hits.append({'tile':f,'extent':l['extent'],'type':a['geometry']['type'],'properties':p,'coords':a['geometry'].get('coordinates')})
        elif len(examples)<4: examples.append({'properties':p,'geometry':a['geometry']})
print(json.dumps({'extents':extent,'hits':hits[:30],'count':len(hits),'examples':examples},ensure_ascii=False,indent=1))
