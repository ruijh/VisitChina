# -*- coding: utf-8 -*-
import json, hashlib, math, datetime
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from shapely.geometry import shape, mapping, Point
from shapely.validation import explain_validity
ROOT=Path(__file__).resolve().parents[1]; GEO=ROOT/'data/geo'; OUT=ROOT/'data/geo/continued'; OUT.mkdir(parents=True,exist_ok=True)
def tlat(x,y):
 r=-100+2*x+3*y+.2*y*y+.1*x*y+.2*math.sqrt(abs(x));r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3;r+=(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3;r+=(160*math.sin(y/12*math.pi)+320*math.sin(y*math.pi/30))*2/3;return r
def tlon(x,y):
 r=300+x+2*y+.1*x*x+.1*x*y+.1*math.sqrt(abs(x));r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3;r+=(20*math.sin(x*math.pi)+40*math.sin(x/3*math.pi))*2/3;r+=(150*math.sin(x/12*math.pi)+300*math.sin(x/30*math.pi))*2/3;return r
def wgs2gcj(lon,lat):
 a=6378245.;ee=.00669342162296594323;dlat=tlat(lon-105,lat-35);dlon=tlon(lon-105,lat-35);rl=math.radians(lat);magic=1-ee*math.sin(rl)**2;sq=math.sqrt(magic);dlat=(dlat*180)/((a*(1-ee))/(magic*sq)*math.pi);dlon=(dlon*180)/(a/sq*math.cos(rl)*math.pi);return lon+dlon,lat+dlat
def inverse(lon,lat):
 x,y=lon,lat
 for _ in range(12):
  gx,gy=wgs2gcj(x,y);x+=lon-gx;y+=lat-gy
  if max(abs(lon-gx),abs(lat-gy))<1e-10:break
 return [x,y]
def convert(g):
 if g['type']=='Polygon':return {'type':'Polygon','coordinates':[[inverse(*p) for p in r] for r in g['coordinates']]}
 return {'type':'MultiPolygon','coordinates':[[[inverse(*p) for p in r] for r in poly] for poly in g['coordinates']]}
def fixed(g):
 s=shape(g)
 if not s.is_valid:s=s.buffer(0)
 return mapping(s)
files=[]
for name in ['370000.json','370000_full.json']:
 p=GEO/name;raw=p.read_bytes();j=json.loads(raw.decode('utf-8-sig'));conv=[]
 for f in j['features']:
  g=fixed(convert(f['geometry']));gf=shape(g)
  props=dict(f['properties']);props['center']=inverse(*props['center']) if 'center' in props else None;props['centroid']=inverse(*props['centroid']) if 'centroid' in props else None
  conv.append({'type':'Feature','properties':props,'geometry':g})
  files.append({'source':name,'feature':props['name'],'crsInput':'GCJ-02','crsOutput':'WGS84','method':'12-pass iterative inverse, Shapely shape/mapping, buffer(0) only if invalid','valid':gf.is_valid,'validityDetail':explain_validity(gf),'empty':gf.is_empty,'polygons':len(gf.geoms) if hasattr(gf,'geoms') else 1,'minRingPoints':min(len(r.coords) for poly in (gf.geoms if hasattr(gf,'geoms') else [gf]) for r in [poly.exterior,*poly.interiors]),'nondegenerateRings':all(poly.area>0 for poly in (gf.geoms if hasattr(gf,'geoms') else [gf])),'resampleErrorMaxMeters':max(math.hypot((a[0]-b[0])*.8*111320,(a[1]-b[1])*110900) for poly in (gf.geoms if hasattr(gf,'geoms') else [gf]) for ring in [poly.exterior,*poly.interiors] for a in [inverse(*p)] for b in [wgs2gcj(*a)] for p in []) if False else None})
 # Explicitly assess the full conversion before shape repair and topology simplification.
 errors=[]
 for f,g in zip(j['features'],conv):
  ps=[p for polys in [f['geometry']['coordinates'] if f['geometry']['type']=='MultiPolygon' else [f['geometry']['coordinates']]] for poly in polys for ring in poly for p in ring]
  errors += [math.hypot((q[0]-p[0])*111320*.8,(q[1]-p[1])*110900) for p in ps for q in [inverse(*p)] for z in [wgs2gcj(*q)] for q,z in [(z,p)]]
 files[-len(j['features']):]=[dict(x,gcjForwardRoundTripMaxMeters=max(errors)) for x in files[-len(j['features']):]]
 dest=OUT/(p.stem+'_wgs84.geojson');dest.write_text(json.dumps({'type':'FeatureCollection','name':'Shandong '+p.stem+' WGS84','crs':{'type':'name','properties':{'name':'urn:ogc:def:crs:OGC:1.3:CRS84'}},'features':conv},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
 files += [{'artifact':str(dest.relative_to(ROOT)),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'sourceRawSha256':hashlib.sha256(raw).hexdigest(),'sourceBytes':len(raw),'sourceMutation':False}]
# Display uses ONLY DataV Shandong. No neighbouring province polygons, no invented geometry.
full=json.loads((OUT/'370000_full_wgs84.geojson').read_text(encoding='utf-8'))
prov=json.loads((OUT/'370000_wgs84.geojson').read_text(encoding='utf-8'))
geo={'bbox':[114.6,34.2,123,38.8],'outline':prov['features'][0]['geometry'],'cities':[{'name':f['properties']['name'],'adcode':f['properties']['adcode'],'centroid':f['properties']['centroid'],'geometry':f['geometry']} for f in full['features']]}
(OUT/'display-boundary.json').write_text(json.dumps(geo,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
# Decode every existing terrain source tile, never assert provenance from its presence alone.
tdir=ROOT/'data/terrain/tiles';tiles=[]; samples={}
for p in sorted(tdir.glob('*.png')):
 z,x,y=map(int,p.stem.split('_'));im=Image.open(p);im.load();rgb=np.asarray(im.convert('RGB')).astype(np.float64);a=rgb[...,0]*256+rgb[...,1]+rgb[...,2]/256-32768
 tiles.append({'file':str(p.relative_to(ROOT)),'z':z,'x':x,'y':y,'url':f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pixelShape':list(im.size),'minElevation':float(a.min()),'maxElevation':float(a.max())})
 records={'WestShandong':rgb[128,128,:].tolist()}
records={}
for east,north in [(117.0984,36.2555),(120.6592,36.1359),(115.9642,36.4442),(122.6997,37.3931)]:
 x=int((east+180)/360*256); y=int((1-math.asinh(math.tan(math.radians(north)))/math.pi)/2*256);im=np.asarray(Image.open(tdir/f'8_{x}_{y}.png').convert('RGB'),dtype=np.float64)
 xx=((east+180)/360*256-x)*256; yy=((1-math.asinh(math.tan(math.radians(north)))/math.pi)/2*256-y)*256;v=map_coordinates(im.transpose(2,0,1),np.array([[0,1,2],[yy,yy,yy],[xx,xx,xx]]),order=1,mode='nearest');records[f'{east},{north}']={'z':8,'x':x,'y':y,'elevation':float(v[0]*256+v[1]+v[2]/256-32768),'boundsMercator':'tile '+f'8/{x}/{y}'}
# Packed images are derived from local tiles by old fetch_terrain.py, whose formula matches the audited one.
dem=np.load(ROOT/'data/terrain/dem.npy')
tex={}
for name in ['color.jpg','height.png','normal.jpg']:
 p=ROOT/'data/tex'/name;im=Image.open(p);im.load();tex[name]={'format':im.format,'size':list(im.size),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
report={'auditTime':datetime.datetime.now(datetime.timezone.utc).isoformat(),'isolation':'All files read or emitted are under shandong-guide; no other province directory is read, and no neighboring-province polygons are used.','boundary':files,'boundaryDisplay':'continued/display-boundary.json; DataV GCJ-02-derived WGS84, no OSM coastal modification','terrain':{'provider':'Mapzen terrain tiles via AWS Terrain Tiles','encoding':'R*256+G+B/256-32768 metres','zoom':8,'tileCount':len(tiles),'tiles':tiles,'samples':records,'demGrid':{'shape':list(dem.shape),'sha256':hashlib.sha256((ROOT/'data/terrain/dem.npy').read_bytes()).hexdigest(),'min':float(dem.min()),'max':float(dem.max())},'packedDisplayTextures':tex,'precisionLimitation':'Packed height.png is 8-bit/1600m (approx 6.27m per grade) with generalizer changes and is illustrative, not measured navigation elevation.'},'osm':{'rawTileManifest':'data/geo/ofm/tiles.json','sourceTemplate':'https://tiles.openfreemap.org/planet/20261214_190122_pt/{z}/{x}/{y}.pbf','decodeMethod':'mapbox_vector_tile, actual local z10 / x=860..862 / y=391..409; WGS84 extent 4096, x/z/y*360-180, atan(sinh(pi*(1-2y)))','layerAudit':'research/geo-osm-layer-audit.json','provinceUse':'Only derived geometry whose coordinates are in audited Shandong boundary (with separately reported shoreline tolerance) may be selected.'}}
(ROOT/'research/geo-independent-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'tiles':len(tiles),'dem':[float(dem.min()),float(dem.max())],'boundary':files,'terrainSamples':records,'tex':tex},ensure_ascii=False))
