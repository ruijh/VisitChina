# -*- coding: utf-8 -*-
import json, math, time
from pathlib import Path
from collections import Counter, defaultdict
import mapbox_vector_tile as mvt
ROOT=Path(__file__).resolve().parents[1]; OFM=ROOT/'data/geo/ofm'
man=json.loads((OFM/'tiles.json').read_text(encoding='utf-8'))
counts=Counter(); props=defaultdict(set); samples=defaultdict(list); geo_types=Counter(); t0=time.time(); n=0
for rec in man['tiles']:
    if not rec.get('file'): continue
    data=mvt.decode((ROOT/rec['file']).read_bytes()); n+=1
    for layer,obj in data.items():
        counts[layer]+=len(obj['features']); counts['_tiles_with_'+layer]+=1
        for f in obj['features']:
            p=f.get('properties',{}); props[layer].update(p.keys()); geo_types[(layer,f['geometry']['type'])]+=1
            if layer in ('place','water','waterway','water_name','mountain_peak','park') and len(samples[layer])<8 and p.get('name'):
                samples[layer].append({'p':p,'g':f['geometry'],'extent':obj['extent'],'tile':[rec['x'],rec['y']]})
print('tiles',n,'sec',round(time.time()-t0,1))
print('counts',dict(sorted(counts.items())))
for k in ['place','water','waterway','water_name','mountain_peak','park']:
    print('---',k,'props',sorted(props[k])[:40])
    for s in samples[k][:5]:
        print('   ',s['tile'],'ext',s['extent'],s['g']['type'], str(s['g']['coordinates'])[:70],{kk:s['p'].get(kk) for kk in ['name','name:zh','class','subclass','ele','rank','place','natural','water','waterway','tourism','leisure'] if kk in s['p']})
# coordinate formula on a known point sample: find place named 广州 and compute
def expand(g,tx,ty,extent):
    def conv(v):
        gx=tx+v[0]/extent; gy=ty+v[1]/extent; z=10
        return [gx/(2**z)*360-180, math.degrees(math.atan(math.sinh(math.pi*(1-2*gy/(2**z)))))]
    if isinstance(g,list):
        if len(g)>=2 and isinstance(g[0],(int,float)): return conv(g)
        return [expand(q,tx,ty,extent) for q in g] if False else [ [expand(q,tx,ty,extent) for q in elem] if isinstance(elem,list) and elem and isinstance(elem[0],list) else conv(elem) for elem in g]
    return g
# decode city place
for rec in man['tiles']:
    data=mvt.decode((ROOT/rec['file']).read_bytes())
    if 'place' in data:
        obj=data['place']; ext=obj['extent']
        for f in obj['features']:
            p=f.get('properties',{}); nm=p.get('name','')
            if nm in ('广州','Guangzhou','广州市','Guangzhou Shi') or p.get('name:en')=='Guangzhou':
                v=f['geometry']['coordinates']; gx=rec['x']+v[0]/ext; gy=rec['y']+v[1]/ext
                lon=gx/1024*360-180; lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*gy/1024))))
                print('CITY?',nm,p.get('name:en'),'class',p.get('class'),'tile',rec['x'],rec['y'],'raw',v,'->',round(lon,5),round(lat,5))
