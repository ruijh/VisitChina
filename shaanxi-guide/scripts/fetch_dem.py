# -*- coding: utf-8 -*-
"""Download Mapzen Terrarium elevation tiles (z10) covering Shaanxi WGS-84 province bbox; record provenance + elevation stats."""
import os, json, math, hashlib, io, datetime, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests, numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'data', 'raw', 'dem', 'z10')
OUT = os.path.join(BASE, 'data', 'dem'); os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'shaanxi-guide-research/1.0 (offline travel map build)'}
TPL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
Z = 10
prov = json.load(open(os.path.join(BASE,'data','boundary','shaanxi-province-wgs84.geojson'), encoding='utf-8'))
xs=[]; ys=[]
for f in prov['features']:
    def walk(c):
        if isinstance(c[0], (int,float)): xs.append(c[0]); ys.append(c[1])
        else:
            for k in c: walk(k)
    walk(f['geometry']['coordinates'])
W,S,E,N = min(xs),min(ys),max(xs),max(ys)
def lon2x(lon): return int(math.floor((lon+180.0)/360.0*(1<<Z)))
def lat2y(lat):
    r=math.radians(lat); return int(math.floor((1.0 - math.log(math.tan(r)+1.0/math.cos(r))/math.pi)/2.0*(1<<Z)))
x0,x1,y0,y1 = lon2x(W),lon2x(E),lat2y(N),lat2y(S)
jobs=[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]
print('bbox',round(W,4),round(S,4),round(E,4),round(N,4),'tiles',len(jobs),'x',x0,x1,'y',y0,y1)

def decode(b):
    im=Image.open(io.BytesIO(b)); im.load()
    if im.size!=(256,256): raise ValueError('bad size %s'%(im.size,))
    a=np.asarray(im.convert('RGB'),dtype=np.float64)
    el=a[:,:,0]*256.0+a[:,:,1]+a[:,:,2]/256.0-32768.0
    return float(el.min()), float(el.max()), float(el.mean())

def get(x,y):
    url=TPL.format(z=Z,x=x,y=y); p=os.path.join(RAW,str(x),str(y)+'.png')
    b=None
    if os.path.exists(p) and os.path.getsize(p)>100:
        b=open(p,'rb').read()
    for attempt in range(4):
        try:
            if b is None:
                r=requests.get(url,headers=UA,timeout=60)
                if r.status_code!=200: raise RuntimeError('http %d'%r.status_code)
                b=r.content; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(b)
            mn,mx,mean=decode(b)
            return {'z':Z,'x':x,'y':y,'url':url,'path':'data/raw/dem/z10/%d/%d.png'%(x,y),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'min':round(mn,2),'max':round(mx,2),'mean':round(mean,2),'ok':True}
        except Exception as e:
            err=repr(e)[:160]; b=None; time.sleep(0.8*(attempt+1))
    return {'z':Z,'x':x,'y':y,'url':url,'ok':False,'error':err}

tiles=[]; t0=time.time()
with ThreadPoolExecutor(max_workers=12) as ex:
    futs={ex.submit(get,x,y):(x,y) for x,y in jobs}
    for i,fu in enumerate(as_completed(futs),1):
        tiles.append(fu.result())
        if i%100==0: print('  done',i,'/',len(jobs),round(time.time()-t0,1),'s',flush=True)
tiles.sort(key=lambda t:(t['x'],t['y']))
bad=[t for t in tiles if not t.get('ok')]
good=[t for t in tiles if t.get('ok')]
man={'generatedAt':datetime.datetime.now().isoformat(),'source':'Mapzen / AWS Terrain Tiles (Terrarium)','urlTemplate':TPL,'zoom':Z,'decode':'elevation_m = R*256 + G + B/256 - 32768','bbox_wgs84':{'west':W,'south':S,'east':E,'north':N},'tileRange':{'x':[x0,x1],'y':[y0,y1]},'tileCount':len(tiles),'okCount':len(good),'failedCount':len(bad),'minElevation':min(t['min'] for t in good),'maxElevation':max(t['max'] for t in good),'tiles':tiles}
json.dump(man,open(os.path.join(OUT,'dem-manifest.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('DEM done ok',len(good),'failed',len(bad),'elev',man['minElevation'],'..',man['maxElevation'],'m','secs',round(time.time()-t0,1))
if bad: print('bad sample',bad[:3])
