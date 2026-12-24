# -*- coding: utf-8 -*-
"""Resumable Beijing-only DataV / Terrarium / OpenFreeMap download & validation."""
import sys,json,hashlib,math,time,subprocess,struct,zlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
import requests
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; GEO=ROOT/'data'/'geo'; RAW=GEO/'raw'; DEM=ROOT/'data'/'dem'
CFG=json.loads((ROOT/'data'/'region.json').read_text(encoding='utf-8')); B=CFG['bbox']; G=GEO/'beijing_full.json'; O=GEO/'beijing_outline.json'
UA='BeijingOfflineTravelMap/1.0; independently downloaded geographic material'
def fetch(url):
 for n in range(4):
  try:
   r=requests.get(url,headers={'User-Agent':UA},timeout=60)
   if r.status_code==200 and r.content:
    return r.content
   print('HTTP',r.status_code,url,flush=True)
  except Exception as e: print('retry',url,str(e)[:100],flush=True)
  time.sleep(2**n)
 return None
for dst,url in [(G,'https://geo.datav.aliyun.com/areas_v3/bound/110000_full.json'),(O,'https://geo.datav.aliyun.com/areas_v3/bound/110000.json')]:
 raw=fetch(url)
 if raw is None:raise RuntimeError('DataV blocked '+url)
 doc=json.loads(raw)
 if not any(int(f['properties']['adcode'])==110000 for f in doc['features']) and dst==O:raise RuntimeError('wrong province')
 dst.write_bytes(raw);print('DataV',dst.name,len(doc['features']),hashlib.sha256(raw).hexdigest(),flush=True)
def xy(z,lon,lat):
 r=math.radians(lat);return ((lon+180)/360*2**z,(1-math.asinh(math.tan(r))/math.pi)/2*2**z)
jobs=[]
for z,path,url in [(CFG['terrainZoom'],DEM,'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'),(CFG['ofmZoom'],RAW/'ofm','https://tiles.openfreemap.org/planet/latest/{z}/{x}/{y}.pbf')]:
 a=xy(z,B[0],B[3]);b=xy(z,B[2],B[1]);x0,x1=math.floor(a[0]),math.floor(b[0]);y0,y1=math.floor(a[1]),math.floor(b[1])
 for x in range(x0,x1+1):
  for y in range(y0,y1+1):jobs.append((z,x,y,path,url))
print('required tiles',len(jobs),flush=True)
def one(job):
 z,x,y,path,tpl=job; dest=path/str(z)/str(x)/(str(y)+('.png' if z==9 else '.pbf'));url=tpl.format(z=z,x=x,y=y)
 if dest.is_file() and dest.stat().st_size>0: raw=dest.read_bytes()
 else:
  raw=fetch(url)
  if raw is None:return {'z':z,'x':x,'y':y,'error':'fetch failed','url':url}
  dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw);time.sleep(.05)
 rec={'z':z,'x':x,'y':y,'url':url,'file':str(dest.relative_to(ROOT)).replace(chr(92),'/'),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
 try:
  if z==9:
   import io
   with Image.open(io.BytesIO(raw)) as im:
    im.load()
    if im.format!='PNG' or im.size!=(256,256):raise ValueError('not 256 PNG')
    rec['decoded_size']=list(im.size);rec['elevation_range']=[int(min(im.convert('RGB').getpixel((i,j))[0]*256+im.convert('RGB').getpixel((i,j))[1]+im.convert('RGB').getpixel((i,j))[2]/256-32768 for i,j in [(0,0),(255,0),(0,255),(255,255)])),0]
  else:
   header=struct.unpack('>I',raw[:4])[0]
   if len(raw)<header+4:raise ValueError('truncated gzip')
   import mapbox_vector_tile
   decoded=mapbox_vector_tile.decode(raw)
   if not decoded:raise ValueError('empty decoded MVT')
   rec.update({'encoding':'Mapbox MLT transparent decompression','protobuf_bytes':len(raw),'layers':list(decoded)})
 except Exception as e:rec['error']=str(e)
 return rec
with ThreadPoolExecutor(max_workers=4) as ex:records=list(ex.map(one,jobs))
for z in (9,10):
 rows=[r for r in records if r['z']==z];xs=[r['x'] for r in rows];ys=[r['y'] for r in rows]
 doc={'zoom':z,'x0':min(xs),'x1':max(xs),'y0':min(ys),'y1':max(ys),'bbox':B,'source':'Mapzen Terrarium AWS Open Data' if z==9 else 'OpenFreeMap planet','tiles':rows,'complete':all('error' not in r for r in rows)}
 (DEM/'tiles.json' if z==9 else GEO/'ofm-tiles.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf-8')
print('BAD TILES',sum('error' in r for r in records),flush=True)
if any('error' in r for r in records):
 (GEO/'download-progress.json').write_text(json.dumps(records,indent=2),encoding='utf-8');raise SystemExit(2)
r=subprocess.run(['node',str(ROOT/'scripts'/'normalize_geo.mjs')],cwd=ROOT)
raise SystemExit(r.returncode)
