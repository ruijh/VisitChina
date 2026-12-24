# -*- coding: utf-8 -*-
"""Build this Tianjin project's real DEM and independently researched inputs only."""
import base64,hashlib,json,math,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage
from shapely.geometry import Polygon,MultiPolygon
from shapely.geometry import mapping,shape
from shapely.ops import transform,unary_union
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data';OUT=ROOT/'build';OUT.mkdir(exist_ok=True)
region=json.loads((D/'region.json').read_text(encoding='utf-8'))
master=json.loads((D/'attractions.json').read_text(encoding='utf-8'))
cx={x['id']:x for x in json.loads((ROOT/'research/coords.json').read_text(encoding='utf-8'))['items']}
fx={x['id']:x for x in json.loads((ROOT/'research/facts.json').read_text(encoding='utf-8'))['items']}
B=[*region['bbox']];BB=dict(lng0=B[0],lat0=B[1],lng1=B[2],lat1=B[3]);W=H=1536;NW,NH=1280,1024;STEP=1/60;RELIEF=10.5

def convert(x,y):
 x,y=float(x),float(y)
 def tl(x,y):
  r=-100+2*x+3*y+.2*y*y+.1*x*y+.2*math.sqrt(abs(x))
  r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3
  r+=(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3
  r+=(160*math.sin(y/12*math.pi)+320*math.sin(y/30*math.pi))*2/3
  u=300+x+2*y+.1*x*x+.1*x*y+.1*math.sqrt(abs(x))
  u+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3
  u+=(20*math.sin(x*math.pi)+40*math.sin(x/3*math.pi))*2/3
  u+=(150*math.sin(x/12*math.pi)+300*math.sin(x/30*math.pi))*2/3
  return r,u
 for _ in range(5):
  p,q=tl(x-105,y-35);a=6378245.0;ee=.00669342162296594323;r=math.radians(y);m=1-ee*math.sin(r)**2
  x-=(q*180)/(a*(1-ee)/(m*math.sqrt(m))*math.pi);y-=(p*180)/(a/math.sqrt(m)*math.cos(r)*math.pi)
 return x,y
convmapping=lambda g:mapping(transform(lambda x,y,z=None:convert(x,y),shape(g)))
rawProv=json.loads((D/'boundary/original/120000.gcj02.json').read_text(encoding='utf-8'))
rawDist=json.loads((D/'boundary/original/120000_full.gcj02.json').read_text(encoding='utf-8'))
assert rawDist['features'][0]['properties']['parent']['adcode']==120000
provinceGeom=convmapping(rawProv['features'][0]['geometry'])
districts=[{'name':f['properties']['name'],'adcode':f['properties']['adcode'],'geom':convmapping(f['geometry']),'center':convert(*f['properties']['center'])} for f in rawDist['features']]
(D/'boundary/normalized-wgs84.json').write_text(json.dumps({'province':'天津市','adcode':120000,'outputDatum':'WGS84','sourceDatum':'GCJ-02','province':provinceGeom,'districts':{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':d['name'],'adcode':d['adcode']},'geometry':d['geom']} for d in districts]}},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
prov=shape(provinceGeom).buffer(0)
def geoms(g): return list(shape(g).geoms) if isinstance(g,dict) and hasattr(shape(g),'geoms') else ([shape(g)] if isinstance(g,dict) else (list(g.geoms) if hasattr(g,'geoms') else [g]))
def rings(g): return [r for p in geoms(g) for r in [p.exterior,*p.interiors]]
def drawPolygon(d,g,w,h,val):
 for p in geoms(g):
  points = [((x-BB['lng0'])/(BB['lng1']-BB['lng0'])*w,(BB['lat1']-y)/(BB['lat1']-BB['lat0'])*h) for x,y,*_ in p.exterior.coords]
  d.polygon(points,fill=val)
  for q in p.interiors:
   d.polygon([((x-BB['lng0'])/(BB['lng1']-BB['lng0'])*w,(BB['lat1']-y)/(BB['lat1']-BB['lat0'])*h) for x,y,*_ in q.coords],fill=0)
def simplify(lr,tol=.00025):
 # Use Shapely on every original ring: a closed LinearRing is not a line whose
 # endpoints can be collapsed into two identical points.
 q=lr.simplify(tol,preserve_topology=True)
 assert q.is_ring and len(q.coords)>=4 and Polygon(lr).area>1e-10, 'Degenerate boundary ring rejected'
 return [[round(float(x),7),round(float(y),7)] for x,y in q.coords]
assert len(districts)==16
assert all(not shape(d['geom']).is_empty and shape(d['geom']).is_valid and shape(d['geom']).area>0 for d in districts)
assert unary_union([shape(d['geom']) for d in districts]).symmetric_difference(prov).area<.002
print('boundary',len(districts),'areas',prov.area,flush=True)
# Verified real byte inputs (individual tile SHA is re-evaluated here).
meta=json.loads((D/'dem/tiles.json').read_text(encoding='utf-8'));assert len(meta['tiles'])==16 and all(t['valid'] for t in meta['tiles'])
x0=meta['tileRange']['x0'];x1=meta['tileRange']['x1'];y0=meta['tileRange']['y0'];y1=meta['tileRange']['y1']
mosaic=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),np.float32)
for t in meta['tiles']:
 raw=ROOT/t['file'];assert hashlib.sha256(raw.read_bytes()).hexdigest()==t['sha256']
 with Image.open(raw) as im:
  im.load();assert im.format=='PNG' and im.size==(256,256);pix=np.asarray(im.convert('RGB'),np.float32)
 mosaic[256*(t['y']-y0):256*(t['y']-y0+1),256*(t['x']-x0):256*(t['x']-x0+1)]=pix[...,0]*256+pix[...,1]+pix[...,2]/256-32768

def sample(lngs,lats):
 n=512
 xx=(np.asarray(lngs)+180)/360*n*256-x0*256
 latr=np.radians(np.asarray(lats));yy=(1-np.log(np.tan(latr)+1/np.cos(latr))/np.pi)/2*n*256-y0*256
 c=np.array([np.repeat(yy[:,None],len(lngs),axis=1),np.repeat(xx[None,:],len(lats),axis=0)])
 return ndimage.map_coordinates(mosaic,c,order=1,mode='nearest')
lngs=B[0]+(np.arange(W)+.5)*(B[2]-B[0])/W;lats=B[3]-(np.arange(H)+.5)*(B[3]-B[1])/H
heights=np.maximum(0,sample(lngs,lats))
gx=np.arange(B[0],B[2]+1e-8,STEP);gy=np.arange(B[1],B[3]+1e-8,STEP)
xx=(gx-B[0])/(B[2]-B[0])*W-.5;yy=(B[3]-gy)/(B[3]-B[1])*H-.5
cc=np.array([np.repeat(yy[:,None],len(xx),axis=1),np.repeat(xx[None,:],len(gy),axis=0)])
grid=np.maximum(0,ndimage.gaussian_filter(ndimage.map_coordinates(heights,cc,order=1,mode='nearest'),.7))
hmax=float(grid.max());assert hmax>700
mask=Image.new('L',(W,H));pm=ImageDraw.Draw(mask);drawPolygon(pm,prov,W,H,255)
mask=np.asarray(mask);masks=np.zeros((H,W,3),np.uint8);masks[...,0]=mask
ramp=np.array([[0,30,85,93],[25,40,115,106],[150,60,142,111],[400,102,153,103],[750,173,159,109],[1078,229,204,159],[1418,246,224,190]])
rgb=np.zeros((H,W,3))
for i in range(3):rgb[...,i]=np.interp(heights,ramp[:,0],ramp[:,i+1])
regions=Image.new('L',(W,H));regions_=ImageDraw.Draw(regions)
for i,d in enumerate(districts): drawPolygon(regions_,d['geom'],W,H,i+1)
mult=np.ones((17,3));rng=np.random.default_rng(120000)
for i in range(1,17):mult[i]=1+rng.uniform(-.04,.04,3)
rgb=np.clip(rgb*mult[np.asarray(regions)],0,255).astype('uint8')
Image.fromarray(rgb).save(OUT/'terrain.jpg',quality=90,optimize=True);Image.fromarray(masks).save(OUT/'mask.png',optimize=True)
# Actual normal XY gradients in screen projection and blue channel soft hill shade.
small=ndimage.gaussian_filter(np.asarray(Image.fromarray(heights,'F').resize((NW,NH),Image.BILINEAR)),1)
cos=math.cos(math.radians(region['centerLat']));scale=16;ux=(B[2]-B[0])*cos*scale/NW;uz=(B[3]-B[1])*scale/NH
sx=np.gradient(small,axis=1)*(RELIEF/hmax)/ux;sz=np.gradient(small,axis=0)*(RELIEF/hmax)/uz;norm=np.sqrt(sx*sx+sz*sz+1)
bx=np.gradient(ndimage.gaussian_filter(small,8),axis=1);bz=np.gradient(ndimage.gaussian_filter(small,8),axis=0)
normal=np.zeros((NH,NW,3),np.uint8);normal[...,0]=np.clip((-sx/norm*.5+.5)*255,0,255);normal[...,1]=np.clip((-sz/norm*.5+.5)*255,0,255);normal[...,2]=np.clip((.86+(-bx*.7-bz*.2)/15-.7)/.4*255,0,255)
Image.fromarray(normal).save(OUT/'normal.jpg',quality=94,subsampling=0)
print('height',hmax,'textures ready',flush=True)
# Sources were decoded by fetcher; this build independently decodes each JPEG again.
selected={x['id']:x for x in json.loads((ROOT/'photos/selected.json').read_text(encoding='utf-8'))['items']}
stations=[]
for a in master['attractions']:
 c=cx[a['id']];f=fx[a['id']];ph=selected[a['id']]
 assert ph['checked'] and ph['file'].startswith('photos/candidates/'+a['id'])
 raw=(ROOT/ph['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==ph['sha256']
 with Image.open(io.BytesIO(raw)) as im:pass
 with Image.open(ROOT/ph['file']) as im:
  im.load();im=im.convert('RGB')
  if im.width/im.height>2:
   w=int(im.height*1.6);im=im.crop(((im.width-w)//2,0,(im.width+w)//2,im.height))
  im.thumbnail((800,960),Image.Resampling.LANCZOS)
  dest=OUT/'photos'/(a['id']+'.jpg');dest.parent.mkdir(exist_ok=True);im.save(dest,quality=80,optimize=True)
 photo={k:ph.get(k,'') for k in ['page','artist','license','desc','note']};photo.update(file='photos/'+a['id']+'.jpg',w=im.width,h=im.height)
 prac=f['practical']
 if 'hours' not in prac:prac['hours']=prac.get('transport') or '见各站来源的开放安排；地图本身不替代现场查询。'
 prac['booking']='出行前请查询来源页面当日开放/预约安排；资料核验≠授权保证。'
 prac['bestSeason']='室外宜避开冰雪/极端天气，开放以现场公告为准；室内场馆查官方时段。'
 attractions={'id':a['id'],'name':a['name'],'city':a['city'],'tier':a['tier'],'county':'','lng':c['lng'],'lat':c['lat'],'coordSource':c['source'],'coordNotes':c['notes'],'coordAccuracy':c['notes'],'level':'天津：'+c['kind'],'summary':f['summary'],'highlights':f['highlights'],'tips':f['tips'],'changeNotes':f.get('changeNotes',[]),'sources':f['sources'],'photo':photo,'practical':prac,'booking':prac['booking']}
 stations.append(attractions)
ofm=json.loads((D/'ofm/tiles.json').read_text(encoding='utf-8'));assert ofm['decodedCount']==0 and not ofm['complete']
liveOfm=json.loads((D/'ofm/version-tiles.json').read_text(encoding='utf-8'));assert liveOfm['decodedCount']==42 and liveOfm['complete']
derived=json.loads((D/'ofm/derived.json').read_text(encoding='utf-8'));assert liveOfm['sha256'] if 'sha256' in liveOfm else derived['decoded']
cities=[{'name':d['name'],'lng':round(d['center'][0],6),'lat':round(d['center'][1],6),'level':1,'note':'DataV政府驻地point转换WGS84，不是手猜城市点'} for d in districts]
data={'province':'天津市','adcode':120000,'bbox':BB,'grid':{'nx':len(gx),'ny':len(gy),'step':STEP,'lng0':B[0],'lat0':B[1],'hmax':hmax,'heights':base64.b64encode(grid.astype(np.int16).tobytes()).decode()},'relief':RELIEF,'provinceName':'天津市','province':[simplify(r) for r in rings(provinceGeom)],'prefectures':[{'name':d['name'],'adcode':d['adcode'],'geometry':d['geom'],'rings':[simplify(r,.001) for r in rings(d['geom'])]} for d in districts],'rivers':derived['rivers'],'riverLabels':[{'text':p['name'],'lng':p['lng'],'lat':p['lat'],'a':[p['lng'],p['lat']],'b':[p.get('bx',p['lng']),p.get('bz',p['lat'])],'tier':p['tier'],'cls':p['cls'],'rank':p.get('rank',10)} for p in derived['labels'] if p['cls']=='river'],'lakes':[p for p in derived['labels'] if p['cls'] in ['lake','reservoir']],'peaks':[p for p in derived['labels'] if p['osmElementType']=='mountain_peak'],'osmPlaces':[p for p in derived['labels'] if p['cls'] not in ['river','lake','reservoir'] and p['osmElementType']!='mountain_peak'],'cities':cities,'attractions':stations,'order':master['order'],'tiers':master['tiers'],'geographySources':{'dem':meta,'ofm':liveOfm,'failedOFMAttempt':ofm,'ofmDerived':{k:derived[k] for k in ['source','releaseTileTemplate','retrievedAt','attribution','licenseURL','counts','clipping']}},'credits':{'boundary':'高德 DataV.GeoAtlas GCJ-02，原始文件保留并转换WGS84','dem':'Mapzen Terrarium z9，本项目独立16张下载并逐张确解码','water':'OpenFreeMap / OpenMapTiles / OpenStreetMap contributors (ODbL)。旧固定路径42次0字节记录保留；版本release 42块实际下载解码并裁剪，来源 https://www.openstreetmap.org/copyright','coordinates':'WGS84百科/Commons对应溯源；GCJ-02逐点转换','photo':'真实图中已来源画面/元数据复核；checked无商业授权含义，未确认许可明示'}}
(OUT/'data.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
im=Image.fromarray(rgb);dr=ImageDraw.Draw(im)
for di in districts:
 for ring in rings(di['geom']):
  dr.line([((x-B[0])/(B[2]-B[0])*W,(B[3]-y)/(B[3]-B[1])*H) for x,y,*_ in ring.coords],fill=(230,240,255),width=2)
for ring in rings(provinceGeom):
 dr.line([((x-B[0])/(B[2]-B[0])*W,(B[3]-y)/(B[3]-B[1])*H) for x,y,*_ in ring.coords],fill='white',width=7)
for a in stations:
 x=(a['lng']-B[0])/(B[2]-B[0])*W;y=(B[3]-a['lat'])/(B[3]-B[1])*H;dr.ellipse((x-10,y-10,x+10,y+10),outline='yellow',width=3)
im.resize((850,850)).save(OUT/'preview_basemap.jpg',quality=90)
for file in ['data.json','terrain.jpg','normal.jpg','mask.png']:
 assert (OUT/file).is_file() and (OUT/file).stat().st_size>1000
print('SUCCESS',len(stations),'stations; 16 DEM; 16 districts; OpenFreeMap valid',liveOfm['decodedCount'],flush=True)
