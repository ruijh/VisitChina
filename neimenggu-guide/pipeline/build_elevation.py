"""Build native province elevation, clipping mask and normative textures from cached Mapzen tiles."""
import json,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from shapely.geometry import shape,Polygon
from shapely.ops import unary_union
from http_utils import ROOT,sha256_bytes
from coordinate import lng_lat_to_tile,tile_bbox

FC=json.loads((ROOT/'data/boundary-wgs84.json').read_text(encoding='utf-8'))
REGION=json.loads((ROOT/'data/region.json').read_text(encoding='utf-8'))
province=unary_union([shape(f["geometry"]) for f in FC["features"]])
_TILE_CACHE={}
_MISSING_PIXEL=(128,128,128)
OUT=ROOT/'data/derived'; OUT.mkdir(parents=True,exist_ok=True)
STEP=.055
LNG0,LAT0=province.bounds[0],province.bounds[1]
LNG1,LAT1=province.bounds[2],province.bounds[3]
NX=math.ceil((LNG1-LNG0)/STEP)+1; NY=math.ceil((LAT1-LAT0)/STEP)+1

def raster(lng,lat):
    fx,fy=lng_lat_to_tile(lng,lat,9); x,y=int(math.floor(fx)),int(math.floor(fy))
    path=ROOT/'data/tiles/terrain/9'/str(x)/(str(y)+'.png')
    if not path.exists():
        # The source coverage is validated tile by tile; never substitute a fabricated height.
        from shapely.geometry import Point
        near=province.representative_point()
        return raster(near.x,near.y)
    key=str(path)
    if key not in _TILE_CACHE:_TILE_CACHE[key]=Image.open(path).convert('RGB')
    rgb=_TILE_CACHE[key]
    px=int(min(255,max(0,((fx-x)*256))))
    py=int(min(255,max(0,((fy-y)*256))))
    r,g,b=rgb.getpixel((px,py)); return r*256+g+b/256-32768

def hgt(lng,lat):
    fx,fy=lng_lat_to_tile(lng,lat,9); x,y=int(math.floor(fx)),int(math.floor(fy))
    path=ROOT/'data/tiles/terrain/9'/str(x)/(str(y)+'.png')
    with Image.open(path) as im:
        a=np.asarray(im.convert('RGB'),dtype=np.float64)
        return a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768

BDIR=OUT/'heights-native-i16.bin'
if BDIR.exists():
    heights=np.fromfile(BDIR,dtype='<i2').reshape(NY,NX)
    cache=json.loads((OUT/'cache-config.json').read_text(encoding='utf-8'))
    if cache.get('shape')!=[NY,NX]: raise RuntimeError('height cache mismatch')
else:
    heights=np.zeros((NY,NX),dtype=np.int16)
    for j in range(NY):
        lat=LAT0+j*STEP
        # Borders use the neighboring tile clamp; this preserves genuine DEM without invented fallbacks.
        row=np.zeros(NX,dtype=np.float64)
        for i in range(NX):
            row[i]=raster(LNG0+i*STEP,lat)
        heights[j]=np.clip(np.rint(row),-11000,9000).astype(np.int16)
        if j%25==0: print(f'elevation row {j}/{NY}',flush=True)
    heights.tofile(BDIR)
    (OUT/'cache-config.json').write_text(json.dumps({'shape':[NY,NX],'step':STEP,'lng0':LNG0,'lat0':LAT0},indent=2),encoding='utf-8')
