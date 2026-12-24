import hashlib,json,math,concurrent.futures,urllib.request,time,io
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];region=json.loads((ROOT/'data/region.json').read_text('utf-8'));L,B,R,T=region['bbox']
def xy(z,lng,lat):
 n=2**z;r=math.radians(lat)
 return int((lng+180)/360*n),int((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*n)
def tasks(z,base,mime):
 x0,y0=xy(z,L,T);x1,y1=xy(z,R,B)
 return [(z,x,y,base.format(z=z,x=x,y=y),mime) for y in range(y0,y1+1) for x in range(x0,x1+1)]
def fetch(t):
 z,x,y,url,mime=t;rel=f'data/{mime}'
 base=ROOT/('data/dem' if mime=='dem' else 'data/ofm');p=base/str(z)/str(x)/(str(y)+('.png' if mime=='dem' else '.pbf'))
 if p.exists():
  raw=p.read_bytes()
 else:
  raw=None
  for attempt in range(4):
   try:
    req=urllib.request.Request(url,headers={'User-Agent':'HebeiOfflineTravelMap/1.0'})
    with urllib.request.urlopen(req,timeout=90) as r:raw=r.read()
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);break
   except Exception as e:
    print('RETRY',z,x,y,repr(e),flush=True);time.sleep(attempt+1)
  if raw is None:return {'z':z,'x':x,'y':y,'error':'download failed','url':url}
 result={'z':z,'x':x,'y':y,'file':str(p.relative_to(base)).replace('\\','/'),'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
 try:
  if mime=='dem':
   with Image.open(io.BytesIO(raw)) as im:
    if im.size!=(256,256):raise ValueError('not a 256 png tile')
    im.load();rgb=im.convert('RGB');px=list(rgb.getdata());hs=[r*256+g+b/256-32768 for r,g,b in px[::4096]]
    result.update({'format':'PNG','size':[256,256],'terrarium_samples_m':hs})
  else:
   import mapbox_vector_tile
   if raw[:2]==b'\x1f\x8b':
    import gzip;raw=gzip.decompress(raw)
   layers=mapbox_vector_tile.decode(raw)
   result.update({'format':'MVT decoded','layers':{k:len(v['features']) for k,v in layers.items()}})
 except Exception as e:result.update({'decode_error':repr(e)})
 return result
def main():
 ts=tasks(9,'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png','dem')+tasks(10,'https://tiles.openfreemap.org/planet/20261220_080001_pt/{z}/{x}/{y}.pbf','ofm')
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
  rows=[]
  for r in ex.map(fetch,ts):
   rows.append(r);print(r.get('z'),r.get('x'),r.get('y'),r.get('bytes'),r.get('error') or r.get('decode_error','decoded'),flush=True)
 for kind,z,base in [('terrain',9,'dem'),('openfreemap',10,'ofm')]:
  sub=[r for r in rows if r['z']==z]
  doc={'kind':kind,'zoom':z,'bbox':region['bbox'],'count':len(sub),'decode_complete':all('decode_error' not in r and 'error' not in r for r in sub),'tiles':sub}
  (ROOT/'data'/base/'tiles.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf-8')
 ok=all(r.get('url') and 'error' not in r and 'decode_error' not in r for r in rows)
 print('TILES',len(rows),'COMPLETE',ok,flush=True);raise SystemExit(0 if ok else 1)
if __name__=='__main__':main()
