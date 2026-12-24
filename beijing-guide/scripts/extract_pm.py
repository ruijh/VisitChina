# -*- coding: utf-8 -*-
"""Extract only Beijing z10 from official OpenFreeMap PMTiles, standard varint directory."""
import struct,json,hashlib,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
import requests
ROOT=Path(__file__).resolve().parents[1];G=ROOT/'data'/'geo'
URL='https://btrfs.openfreemap.com/areas/planet/20261220_080001_pt/tiles.pmtiles'
H=(G/'ofm-header.bin').read_bytes()
if H[:7]!=b'PMTiles':raise RuntimeError('not PMTiles')
def var(buf,p):
 v=0;s=0
 while True:
  b=buf[p];p+=1;v|=(b&127)<<s
  if b<128:return v,p
  s+=7
  if s>70:raise ValueError('varint')
v=[]
for i in range(15):x,p=var(H,8+i*0) if False else (0,0)
root,ln,meta,jn,leaf,ll,tf,tc,addr,minz,maxz,minlon,minlat,maxlat,center,clat,czoom,extra,other=struct.unpack_from('<QQQQQQQBBBBBQQQBBBB',H,32)
print('PM header',root,ln,meta,jn,leaf,ll,tf,tc,addr,flush=True)
S=requests.Session();S.headers['User-Agent']='BeijingOfflineMap/1.0; unique offline export'
def ranged(a,b):
 r=S.get(URL,headers={'Range':'bytes='+str(a)+'-'+str(b),'Accept-Encoding':'identity'},timeout=90)
 if r.status_code!=206 or len(r.content)!=b-a+1:raise RuntimeError('bad range '+str((r.status_code,len(r.content),a,b)))
 return r.content
rootbuf=ranged(root,root+ln-1)
(G/'ofm-root-directory.bin').write_bytes(rootbuf)
(G/'ofm-provenance.json').write_text(json.dumps({'pmurl':URL,'header_bytes':len(H),'root_offset':root,'root_bytes':ln,'sha256':hashlib.sha256(H).hexdigest()},indent=2))
def entries(buf):
 out=[];n,p=var(buf,0)
 for i in range(n):tid,p=var(buf,p);out.append([tid,0,0,0])
 rid=p
 for i in range(n):r,p=var(buf,rid+i);out[i][1]=r
 for i in range(n):ll,p=var(buf,p);out[i][2]=ll
 for i in range(1,n):sh,p=var(buf,p);out[i][3]=out[i-1][3]+1+sh if sh==0 else sh
 return out
def leaf_num(z,x,y):
 base=0
 for t in range(z):base+=(1<<t)*(1<<t)
 dx=dy=0
 for t in range(z):
  bit=z-1-t;hx=(x>>bit)&1;hy=(y>>bit)&1
  quad=2*hx+hy;dx=2*hx+(quad in (1,2));dy=2*hy+(quad in (2,3))
 return base+sum(((dx>>(2*(z-1-i)))&3)*4**i for i in range(z))
def dir_get(z,x,y,ebuf):
 e=entries(ebuf);tid=leaf_num(z,x,y);choice=None
 for row in e:
  if row[0]<=tid:choice=row
  if row[0]>tid:break
 if choice is None:return None
 tid,offset,length,offsetIn=choice
 return (offset,length,offsetIn)
def lookup(z,x,y):
 rec=dir_get(z,x,y,rootbuf)
 if not rec:return None
 if rec[0]==0:return None,'entry0'
 if rec[0]==1:
  buf=ranged(leaf+rec[1],leaf+rec[1]+rec[2]-1)
  r=dir_get(z,x,y,buf)
  return tuple(buf[r[1]:r[1]+r[2]]) if r else (None,'no_leaf_entry'),'leaf'
 end=rec[0]+rec[2];return rootbuf[rec[0]+ln:rec[0]+ln+rec[2]],'root'
B=json.loads((ROOT/'data'/'region.json').read_text(encoding='utf-8'))['bbox']
import math
def xy(lat,lon):
 z=10;return ((lon+180)/360*2**z,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*2**z)
a=xy(B[3],B[0]);b=xy(B[1],B[2]);rows=[]
for x in range(math.floor(a[0]),math.floor(b[0])+1):
 for y in range(math.floor(a[1]),math.floor(b[1])+1):rows.append((10,x,y))
out=[];cnt=0
for z,x,y in rows:
 try:
  buf,kind=lookup(z,x,y)
  if not buf:raise RuntimeError(kind)
  p=G/'raw'/'ofm'/str(z)/str(x)/(str(y)+'.ntile');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'PMTILES'+buf)
  u='pm://'+str(z)+'/'+str(x)+'/'+str(y)
  out.append({'z':z,'x':x,'y':y,'url':URL,'pm_entry':u,'file':str(p.relative_to(ROOT)).replace(chr(92),'/'),'bytes':len(buf),'sha256':hashlib.sha256(buf).hexdigest(),'format':'gzip pbf from PMTiles','p_bytes':len(buf)})
  print(cnt,'DECODED-BYTES',len(buf),kind,flush=True)
 except Exception as e:out.append({'z':z,'x':x,'y':y,'error':str(e)});print(cnt,e,flush=True)
 cnt+=1
doc={'zoom':10,'x0':min(r[1] for r in rows),'x1':max(r[1] for r in rows),'y0':min(r[2] for r in rows),'y1':max(r[2] for r in rows),'bbox':B,'source':'OpenFreeMap PMTiles version 20261220_080001_pt / OSM','complete':all('error' not in r for r in out),'tiles':out}
(G/'ofm-pmtiles-index.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf-8')
if not doc['complete']:raise SystemExit(2)
for r in out:
 (G/'raw'/'ofm'/str(r['z'])/str(r['x'])/(str(r['y'])+'.mvt')).write_bytes((G/'raw'/'ofm'/str(r['z'])/str(r['x'])/(str(r['y'])+'.qbuf')).read_bytes() if False else b'')
print('requires proper tile implementation; see error: must decompress PMTiles load')
