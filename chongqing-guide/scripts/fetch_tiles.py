import hashlib,json,math,concurrent.futures,urllib.request,time,io,gzip
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; region=json.loads((ROOT/'data/region.json').read_text('utf-8')); L,B,R,T=region['bbox']
def getj(url):
  req=urllib.request.Request(url,headers={'User-Agent':'ChongqingTravelMap/1.0'})
  with urllib.request.urlopen(req,timeout=60) as r: return r.read()
OFM_DIR=ROOT/'data/ofm'; OFM_DIR.mkdir(parents=True,exist_ok=True)
tj_path=OFM_DIR/'tilejson.json'
if not tj_path.exists(): tj_path.write_bytes(getj('https://tiles.openfreemap.org/planet'))
TJ=json.loads(tj_path.read_text('utf-8'))
tpl=next(u for u in TJ['tiles'] if u.endswith('.pbf') and '{z}' in u and '{x}' in u and '{y}' in u)
def xy(z,lng,lat):
  n=2**z; r=math.radians(lat); return int((lng+180)/360*n), int((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*n)
def tasks(z,tpl,n):
  x0,y0=xy(z,L,T); x1,y1=xy(z,R,B)
  return [(z,x,y,tpl.replace('{z}',str(z)).replace('{x}',str(x)).replace('{y}',str(y))) for y in range(y0,y1+1) for x in range(x0,x1+1)]
def fetch(t):
  z,x,y,url=t; kind='dem' if url.endswith('.png') else 'ofm'; ext='.png' if kind=='dem' else '.pbf'; base=ROOT/'data'/kind; p=base/str(z)/str(x)/(str(y)+ext)
  if p.exists(): raw=p.read_bytes()
  else:
    raw=None
    for attempt in range(4):
      try:
        req=urllib.request.Request(url,headers={'User-Agent':'ChongqingTravelMap/1.0'})
        with urllib.request.urlopen(req,timeout=90) as r: raw=r.read()
        if not raw: raise ValueError('empty body')
        p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(raw); break
      except Exception as e: print('RETRY',z,x,y,repr(e),flush=True); time.sleep(attempt+1)
    if raw is None: return {'z':z,'x':x,'y':y,'error':'download failed','url':url}
  res={'z':z,'x':x,'y':y,'file':str(p.relative_to(base)).replace(chr(92),'/'),'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
  try:
    if kind=='dem':
      from PIL import Image
      with Image.open(io.BytesIO(raw)) as im:
        if im.size!=(256,256): raise ValueError('not a 256 png tile')
        im.load(); px=list(im.convert('RGB').getdata()); hs=[r*256+g+b/256-32768 for r,g,b in px[::4096]]
        res.update({'format':'PNG','size':[256,256],'terrarium_samples_m':hs})
    else:
      import mapbox_vector_tile
      d=raw
      if d[:2]==b'\x1f\x8b': d=gzip.decompress(d)
      layers=mapbox_vector_tile.decode(d)
      res.update({'format':'MVT decoded','layers':{k:len(v['features']) for k,v in layers.items()},'extent':{k:v['extent'] for k,v in layers.items()}})
  except Exception as e: res.update({'decode_error':repr(e)})
  return res
def main():
  ts=tasks(9,'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png',0)+tasks(10,tpl,0)
  with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: rows=list(ex.map(fetch,ts))
  for kind,z,base in [('terrain',9,'dem'),('openfreemap',10,'ofm')]:
    sub=[r for r in rows if r['z']==z]
    doc={'kind':kind,'zoom':z,'bbox':region['bbox'],'count':len(sub),'decode_complete':all('decode_error' not in r and 'error' not in r for r in sub),'tiles':sub}
    if kind=='openfreemap': doc.update({'tilejson_url':'https://tiles.openfreemap.org/planet','tilejson_sha256':hashlib.sha256(tj_path.read_bytes()).hexdigest(),'tiles_template':tpl,'attribution':TJ.get('attribution'),'tilejson':{k:v for k,v in TJ.items() if k not in ('vector_layers',)}})
    else: doc.update({'formula':'R*256+G+B/256-32768','source':'Mapzen Terrarium on AWS elevation-tiles-prod'})
    (ROOT/'data'/base/'tiles.json').write_text(json.dumps(doc,ensure_ascii=False,indent=1),encoding='utf-8')
  for r in rows:
    if r.get('error') or r.get('decode_error'): print('FAIL',r.get('z'),r.get('x'),r.get('y'),r.get('error') or r.get('decode_error'))
  ok=all(r.get('url') and not r.get('error') and not r.get('decode_error') for r in rows)
  dem=[r for r in rows if r['z']==9]; ofm=[r for r in rows if r['z']==10]
  print('DEM',len(dem),'tiles, samples range m:',min(min(x['terrarium_samples_m']) for x in dem),max(max(x['terrarium_samples_m']) for x in dem))
  print('OFM',len(ofm),'tiles, total bytes',sum(x['bytes'] for x in ofm),'layers seen',sorted({k for x in ofm for k in x.get('layers',{})}))
  print('TILES_TOTAL',len(rows),'COMPLETE',ok,'template',tpl); raise SystemExit(0 if ok else 1)
if __name__=='__main__': main()