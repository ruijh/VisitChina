# -*- coding: utf-8 -*-
"""Build Guangdong-only terrain (real z10 Terrarium DEM, masked by DataV WGS84 outline) and display textures."""
import json, math, hashlib, datetime
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, gaussian_filter

ROOT=Path(__file__).resolve().parents[1]; T=ROOT/'data/terrain'; TEX=ROOT/'data/tex'; TEX.mkdir(exist_ok=True)
BBOX=[109.45,20.0,117.40,25.72]; LAT_C=22.86; S=11.2; COSL=math.cos(math.radians(LAT_C)); KE_LEV=5.2; LAND=0.22; SEA=-0.5
W=2048; H=int(round(W*((BBOX[3]-BBOX[1])*S)/((BBOX[2]-BBOX[0])*COSL*S)))
man=json.loads((T/'tiles-manifest.json').read_text(encoding='utf-8'))
z10=[t for t in man['tiles'] if t['z']==10]; z9=[t for t in man['tiles'] if t['z']==9]
x0=min(t['x'] for t in z10); x1=max(t['x'] for t in z10); y0=min(t['y'] for t in z10); y1=max(t['y'] for t in z10)
mosaic=np.full(((y1-y0+1)*256,(x1-x0+1)*256),4096.0,dtype=np.float32)
for t in z10:
    im=np.asarray(Image.open(ROOT/t['file']).convert('RGB')).astype(np.float32)
    e=im[...,0]*256.0+im[...,1]+im[...,2]/256.0-32768.0
    yy=(t['y']-y0)*256; xx=(t['x']-x0)*256
    mosaic[yy:yy+256,xx:xx+256]=e
print('mosaic',mosaic.shape,'range',float(mosaic.min()),float(mosaic.max()),flush=True)

# Generate equirectangular lon/lat grid and bilinear-sample the real z10 mercator mosaic.
lons=np.linspace(BBOX[0],BBOX[2],W,dtype=np.float64); lats=np.linspace(BBOX[3],BBOX[1],H,dtype=np.float64)
gx=((lons+180.0)/360.0*1024.0*256.0)-x0*256.0
latr=np.radians(lats); gy=((1.0-np.arcsinh(np.tan(latr))/math.pi)/2.0*1024.0*256.0)-y0*256.0
GX,GY=np.meshgrid(gx,gy)
elev=map_coordinates(mosaic,[GY,GX],order=1,mode='nearest').astype(np.float32)
del mosaic
print('sampled',elev.shape,float(elev.min()),float(elev.max()),flush=True)

# Rasterize ONLY Guangdong DataV WGS84 outline as land mask (exteriors white, interiors black).
prov=json.loads((ROOT/'data/geo/wgs84/440000_wgs84.geojson').read_text(encoding='utf-8'))['features'][0]['geometry']
mask_im=Image.new('L',(W,H),0); dr=ImageDraw.Draw(mask_im)
polys=prov['coordinates'] if prov['type']=='MultiPolygon' else [prov['coordinates']]
def to_px(ring): return [((p[0]-BBOX[0])/(BBOX[2]-BBOX[0])*(W-1),(BBOX[3]-p[1])/(BBOX[3]-BBOX[1])*(H-1)) for p in ring]
for poly in polys:
    dr.polygon(to_px(poly[0]),fill=255)
for poly in polys:
    for hole in poly[1:]: dr.polygon(to_px(hole),fill=0)
mask=np.asarray(mask_im)>0
land_px=int(mask.sum()); print('land pixels',land_px,'of',W*H,flush=True)
elev_land=np.where(mask,np.maximum(elev,0.0),0.0).astype(np.float32)
max_e=max(2000.0,float(math.ceil(float(elev_land.max())/50.0)*50.0)); print('max_elev',float(elev_land.max()),'scale',max_e,flush=True)

# height.png: R normalised elevation, G land mask; scene uses seaFloor+(G)*(land-sea)+R*kElev
hn=np.clip(elev_land/max_e,0,1)
himg=np.zeros((H,W,3),dtype=np.uint8); himg[...,0]=np.round(hn*255).astype(np.uint8); himg[...,1]=np.where(mask,255,0).astype(np.uint8)
Image.fromarray(himg,'RGB').save(TEX/'height.png',optimize=True)

# Color texture: hypsometric + subtle vegetation variation for Guangdong land; dark sea floor outside.
stops=np.array([0.0,0.06,0.14,0.28,0.45,0.65,0.85,1.0]); cols=np.array([[74,126,84],[98,146,86],[82,128,74],[102,126,78],[132,124,86],[154,136,104],[186,172,146],[212,204,184]],dtype=np.float64)
t=hn.copy(); col=np.zeros((H,W,3),dtype=np.float64)
for c in range(3): col[...,c]=np.interp(t,stops,cols[:,c])
# gentle large-scale tonal variation and coastal lightening (derived from DEM only)
low=gaussian_filter(elev_land,sigma=22); variation=(low-np.mean(low[mask]))/(np.std(low[mask])+1e-6)
col*= (1.0+0.035*np.clip(variation,-1.5,1.5))[...,None]
sea_col=np.zeros((H,W,3),dtype=np.float64); depth=np.clip((-elev)/6000.0,0,1)  # real bathymetry tint outside province
sea_col[...,0]=8+8*(1-depth); sea_col[...,1]=24+30*(1-depth); sea_col[...,2]=42+42*(1-depth)
# soft 1px coastal blend
from scipy.ndimage import binary_dilation
near=binary_dilation(mask,iterations=1)
col_full=np.where(mask[...,None],col,np.where(near[...,None],col,sea_col))
Image.fromarray(np.clip(col_full,0,255).astype(np.uint8),'RGB').save(TEX/'color.jpg',quality=90,subsampling=0)

