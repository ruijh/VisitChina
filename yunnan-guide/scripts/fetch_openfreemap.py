# -*- coding: utf-8 -*-
"""Read OpenFreeMap planet TileJSON, download versioned z10 .pbf tiles covering Yunnan bounds."""
import os, sys, json, time, hashlib, math, urllib.request, urllib.error, concurrent.futures as cf
from shapely.geometry import shape

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO=os.path.join(ROOT,'data','geo'); OSM=os.path.join(GEO,'osm'); TILES=os.path.join(OSM,'tiles')
os.makedirs(TILES,exist_ok=True)
UA='YunnanTravelMapResearch/1.0 (independent local research)'

def fetch(url,tries=6,timeout=40):
    last=None
    for k in range(tries):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':UA})
            with urllib.request.urlopen(req,timeout=timeout) as r:
                return r.read(),r.status,dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code==404: return None,404,dict(e.headers or {})
            last=e; time.sleep(1.0*(k+1))
        except Exception as e:
            last=e; time.sleep(1.0*(k+1))
    raise RuntimeError('fetch failed %s :: %s'%(url,last))

def sha(b): return hashlib.sha256(b).hexdigest()
def lon2tile(lon,z): return int(math.floor((lon+180.0)/360.0*(1<<z)))
def lat2tile(lat,z):
    r=math.radians(lat); return int(math.floor((1.0-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2.0*(1<<z)))

def do_tilejson():
    fp=os.path.join(OSM,'openfreemap_planet.json')
    if not os.path.exists(fp) or os.path.getsize(fp)<100:
        b,st,hd=fetch('https://tiles.openfreemap.org/planet'); open(fp,'wb').write(b)
    tj=json.load(open(fp,encoding='utf-8'))
    return tj

Z=10
def do_download():
    tj=do_tilejson(); template=tj['tiles'][0]
    assert '/planet/' in template and template.endswith('/{z}/{x}/{y}.pbf'), template
    prov=shape(json.load(open(os.path.join(GEO,'yunnan_outline_wgs84.json'),encoding='utf-8'))['features'][0]['geometry'])
    lng0,lat0,lng1,lat1=prov.bounds; PAD=0.015
    lng0-=PAD; lat0-=PAD; lng1+=PAD; lat1+=PAD
    x0,x1=lon2tile(lng0,Z),lon2tile(lng1,Z); y0,y1=lat2tile(lat1,Z),lat2tile(lat0,Z)
    jobs=[(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]
    print('OSM z%d x %d..%d y %d..%d tiles=%d template=%s'%(Z,x0,x1,y0,y1,len(jobs),template))
    def one(xy):
        x,y=xy; url=template.replace('{z}',str(Z)).replace('{x}',str(x)).replace('{y}',str(y))
        fp=os.path.join(TILES,str(Z),str(x),'%d.pbf'%y); os.makedirs(os.path.dirname(fp),exist_ok=True)
        if os.path.exists(fp) and os.path.getsize(fp)>0:
            b=open(fp,'rb').read(); st=200; hd={}; via='cache'
        else:
            b,st,hd=fetch(url); via='download'
            if b is not None: open(fp,'wb').write(b)
        return {'z':Z,'x':x,'y':y,'url':url,'httpStatus':st,'bytes':len(b) if b is not None else 0,'sha256':sha(b) if b is not None else None,'via':via,'empty':(b is None or len(b)==0),'contentType':hd.get('Content-Type') if via=='download' else None,'contentEncoding':hd.get('Content-Encoding') if via=='download' else None}
    items=[]; errors=[]
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        futs={ex.submit(one,xy):xy for xy in jobs}
        for i,f in enumerate(cf.as_completed(futs)):
            try: items.append(f.result())
            except Exception as e: errors.append({'tile':futs[f],'error':str(e)})
            if (i+1)%150==0: print('  progress',i+1,'/',len(jobs),flush=True)
    items.sort(key=lambda t:(t['y'],t['x']))
    tjraw=open(os.path.join(OSM,'openfreemap_planet.json'),'rb').read()
    man={'tilejsonUrl':'https://tiles.openfreemap.org/planet','tilejsonSha256':sha(tjraw),'tilejsonBytes':len(tjraw),'template':template,'release':template.split('/planet/')[1].split('/')[0],'zoom':Z,'x0':x0,'x1':x1,'y0':y0,'y1':y1,'bboxWgs84':[round(lng0,6),round(lat0,6),round(lng1,6),round(lat1,6)],'tileCount':len(items),'expectedCount':len(jobs),'emptyTiles':sum(1 for t in items if t['empty']),'missing404':sum(1 for t in items if t['httpStatus']==404),'totalBytes':sum(t['bytes'] for t in items),'tiles':items,'errors':errors,'fetchedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z')}
    json.dump(man,open(os.path.join(OSM,'tiles_manifest.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('downloaded ok',len(items),'errors',len(errors),'empty',man['emptyTiles'],'404',man['missing404'],'bytes',man['totalBytes'],'release',man['release'])

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='tilejson':
        tj=do_tilejson(); print('tiles',tj['tiles']); print('vector_layers',[l['id'] for l in tj.get('vector_layers',[])])
    else: do_download()
