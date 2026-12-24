# Mapzen Terrarium DEM tiles downloader for an isolated Jiangxi travel map project
import sys, json, time, math, urllib.request, io
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
lng0,lat0,lng1,lat1=108.35,28.9,116.15,33.45
Z=9
n=2**Z
tile_y=lambda lat:int((1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*n)
tile_x=lambda lon:int((lon+180)/360*n)
x0,x1=tile_x(lng0)-1,tile_x(lng1)+1;y0,y1=tile_y(lat1)-1,tile_y(lat0)+1
OUT=ROOT/'data'/'dem';OUT.mkdir(parents=True,exist_ok=True)
headers={'User-Agent':'JiangxiGuide/1.0 (offline educational 3D map)'}
def one(pos):
 x,y=pos;file=OUT/f'{Z}_{x}_{y}.png'
 if file.exists() and file.stat().st_size>100:return dict(x=x,y=y,file=file.name,bytes=file.stat().st_size)
 url=f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png'
 req=urllib.request.Request(url,headers=headers)
 for a in range(3):
  try:
   with urllib.request.urlopen(req,timeout=60) as r:b=r.read()
   Image.open(io.BytesIO(b)).verify();file.write_bytes(b);print('tile',x,y,len(b),flush=True);return dict(x=x,y=y,file=file.name,bytes=len(b))
  except Exception as e:
   print('retry',x,y,str(e),flush=True);time.sleep(2+a*3)
 raise RuntimeError(f'DEM failed: {url}')
positions=[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]
with ThreadPoolExecutor(max_workers=3) as executor:records=list(executor.map(one,positions))
(OUT/'tiles.json').write_text(json.dumps(dict(zoom=Z,x0=x0,x1=x1,y0=y0,y1=y1,bbox=dict(lng0=lng0,lat0=lat0,lng1=lng1,lat1=lat1),tiles=records),ensure_ascii=False,indent=1),encoding='utf-8')
print('DONE',len(records),file=None)