# Normal map: slope of the real DEM in world units; B = broad relief light modulation.
dhdx=np.gradient(elev_land*KE_LEV/max_e,axis=1)/ ((BBOX[2]-BBOX[0])*COSL*S/W)
dhdz=np.gradient(elev_land*KE_LEV/max_e,axis=0)/ ((BBOX[3]-BBOX[1])*S/H)
nx=-dhdx; nz=-dhdz; ny=np.ones_like(nx); ln=np.sqrt(nx*nx+ny*ny+nz*nz); nx/=ln; nz/=ln
# broad shade using a blurred elevation so the normal holds fine detail and B adds breadth
big=gaussian_filter(elev_land,sigma=6); gbx=np.gradient(big,axis=1); gbz=np.gradient(big,axis=0); sh=np.clip(0.5-(gbx*-0.52+gbz*-0.43)*0.006,0,1)
nm=np.zeros((H,W,3),dtype=np.uint8); nm[...,0]=np.round(np.clip(nx*0.5+0.5,0,1)*255).astype(np.uint8); nm[...,1]=np.round(np.clip(nz*0.5+0.5,0,1)*255).astype(np.uint8); nm[...,2]=np.round(np.clip(0.42+0.16*sh,0,1)*255).astype(np.uint8)
Image.fromarray(nm,'RGB').save(TEX/'normal.jpg',quality=92,subsampling=0)

# preview with approximate shading (not used in HTML; for human/visual sanity check only)
shade=(0.55+0.42*np.clip((nx*-0.52+ny*0.74+nz*-0.43)/0.74,0,1.4))*(0.70+0.40*(nm[...,2]/255.0))
prev=np.where(mask[...,None],col*shade[...,None],sea_col); prevIm=Image.fromarray(np.clip(prev,0,255).astype(np.uint8),'RGB'); prevIm.thumbnail((1024,1024)); prevIm.save(ROOT/'research/terrain-preview.png')

# z9 vs z10 cross-check at 6 real points (sample actual z9 PNG separately).
z9map={(t['x'],t['y']):t for t in z9}; checks=[]
def sample_tile(tile,lon,lat,zoom):
    n=2**zoom; fx=(lon+180)/360*n; fy=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
    tx=int(math.floor(fx)); ty=int(math.floor(fy)); arr=np.asarray(Image.open(ROOT/z9map[(tx,ty)]['file']).convert('RGB')).astype(np.float64)
    px=int(np.clip((fx-tx)*256,0,255)); py=int(np.clip((fy-ty)*256,0,255)); c=arr[py,px]; return c[0]*256+c[1]+c[2]/256-32768.0, tx, ty
for nm,lon,lat in [('广州塔',113.31915,23.1092),('丹霞山',113.74611,25.03194),('湖光岩',110.280294,21.146301),('罗浮山',114.01639,23.28361),('南澳岛',117.01667,23.43333),('连州地下河',112.318904,25.003886)]:
    v9,tx,ty=sample_tile(None,lon,lat,9)
    ix=int(round((lon-BBOX[0])/(BBOX[2]-BBOX[0])*(W-1))); iy=int(round((BBOX[3]-lat)/(BBOX[3]-BBOX[1])*(H-1))); v10=float(elev_land[iy,ix])
    checks.append({'name':nm,'lon':lon,'lat':lat,'z10SampledMeters':round(v10,1),'z9Tile':f'9/{tx}/{ty}','z9NearestPixelMeters':round(v9,1),'differenceMeters':round(v10-v9,1)})
dem=elev_land; np.save(T/'dem.npy',dem)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
audit={'auditedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'provider':'Mapzen Terrarium format via AWS Terrain Tiles (elevation-tiles-prod)','urlTemplate':man['urlTemplate'],'encoding':'elevation_m = R*256 + G + B/256 - 32768','tilesDownloaded':{'z9':len(z9),'z10':len(z10),'total':len(z9)+len(z10),'manifest':'data/terrain/tiles-manifest.json','byZoomSummary':man.get('summary')},
 'grid':{'width':W,'height':H,'bboxLonLat':BBOX,'latCenter':LAT_C,'worldScalePerDegreeLat':S,'cosLatCenter':COSL,'kElev':KE_LEV,'landBase':LAND,'seaFloor':SEA,'maxElevationMetersOnGrid':round(float(elev_land.max()),2),'minElevationMetersOnGrid':round(float(elev.min()),2),'heightScaleMeters':max_e,'landPixels':land_px,'landFraction':round(land_px/(W*H),5),'demFile':'data/terrain/dem.npy','demSha256':sha(T/'dem.npy'),'demShape':list(dem.shape)},
 'mask':'Land mask rasterized ONLY from independently converted DataV 440000 WGS84 outline (exteriors white, holes black); outside Guangdong set to sea floor. No neighbouring province boundary is used.',
 'displayTextures':{n:{'file':'data/tex/'+n,'bytes':(TEX/n).stat().st_size,'sha256':sha(TEX/n),'size':list(Image.open(TEX/n).size),'format':Image.open(TEX/n).format} for n in ['color.jpg','height.png','normal.jpg']},
 'z9CrossCheck':checks,'limitations':'Terrarium is a global DEM with forest/building biases; display grid is about 360 m per pixel at this latitude and vertical exaggeration is intentional. Not for navigation, engineering or measured summit elevations.'}
(ROOT/'research/terrain-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
print('DONE terrain process',json.dumps({'shape':[H,W],'max_elev':float(elev_land.max()),'land_px':land_px,'textures':{n:audit['displayTextures'][n]['bytes'] for n in audit['displayTextures']},'cross':checks},ensure_ascii=False),flush=True)
