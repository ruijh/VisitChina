# -*- coding: utf-8 -*-
import os, json, math, glob
import mapbox_vector_tile as mvt
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T=os.path.join(ROOT,'data','geo','osm','tiles','10')
fs=glob.glob(os.path.join(T,'*','*.pbf'))
fs=[f for f in fs if os.path.getsize(f)>1000]
print('tiles present',len(fs))
# Kunming approx 102.833, 24.88 -> z10 x/y
def lon2t(x,z): return int(math.floor((x+180)/360*(1<<z)))
def lat2t(lat,z):
    r=math.radians(lat); return int(math.floor((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*(1<<z)))
z=10; tx,ty=lon2t(102.833,z),lat2t(24.88,z)
fp=os.path.join(T,str(tx),'%d.pbf'%ty); print('kunming tile',tx,ty,'exists',os.path.exists(fp))
b=open(fp,'rb').read(); d=mvt.decode(b,y_coord_down=True)
print('layers',list(d.keys()))
N=1<<z
for k in ('place','water','waterway','water_name','mountain_peak','park'):
    if k not in d: print(k,'absent'); continue
    L=d[k]; ext=L['extent']; print(k,'features',len(L['features']),'extent',ext)
for f in d.get('place',{}).get('features',[]):
    g=f['geometry']; p=f['properties']; nm=p.get('name') or p.get('name:zh')
    if not nm: continue
    def conv(pt):
        gx=tx*ext+pt[0]; gy=ty*ext+pt[1]
        return round(gx/(ext*N)*360-180,5), round(math.degrees(math.atan(math.sinh(math.pi*(1-2*gy/(ext*N))))),5)
    if g['type']=='Point':
        lon,lat=conv(g['coordinates'])
        if nm in ('昆明市','昆明','大理','丽江市','玉溪市','楚雄市') or p.get('class')=='city':
            print(' ',nm,p.get('class'),lon,lat)