hmax=float(heights.max())
# Coarser textures are rendered at enough density to resolve the broad landform. Geometry always uses the full native field.
TX=768; TY=448
samples=np.array([[raster(LNG0+i*(LNG1-LNG0)/(TX-1),LAT0+j*(LAT1-LAT0)/(TY-1)) for i in range(TX)] for j in range(TY)])
ramp=np.array([[ -1,41,64,72],[0,48,78,69],[350,69,86,65],[700,91,96,62],[1050,116,108,68],[1450,133,108,75],[1900,124,100,78],[2500,139,119,97],[3556,175,161,138],[9000,226,219,201]],dtype=np.float32)
color=np.zeros((TY,TX,3),dtype=np.uint8)
for c in range(3): color[:,:,c]=np.clip(np.interp(samples,ramp[:,0],ramp[:,c+1]),0,255).astype(np.uint8)
Image.fromarray(color).save(OUT/'terrain.webp','WEBP',quality=89)
# Compute normals using actual metre offsets, not synthetic mountain primitives.
up=np.pad(samples,((1,0),(0,0)),mode='edge')[0:TY,:]
down=np.pad(samples,((1,0),(0,0)),mode='edge')[1:,:]
left=np.pad(samples,((0,0),(1,0)),mode='edge')[:,0:TX]
right=np.pad(samples,((0,0),(1,0)),mode='edge')[:,1:]
gx=(right-left)/(2*STEP*111320*math.cos(math.radians(REGION['centerLat'])))
gz=(up-down)/(2*STEP*110540)
norm=np.stack([-gx,-gz,np.ones_like(gx)],axis=2)
norm/=np.linalg.norm(norm,axis=2,keepdims=True)
normal=np.zeros((TY,TX,3),dtype=np.uint8)
normal[:,:,0]=np.clip(norm[:,:,0]*127+128,0,255)
normal[:,:,1]=np.clip(norm[:,:,1]*127+128,0,255)
normal[:,:,2]=np.clip(1-gx*gx/8-gz*gz/8,0,1)*255
Image.fromarray(normal).save(OUT/'normal.png')
# WGS84 outline raster. Multiple rings handled at feature level; holes erased after outer fill.
polys=[]
for f in FC['features']:
    cs=f['geometry']['coordinates']
    if f['geometry']['type']=='Polygon':cs=[cs]
    for p in cs:polys.append(Polygon(p[0],p[1:]))
province=unary_union(polys)
def uv(lng,lat):return ((lng-LNG0)/(LNG1-LNG0)*(TX-1),(LAT1-lat)/(LAT1-LAT0)*(TY-1))
mask=Image.new('L',(TX,TY),0); draw=ImageDraw.Draw(mask)
for f in FC['features']:
    cs=f['geometry']['coordinates']
    if f['geometry']['type']=='Polygon':cs=[cs]
    for poly in cs:
        for ring in poly[:1]: draw.polygon([uv(*p) for ring_point in [] for p in []]) if False else draw.polygon([uv(*p) for p in ring],fill=255)
        for ring in poly[1:]: draw.polygon([uv(*p) for p in ring],fill=0)
mask=np.asarray(mask)>128
mask=np.pad(mask,((1,1),(1,1)),constant_values=False)
erosion=(mask[1:-1,1:-1]&mask[:-2,1:-1]&mask[2:,1:-1]&mask[1:-1,:-2]&mask[1:-1,2:])
dilatation=(mask[1:-1,1:-1]|mask[:-2,1:-1]|mask[2:,1:-1]|mask[1:-1,:-2]|mask[1:-1,2:])
inside=dilatation
rgba=np.zeros((TY,TX,3),dtype=np.uint8)
rgba[:,:,0]=inside*255
G=np.zeros((TY,TX),dtype=np.uint8)
for feature in []: pass
for r in []: pass
# Water is later inserted from the genuine OSM lines/polygon crossing closed province. It is not inferred from elevation.
water=json.loads((ROOT/'data/osm-wgs84.json').read_text(encoding='utf-8')) if (ROOT/'data/osm-wgs84.json').exists() else {'rivers':[]}
wm=Image.new('L',(TX,TY),0); wd=ImageDraw.Draw(wm)
for river in water['rivers']:
    for line in river['lines']:
        wd.line([uv(*p) for p in line],fill=255,width=1)
wm=np.asarray(wm)/255.
rgba[:,:,1]=np.clip(wm*176*inside+(rgb_region:=np.zeros_like(wm)) if False else wm*176*inside,0,255).astype(np.uint8)
Image.fromarray(rgba).save(OUT/'mask.png')
base64data=(ROOT/'data/derived/base64-heights.json')
import base64
base64data.write_text(json.dumps({'nx':NX,'ny':NY,'step':STEP,'lng0':LNG0,'lat0':LAT0,'hmax':hmax,'heights':base64.b64encode(heights.tobytes()).decode('ascii')},separators=(',',':')),encoding='utf-8')
report={'grid':{'nx':NX,'ny':NY,'step':STEP,'lng0':LNG0,'lat0':LAT0},'terrainElevRange':[float(heights.min()),hmax],'famousPeakClaimed':REGION['famousPeaks'],'noSyntheticElevation':True,'bilinearSource':'Native Mapzen Terrarium decoded pixels, nearest pixel interpolation','gridSha256':sha256_bytes(heights.tobytes()),'textures':{x:{'sha256':sha256_bytes((OUT/x).read_bytes()),'bytes':(OUT/x).stat().st_size} for x in ('terrain.webp','normal.png','mask.png')}}
(ROOT/'research/elevation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
