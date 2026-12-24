# -*- coding: utf-8 -*-
"""Read the live OpenFreeMap TileJSON, download its real version for Tianjin only.
Preserve every HTTP/decode result; never silently fall back to another province.
"""
import concurrent.futures,datetime,json,math,hashlib
from pathlib import Path
import requests,mapbox_vector_tile
R=Path(__file__).resolve().parents[1]
S=requests.Session();S.headers['User-Agent']='TianjinOfflineGuide/1.0 (single-area offline map research)'
bbox=json.loads((R/'data/region.json').read_text(encoding='utf-8'))['bbox']
def num(lon,lat):
    n=2**10
    return int((lon+180)/360*n),int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n)
x0,y1=num(bbox[0],bbox[1]);x1,y0=num(bbox[2],bbox[3])
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
res=S.get('https://tiles.openfreemap.org/planet',timeout=45);res.raise_for_status();tj=res.json()
assert len(tj['tiles'])==1 and '{z}' in tj['tiles'][0]
(R/'research/openfreemap-tilejson.json').write_bytes(res.content)
def one(pt):
    x,y=pt;url=tj['tiles'][0].replace('{z}','10').replace('{x}',str(x)).replace('{y}',str(y))
    rel=Path('data/ofm/version-20261220_080001_pt/10')/str(x)/(str(y)+'.pbf')
    rec={'x':x,'y':y,'z':10,'url':url,'file':rel.as_posix(),'valid':False}
    try:
        r=S.get(url,timeout=50);rec.update(httpStatus=r.status_code,bytes=len(r.content),sha256=hashlib.sha256(r.content).hexdigest());r.raise_for_status()
        if not r.content:raise ValueError('empty response body')
        path=R/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(r.content)
        tile=mapbox_vector_tile.decode(r.content)
        rec.update(valid=bool(tile),layers={k:len(v['features']) for k,v in tile.items()},extents=sorted({v['extent'] for v in tile.values()}))
    except Exception as e:rec['error']=repr(e)
    print(x,y,rec.get('bytes'),rec.get('valid'),rec.get('layers',rec.get('error')),flush=True);return rec
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    tiles=list(pool.map(one,[(x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]))
out={'source':'OpenFreeMap / OpenMapTiles / OpenStreetMap contributors','sourceTileJSON':'https://tiles.openfreemap.org/planet','tilejsonVersion':tj.get('version'),'releaseTileTemplate':tj['tiles'][0],'retrievedAt':now,'zoom':10,'bbox':bbox,'tileRange':{'x0':x0,'x1':x1,'y0':y0,'y1':y1},'requiredCount':len(tiles),'decodedCount':sum(bool(t['valid']) for t in tiles),'complete':all(t['valid'] for t in tiles),'tiles':tiles,'license':'https://www.openstreetmap.org/copyright','projection':'WGS84 lon/lat via slippy-map inverse'}
(R/'data/ofm/version-tiles.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8');print('RESULT',out['decodedCount'],'/',out['requiredCount'],flush=True)
