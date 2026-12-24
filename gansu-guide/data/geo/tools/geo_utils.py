# -*- coding: utf-8 -*-
"""Gansu-only paths, exact Web-Mercator tiles and atomic IO."""
import hashlib, json, math, os
from pathlib import Path
import requests
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ROOT = Path(__file__).resolve().parents[1]
assert ROOT == PROJECT_ROOT / 'data' / 'geo'
WORK = (92.0, 32.2, 109.45, 43.65)
ZOOM = 9
UA = 'GansuGuideGeoInput/1.0 (independent offline z9 Mapzen/OpenFreeMap download)'
def tile_x(lon,z): return (lon+180.0)/360.0*(2**z)
def tile_y(lat,z): return (1.0-math.asinh(math.tan(math.radians(max(-85.0511287798,min(85.0511287798,lat)))))/math.pi)/2.0*(2**z)
def tile_bounds(bbox,z=ZOOM):
 w,s,e,n=bbox
 return [(z,x,y) for x in range(math.floor(tile_x(w,z)),math.floor(tile_x(e,z))+1) for y in range(math.floor(tile_y(n,z)),math.floor(tile_y(s,z))+1)]
def bbox_dict(b=WORK): return dict(west=b[0],south=b[1],east=b[2],north=b[3],lng0=b[0],lat0=b[1],lng1=b[2],lat1=b[3])
def sha256(data): return hashlib.sha256(data).hexdigest()
def load_json(p):
 with Path(p).open('r',encoding='utf-8') as f: return json.load(f)
def write_bytes(p,data):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);
 import random
 tmp=p.with_name(p.name+'.tmp.%d.%d'%(os.getpid(),random.randrange(1000000000)))
 with tmp.open('wb') as f: f.write(data);f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)
def write_json(p,v):
 write_bytes(p,(json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def own(p): return Path(p).relative_to(PROJECT_ROOT).as_posix()
def session(): 
 s=requests.Session();s.headers.update({'User-Agent':UA,'Accept-Encoding':'gzip, deflate'});return s
