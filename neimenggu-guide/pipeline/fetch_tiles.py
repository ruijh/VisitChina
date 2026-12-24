"""Download only Inner Mongolia intersecting tiles, assess and decode real bytes."""
import concurrent.futures,datetime,json,math,time
from pathlib import Path
import numpy as np
from PIL import Image
from shapely.geometry import shape,box,mapping,Polygon
from shapely.prepared import prep
from shapely.ops import unary_union
import mapbox_vector_tile
from http_utils import ROOT,request,sha256_bytes
from coordinate import lng_lat_to_tile,tile_bbox,tile_to_lng_lat

FC=json.loads((ROOT/'data/boundary-wgs84.json').read_text(encoding='utf-8'))
boundary=unary_union([shape(f['geometry']) for f in FC['features']]); prepped=prep(boundary)
minx,miny,maxx,maxy=boundary.bounds

def candidates(z):
    fx0,fy0=lng_lat_to_tile(minx,miny,z); fx1,fy1=lng_lat_to_tile(maxx,maxy,z)
    out=[]
    for y in range(math.floor(fy1),math.floor(fy0)+1):
        for x in range(math.floor(fx0),math.floor(fx1)+1):
            if prepped.intersects(box(*tile_bbox(x,y,z))): out.append((z,x,y))
    out.sort()
    return out

def path_for(kind,z,x,y): return ROOT/'data/tiles'/kind/str(z)/str(x)/(str(y)+('.png' if kind=='terrain' else '.pbf'))

def work(row):
    kind,z,x,y=row
    base=('https://s3.amazonaws.com/elevation-tiles-prod/terrarium' if kind=='terrain' else 'https://tiles.openfreemap.org/planet/20261220_080001_pt')
    url=f'{base}/{z}/{x}/{y}'+('.png' if kind=='terrain' else '.pbf')
    dest=path_for(kind,z,x,y)
    record={'kind':kind,'z':z,'x':x,'y':y,'url':url,'file':str(dest.relative_to(ROOT)).replace('\\','/'),'bboxWgs84':tile_bbox(x,y,z)}
    last=''
    for attempt in range(4):
        try:
            if dest.exists():
                b=dest.read_bytes()
            else:
                b,headers,status,final=request(url,timeout=90,attempts=1)
                # OpenFreeMap documents empty wildcard tiles with HTTP 200 and length 0.
                # Preserve their zero-length receipt; do not decode or count as content.
                if len(b)>0:
                    dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(b)
            record.update(bytes=len(b),sha256=sha256_bytes(b),attempts=attempt+1)
            if kind=='terrain':
                if len(b)==0: raise ValueError('empty elevation tile')
                with Image.open(dest) as im:
                    im.load()
                    a=np.array(im.convert('RGB'),dtype=np.float64)
                    if a.shape!=(256,256,3): raise ValueError(f'unexpected pixel shape {a.shape}')
                    m=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
                    record.update(decoded=True,imageSize=list(a.shape[:2])[::-1],elevRange=[float(m.min()),float(m.max())],status='decoded')
            else:
                record.update(decoded=False,status='empty_tile' if not b else 'downloaded')
                if b:
                    # Full decode is done by the seam-aware context-aware extraction stage.
                    record.update(status='downloaded_pending_extract')
            return record
        except Exception as e:
            last=repr(e); time.sleep(2**attempt)
    record.update(status='failed',error=last,decoded=False)
    return record

rows=[('terrain',z,x,y) for z,x,y in candidates(9)]
rows += [('osm',z,x,y) for z,x,y in candidates(10)]
started=datetime.datetime.now(datetime.timezone.utc).isoformat()
print(json.dumps({'candidateTiles':len(rows),'terrain':len(rows)//3 if False else len(candidates(9)),'ofm':len(candidates(10))},ensure_ascii=False),flush=True)
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for i,r in enumerate(pool.map(work,rows),1):
        results.append(r)
        if i%250==0: print(f'{i}/{len(rows)}',flush=True)
results=results+[{'kind':kind,'z':z,'x':x,'y':y,'status':'failed','error':'omitted','decoded':False} for kind,z,x,y in []]
counts={}
for r in results: counts[r['status']]=counts.get(r['status'],0)+1
ledger={'retrievedAt':started,'coordinateSystems':{'tiles':'XYZ/WebMercator source','positionsForGeoJSON':'tile_to_lng_lat inverse => WGS84 lon/lat; never raw Mercator metres'},'boundaryChecksum':sha256_bytes((ROOT/'data/boundary-wgs84.json').read_bytes()),'sources':{'terrain':'https://github.com/tilezen/joerd/blob/master/docs/formats.md','openfreemap':'https://openfreemap.org/quick_start/'},'counts':counts,'total':len(results),'items':results}
(ROOT/'data/tiles').mkdir(exist_ok=True)
(ROOT/'data/tiles/ledger.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(counts,ensure_ascii=False),flush=True)
