"""Fetch real OpenFreeMap TileJSON and z10 vector tiles for the Guizhou bbox using the advertised versioned template."""
import os, json, math, time, hashlib, urllib.request, gzip, concurrent.futures
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OSM=os.path.join(ROOT,'data','osm'); TD=os.path.join(OSM,'tiles')
UA='guizhou-guide-research/1.0'; Z=10; TJ_URL='https://tiles.openfreemap.org/planet'
def sha(b): return hashlib.sha256(b).hexdigest()
def lon2tile(lon,z): return int(math.floor((lon+180.0)/360.0*(1<<z)))
def lat2tile(lat,z):
    r=math.radians(lat); return int(math.floor((1.0-math.asinh(math.tan(r))/math.pi)/2.0*(1<<z)))
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept-Encoding':'gzip'}); last=None
    for a in range(4):
        try:
            with urllib.request.urlopen(req,timeout=35) as r:
                b=r.read(); enc=r.headers.get('Content-Encoding',''); status=r.status
            if enc.lower()=='gzip' or b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
            assert status==200 and len(b)>20; return b
        except Exception as e: last=e; time.sleep(1.5*(a+1))
    raise last
os.makedirs(TD,exist_ok=True); tjp=os.path.join(OSM,'openfreemap_planet.json')
if not os.path.exists(tjp) or os.path.getsize(tjp)<100:
    tb=get(TJ_URL); open(tjp,'wb').write(tb)
tb=open(tjp,'rb').read(); tj=json.loads(tb.decode('utf-8')); tmpl=tj['tiles'][0]
assert '{z}' in tmpl and '{x}' in tmpl and '{y}' in tmpl and tmpl.endswith('.pbf'), tmpl
release=tmpl.split('/planet/')[1].split('/')[0] if '/planet/' in tmpl else 'unknown'
g=json.load(open(os.path.join(ROOT,'data','guizhou_outline_wgs84.json'),encoding='utf-8')); xs=[]; ys=[]
def walk(c):
    if isinstance(c[0],(int,float)): xs.append(c[0]); ys.append(c[1])
    else:
        for q in c: walk(q)
for f in g['features']: walk(f['geometry']['coordinates'])
BBOX={'lng0':min(xs),'lat0':min(ys),'lng1':max(xs),'lat1':max(ys)}
x0,x1=lon2tile(BBOX['lng0'],Z),lon2tile(BBOX['lng1'],Z); y0,y1=lat2tile(BBOX['lat1'],Z),lat2tile(BBOX['lat0'],Z)
jobs=[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]
print('OSM z%d x %d..%d y %d..%d count=%d template=%s release=%s'%(Z,x0,x1,y0,y1,len(jobs),tmpl,release))
def one(xy):
    x,y=xy; url=tmpl.format(z=Z,x=x,y=y); path=os.path.join(TD,'%d_%d_%d.pbf'%(Z,x,y)); via='cache'; b=open(path,'rb').read() if os.path.exists(path) else b''
    if len(b)<20 or b[:2]==b'\x1f\x8b': b=get(url); via='network'; open(path,'wb').write(b)
    return {'z':Z,'x':x,'y':y,'url':url,'path':os.path.relpath(path,ROOT).replace('\\','/'),'bytes':len(b),'sha256':sha(b),'via':via}
items=[]; errors=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    futs={ex.submit(one,j):j for j in jobs}
    for fut in concurrent.futures.as_completed(futs):
        j=futs[fut]
        try: items.append(fut.result())
        except Exception as e: errors.append({'tile':j,'error':str(e)})
items.sort(key=lambda t:(t['x'],t['y']))
man={'tilejsonUrl':TJ_URL,'tilejsonBytes':len(tb),'tilejsonSha256':sha(tb),'tilejsonVersion':tj.get('version'),'tilejsonAttribution':tj.get('attribution'),
     'tiles':tj.get('tiles'),'template':tmpl,'release':release,'minzoom':tj.get('minzoom'),'maxzoom':tj.get('maxzoom'),'zoom':Z,'x0':x0,'x1':x1,'y0':y0,'y1':y1,
     'bboxWgs84':BBOX,'tileCount':len(items),'networkCount':sum(t['via']=='network' for t in items),'cacheCount':sum(t['via']=='cache' for t in items),'errors':errors,
     'fetchedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'tiles':items}
json.dump(man,open(os.path.join(OSM,'tiles_manifest.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('ok',len(items),'errors',len(errors),'network',man['networkCount'],'cache',man['cacheCount'])
if errors or len(items)!=len(jobs): raise SystemExit(1)
