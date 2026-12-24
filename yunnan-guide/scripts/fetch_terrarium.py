# -*- coding: utf-8 -*-
"""Download Mapzen Terrarium z9 DEM tiles covering Yunnan WGS84 bounds; raw PNGs + manifest."""
import os, json, time, hashlib, math, io, urllib.request, urllib.error, concurrent.futures as cf
from PIL import Image
from shapely.geometry import shape

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO=os.path.join(ROOT,'data','geo'); DEM=os.path.join(ROOT,'data','dem')
OUT=os.path.join(DEM,'tiles'); os.makedirs(OUT,exist_ok=True)
UA='YunnanTravelMapResearch/1.0 (independent local research)'
Z=9
prov=shape(json.load(open(os.path.join(GEO,'yunnan_outline_wgs84.json'),encoding='utf-8'))['features'][0]['geometry'])
lng0,lat0,lng1,lat1=prov.bounds; PAD=0.03
lng0-=PAD; lat0-=PAD; lng1+=PAD; lat1+=PAD

def fetch(url,tries=6,timeout=45):
    last=None
    for k in range(tries):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':UA})
            with urllib.request.urlopen(req,timeout=timeout) as r: return r.read(),r.status
        except Exception as e:
            last=e; time.sleep(1.2*(k+1))
    raise RuntimeError('fetch failed %s :: %s'%(url,last))

def sha(b): return hashlib.sha256(b).hexdigest()
def lon2tile(lon,z): return int(math.floor((lon+180.0)/360.0*(1<<z)))
def lat2tile(lat,z):
    r=math.radians(lat); return int(math.floor((1.0-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2.0*(1<<z)))

x0,x1=lon2tile(lng0,Z),lon2tile(lng1,Z); y0,y1=lat2tile(lat1,Z),lat2tile(lat0,Z)
jobs=[(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]
print('DEM z%d x %d..%d y %d..%d tiles=%d bbox=%s'%(Z,x0,x1,y0,y1,len(jobs),[round(lng0,4),round(lat0,4),round(lng1,4),round(lat1,4)]))

def one(xy):
    x,y=xy; url='https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'%(Z,x,y)
    rel='%d/%d/%d.png'%(Z,x,y); fp=os.path.join(OUT,rel); os.makedirs(os.path.dirname(fp),exist_ok=True)
    if os.path.exists(fp) and os.path.getsize(fp)>200:
        b=open(fp,'rb').read(); st=200; via='cache'
    else:
        b,st=fetch(url); via='download'; open(fp,'wb').write(b)
    if b[:8]!=b'\x89PNG\r\n\x1a\n': raise ValueError('not PNG')
    im=Image.open(io.BytesIO(b)); im.load(); rgb=im.convert('RGB')
    if rgb.size!=(256,256): raise ValueError('unexpected size %s'%(rgb.size,))
    # sample elevation at center using Terrarium formula
    r,g,bb=rgb.getpixel((128,128)); elev=r*256+g+bb/256-32768
    return {'z':Z,'x':x,'y':y,'file':rel,'url':url,'httpStatus':st,'via':via,'bytes':len(b),'sha256':sha(b),'size':[256,256],'centerElevationM':round(elev,2)}

items=[]; errors=[]
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    futs={ex.submit(one,xy):xy for xy in jobs}
    for f in cf.as_completed(futs):
        try: items.append(f.result())
        except Exception as e: errors.append({'tile':futs[f],'error':str(e)})
items.sort(key=lambda t:(t['y'],t['x']))
man={'source':'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png','provider':'Mapzen / AWS Open Data Terrain Tiles (Terrarium)','encoding':'elevation_m = R*256 + G + B/256 - 32768','zoom':Z,'x0':x0,'x1':x1,'y0':y0,'y1':y1,'bboxWgs84':[round(lng0,6),round(lat0,6),round(lng1,6),round(lat1,6)],'tileCount':len(items),'expectedCount':len(jobs),'totalBytes':sum(t['bytes'] for t in items),'tiles':items,'errors':errors,'fetchedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z')}
json.dump(man,open(os.path.join(DEM,'tiles.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('ok',len(items),'errors',len(errors),'cache',sum(1 for t in items if t['via']=='cache'),'bytes',man['totalBytes'],'elevRangeAtCenters',min(t['centerElevationM'] for t in items),max(t['centerElevationM'] for t in items))
