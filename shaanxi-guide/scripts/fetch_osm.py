# -*- coding: utf-8 -*-
"""Download OpenFreeMap z10 vector tiles (versioned template from live TileJSON) covering Shaanxi."""
import os, json, math, hashlib, datetime, time, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'data', 'raw', 'osm', 'z10'); os.makedirs(RAW, exist_ok=True)
OUT = os.path.join(BASE, 'data', 'osm'); os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'shaanxi-guide-research/1.0 (offline travel map build)'}
tj = json.load(open(os.path.join(BASE,'data','raw_ofm_planet.json'), encoding='utf-8'))
TPL = tj['tiles'][0]; Z = 10
prov = json.load(open(os.path.join(BASE,'data','boundary','shaanxi-province-wgs84.geojson'), encoding='utf-8'))
xs=[]; ys=[]
for f in prov['features']:
    def walk(c):
        if isinstance(c[0],(int,float)): xs.append(c[0]); ys.append(c[1])
        else:
            for k in c: walk(k)
    walk(f['geometry']['coordinates'])
W,S,E,N=min(xs),min(ys),max(xs),max(ys)
def lon2x(lon): return int(math.floor((lon+180.0)/360.0*(1<<Z)))
def lat2y(lat):
    r=math.radians(lat); return int(math.floor((1.0-math.log(math.tan(r)+1.0/math.cos(r))/math.pi)/2.0*(1<<Z)))
x0,x1,y0,y1=lon2x(W),lon2x(E),lat2y(N),lat2y(S)
jobs=[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]
print('tiles',len(jobs),'x',x0,x1,'y',y0,y1,'tpl',TPL)

def get(x,y):
    url=TPL.format(z=Z,x=x,y=y); p=os.path.join(RAW,str(x),str(y)+'.pbf')
    status=None; err=''
    for attempt in range(4):
        try:
            if os.path.exists(p) and os.path.getsize(p)>0:
                b=open(p,'rb').read(); status=200
            else:
                r=requests.get(url,headers=UA,timeout=45); status=r.status_code
                if r.status_code==404: return {'z':Z,'x':x,'y':y,'url':url,'ok':False,'http':404,'note':'empty tile'}
                if r.status_code!=200: raise RuntimeError('http %d'%r.status_code)
                b=r.content; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(b)
            return {'z':Z,'x':x,'y':y,'url':url,'path':'data/raw/osm/z10/%d/%d.pbf'%(x,y),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'ok':True,'http':status}
        except Exception as e:
            err=repr(e)[:160]; time.sleep(0.7*(attempt+1))
    return {'z':Z,'x':x,'y':y,'url':url,'ok':False,'error':err}

tiles=[]; t0=time.time()
with ThreadPoolExecutor(max_workers=8) as ex:
    futs=[ex.submit(get,x,y) for x,y in jobs]
    for i,fu in enumerate(as_completed(futs),1):
        tiles.append(fu.result())
        if i%100==0: print('  done',i,'/',len(jobs),round(time.time()-t0,1),'s',flush=True)
tiles.sort(key=lambda t:(t['x'],t['y']))
good=[t for t in tiles if t.get('ok')]; bad=[t for t in tiles if not t.get('ok')]
man={'generatedAt':datetime.datetime.now().isoformat(),'source':'OpenFreeMap planet vector tiles (OpenMapTiles schema, OSM data)','tilejson':{'url':'https://tiles.openfreemap.org/planet','version':tj.get('version'),'tiles':tj.get('tiles'),'attribution':tj.get('attribution'),'vector_layers':[v.get('id') for v in tj.get('vector_layers',[])]},'zoom':Z,'tileTemplate':TPL,'bbox_wgs84':{'west':W,'south':S,'east':E,'north':N},'tileRange':{'x':[x0,x1],'y':[y0,y1]},'tileCount':len(tiles),'okCount':len(good),'failedCount':len(bad),'totalBytes':sum(t.get('bytes',0) for t in good),'tiles':tiles}
json.dump(man,open(os.path.join(OUT,'osm-download-manifest.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('OSM download done ok',len(good),'failed',len(bad),'MB',round(man['totalBytes']/1048576,2),'secs',round(time.time()-t0,1))
if bad: print('bad',[(t['x'],t['y'],t.get('http'),t.get('error')) for t in bad][:6])
