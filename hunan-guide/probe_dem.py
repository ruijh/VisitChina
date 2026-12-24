# -*- coding: utf-8 -*-
from pathlib import Path
import json,math
import numpy as np
from PIL import Image
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
from scipy import ndimage
root=Path(r'E:/3D地图/hunan-guide')
def tlat(x,y):
 r=-100+2*x+3*y+.2*y*y+.1*x*y+.2*math.sqrt(abs(x))
 r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3
 r+=(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3
 r+=(160*math.sin(y/12*math.pi)+320*math.sin(y*math.pi/30))*2/3
 return r
def tlon(x,y):
 r=300+x+2*y+.1*x*x+.1*x*y+.1*math.sqrt(abs(x))
 r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3
 r+=(20*math.sin(x*math.pi)+40*math.sin(x/3*math.pi))*2/3
 r+=(150*math.sin(x/12*math.pi)+300*math.sin(x/30*math.pi))*2/3
 return r
def wgs2gcj(lon,lat):
 a,ee=6378245,.00669342162296594323;dlat,dlon=tlat(lon-105,lat-35),tlon(lon-105,lat-35);rl=math.radians(lat);m=1-ee*math.sin(rl)**2;s=math.sqrt(m)
 dlat=(dlat*180)/((a*(1-ee))/(m*s)*math.pi);dlon=(dlon*180)/(a/s*math.cos(rl)*math.pi)
 return lon+dlon,lat+dlat
def gcj2wgs(lon,lat):
 wl,wa=lon,lat
 for _ in range(6):
  gl,ga=wgs2gcj(wl,wa);wl+=lon-gl;wa+=lat-ga
 return wl,wa
def convert(p):return gcj2wgs(*p)
doc=json.loads((root/'data'/'geo'/'hunan_outline.json').read_text(encoding='utf-8'))
coords=doc['features'][0]['geometry']['coordinates']
polys=[Polygon([convert(q) for q in p[0]],[[convert(q) for q in ring] for ring in p[1:]]) for p in (coords if doc['features'][0]['geometry']['type']=='MultiPolygon' else [coords])]
province=unary_union(polys)
print('provinceWGS bounds',province.bounds)
meta=json.loads((root/'data'/'dem'/'tiles.json').read_text(encoding='utf-8'))
w=(meta['x1']-meta['x0']+1)*256;h=(meta['y1']-meta['y0']+1)*256
mosaic=np.zeros((h,w),np.float32)
for t in meta['tiles']:
 a=np.array(Image.open(root/'data'/'dem'/t['file']).convert('RGB'),dtype=np.float32)
 a=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
 ys=(t['y']-meta['y0'])*256;xs=(t['x']-meta['x0'])*256
 mosaic[ys:ys+256,xs:xs+256]=a
 if a.min()<-1000 or a.max()>3000:print('DEM tile extreme',t['file'],a.min(),a.max())
n=2**meta['zoom'];lng=np.linspace(108.7,114.3,1121);lat=np.linspace(30.2,24.5,1141)
gx=(lng+180)/360*n*256-meta['x0']*256
rl=np.radians(lat);gy=(1-np.log(np.tan(rl)+1/np.cos(rl))/np.pi)/2*n*256-meta['y0']*256
grid=np.array([np.repeat(gy[:,None],len(gx),1),np.repeat(gx[None,:],len(gy),0)])
heights=ndimage.map_coordinates(mosaic,grid,order=1,mode='nearest')
from shapely import contains_xy
inside=contains_xy(province,*np.meshgrid(lng,lat))
vals=heights[inside]
print('province DEM samples',vals.size,'min/max/mean',float(vals.min()),float(vals.max()),float(vals.mean()))
for name,lng0,lat0 in [('Hupingshan',110.797806,30.11484),('Lingfeng',114.036884,26.313574),('Zhurong',112.689686,27.297198),('Changsha',112.971725,28.20012),('Dongting',112.7,29.25)]:
 px=(lng0+180)/360*n*256-meta['x0']*256
 rr=math.radians(lat0);py=(1-math.log(math.tan(rr)+1/math.cos(rr))/np.pi)/2*n*256-meta['y0']*256
 print('DEM',name,round(float(ndimage.map_coordinates(mosaic,np.array([[py],[px]]),order=1,mode='nearest')[0]),2))
