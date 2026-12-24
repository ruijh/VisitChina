# -*- coding: utf-8 -*-
"""Download only Tianjin-owned inputs, retain originals, and decode every tile."""
import concurrent.futures, datetime, gzip, hashlib, io, json, math, os, time
from pathlib import Path
import requests
from PIL import Image
from shapely.geometry import shape, box
import mapbox_vector_tile

ROOT=Path(__file__).resolve().parents[1]
REGION=json.loads((ROOT/'data/region.json').read_text(encoding='utf-8'))
B=REGION['bbox']
SESSION=requests.Session()
SESSION.headers['User-Agent']='TianjinOfflineGuide/1.0 (civic geographic research; single-project download)'
INDEX=ROOT/'research'/'downloads.json'
now=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()

def save_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def fetch(url,path):
    if path.is_file() and path.stat().st_size>0:
        return path.read_bytes(),'cached'
    path.parent.mkdir(parents=True,exist_ok=True)
    last=None
    for n in range(5):
        try:
            r=SESSION.get(url,timeout=70)
            r.raise_for_status()
            if not r.content: raise ValueError('empty body')
            tmp=path.with_suffix(path.suffix+'.part')
            tmp.write_bytes(r.content)
            os.replace(tmp,path)
            return r.content, str(r.status_code)
        except Exception as e:
            last=repr(e)
            time.sleep(1+n*2)
    raise RuntimeError(f'{url}: {last}')

def deg2num(lng,lat,z):
    f=2.0**z
    return int((lng+180)/360*f), int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*f)

def bounds(z):
    x0,y1=deg2num(B[0],B[1],z)
    x1,y0=deg2num(B[2],B[3],z)
    return range(x0,x1+1),range(y0,y1+1)

def main():
    report={'province':'天津市','root':str(ROOT),'createdAt':now(),'downloads':[],'failures':[]}
    targets=[
      ('boundaryDistricts','https://geo.datav.aliyun.com/areas_v3/bound/120000_full.json','data/boundary/original/120000_full.gcj02.json'),
      ('boundaryProvince','https://geo.datav.aliyun.com/areas_v3/bound/120000.json','data/boundary/original/120000.gcj02.json')]
    for kind,url,rel in targets:
        try:
            raw,status=fetch(url,ROOT/rel)
            fc=json.loads(raw.decode('utf-8'))
            assert fc['type']=='FeatureCollection'
            assert all(f['properties'].get('parent',{}).get('adcode')==120000 or f['properties']['adcode']==120000 for f in fc['features'])
            record={'kind':kind,'url':url,'file':rel,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'datum':'GCJ-02, original server response','features':len(fc['features']),'decoded':'GeoJSON parse and adcode check passed'}
            report['downloads'].append(record)
            print(kind,len(fc['features']),len(raw),flush=True)
        except Exception as e:
            report['failures'].append({'url':url,'error':repr(e)})
    save_json(INDEX,report)
    for source,z in [('terrain',REGION['terrainZoom']),('ofm',REGION['ofmZoom'])]:
        xs,ys=bounds(z)
        tasks=[(x,y) for y in ys for x in xs]
        folder=ROOT/'data'/('dem/original' if source=='terrain' else 'ofm/original')/str(z)
        records=[]
        def one(t):
            x,y=t
            rel=folder.relative_to(ROOT)/str(x)/(str(y)+('.png' if source=='terrain' else '.pbf'))
            url=(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png' if source=='terrain' else f'https://tiles.openfreemap.org/planet/{z}/{x}/{y}.pbf')
            try:
                raw,status=fetch(url,ROOT/rel)
                rec={'z':z,'x':x,'y':y,'url':url,'file':rel.as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
                if source=='terrain':
                    with Image.open(io.BytesIO(raw)) as im:
                        im.load()
                        assert im.format=='PNG' and im.size==(256,256) and im.mode=='RGB'
                        elevation=[(r*256+g+b/256)-32768 for r,g,b in im.getdata()]
                    rec.update(format='PNG',size=[256,256],minimumElevation=min(elevation),maximumElevation=max(elevation),valid=True)
                else:
                    decoded=json.loads(gzip.decompress(raw).decode()) if raw[:2]==b'\x1f\x8b' and raw.startswith(b'\x1f\x8b{"') else None
                    tile=mapbox_vector_tile.decode(raw)
                    rec.update(format='MVT',compression='gzip' if raw[:2]==b'\x1f\x8b' else 'none',layers={name:len(layer['features']) for name,layer in tile.items()},extent=sorted({layer['extent'] for layer in tile.values()}),valid=bool(tile))
                    rec['bytesDecoded']=sum(rec['layers'].values())
                return rec
            except Exception as e:
                return {**dict(z=z,x=x,y=y,url=url,file=rel.as_posix()),'valid':False,'error':repr(e)}
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            for rec in pool.map(one,tasks):
                records.append(rec)
                if not rec['valid']: report['failures'].append(rec)
                print(source,len(records),'/',len(tasks),rec['z'],rec['x'],rec['y'],'OK' if rec['valid'] else rec.get('error'),flush=True)
        src={'source':'Mapzen Terrarium / AWS Open Data' if source=='terrain' else 'OpenFreeMap / OpenStreetMap contributors','zoom':z,'bbox':B,'tileRange':{'x0':min(xs),'x1':max(xs),'y0':min(ys),'y1':max(ys)},'requiredCount':len(tasks),'decodedCount':sum(r['valid'] for r in records),'complete':all(r['valid'] for r in records),'tiles':records}
        save_json(ROOT/'data'/('dem' if source=='terrain' else 'ofm')/'tiles.json',src)
    report['completedAt']=now()
    save_json(INDEX,report)
    if report['failures']: raise SystemExit('Downloads not complete; see research/downloads.json')

if __name__=='__main__':main()
