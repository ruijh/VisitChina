# -*- coding: utf-8 -*-
"""Immutable Taiwan-only raw sources -> WGS84 derived geography. Resume from disk."""
import concurrent.futures, datetime, hashlib, json, math, time, urllib.error, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
from shapely.geometry import mapping, shape
from shapely.ops import transform
from shapely.validation import make_valid
import mapbox_vector_tile
R=Path(__file__).resolve().parents[1]
G=R/'data'/'geo'; D=R/'data'/'dem'; O=R/'data'/'osm'; Q=R/'research'
for d in (G,D/'raw',O/'raw',O/'layers',Q): d.mkdir(parents=True,exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def dump(p,o): p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')
def fetch(url,p,attempts=5,allow404=False):
    if p.is_file() and p.stat().st_size: return p.read_bytes(),200,True
    for i in range(attempts):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'TaiwanGuideResearch/1.0','Accept-Encoding':'identity'}),timeout=90) as r: b,code=r.read(),r.status
            if not b: raise ValueError('empty '+url)
            p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b)
            return b,code,False
        except urllib.error.HTTPError as e:
            if e.code==404 and allow404:
                b=e.read(); p.write_bytes(b); return b,e.code,False
            if i==attempts-1: raise
        except Exception:
            if i==attempts-1: raise
        time.sleep(2**i)
def xyz(x,y,z):
    return int((x+180)/360*2**z),int((1-math.asinh(math.tan(math.radians(y)))/math.pi)/2*2**z)
def dlat(x,y): return -100+2*x+3*y+.2*y*y+.1*x*y+.2*math.sqrt(abs(x))+(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3+(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3+(160*math.sin(y/12*math.pi)+320*math.sin(y*math.pi/30))*2/3
def dlon(x,y): return 300+x+2*y+.1*x*x+.1*x*y+.1*math.sqrt(abs(x))+(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3+(20*math.sin(x*math.pi)+40*math.sin(x/3*math.pi))*2/3+(150*math.sin(x/12*math.pi)+300*math.sin(x/30*math.pi))*2/3
def fwd(x,y):
    a,b=dlat(x-105,y-35),dlon(x-105,y-35); r=math.radians(y); m=1-.00669342162296594323*math.sin(r)**2; k=math.sqrt(m)
    a=a*180/(6378245*(1-.00669342162296594323)/(m*k)*math.pi); b=b*180/(6378245/k*math.cos(r)*math.pi)
    return x+b,y+a
def inv(x,y):
    a,b=x,y
    for _ in range(8):
        c,d=fwd(a,b); a+=x-c; b+=y-d
        if max(abs(x-c),abs(y-d))<1e-10: break
    c,d=fwd(a,b)
    assert math.hypot(x-c,y-d)<1e-8
    return a,b
print('1/3 DataV',flush=True)
url='https://geo.datav.aliyun.com/areas_v3/bound/710000.json'; raw,code,cached=fetch(url,G/'taiwan-gcj02-datav.json')
fu='https://geo.datav.aliyun.com/areas_v3/bound/710000_full.json'; full,fc,_=fetch(fu,G/'taiwan-full-response.bytes',allow404=True)
try: available=fc==200 and json.loads(full).get('type')=='FeatureCollection'
except Exception: available=False
assert not available,'County data appeared; inspect instead of silently omitting'
county={'url':fu,'httpStatus':fc,'rawBytes':len(full),'sha256':sha(full),'rawResponseFile':'taiwan-full-response.bytes','rawBodyIsOSSNoSuchKeyXML':b'NoSuchKey' in full,'available':False,'note':'HEAD 404；GET HTTP 200但body为OSS NoSuchKey XML，不是县市GeoJSON。无对应县市FeatureCollection可做并集，县市数据与并集核验不适用；未构造县市边界。','unionCheck':'not-applicable: no corresponding county-level FeatureCollection supplied'}
dump(G/'boundary-source.json',{'source':'DataV 高德行政区划边界','url':url,'httpStatus':code,'rawBytes':len(raw),'sha256':sha(raw),'cached':cached,'countyLevel':county,'receivedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
g=shape(json.loads(raw)['features'][0]['geometry']); p=transform(lambda x,y,z=None:inv(x,y),g)
assert p.is_valid and p.area>0
parts=[p] if p.geom_type=='Polygon' else list(p.geoms); rings=[r for q in parts for r in [q.exterior,*q.interiors]]
assert min(len(r.coords) for r in rings)>=4 and all(q.area>0 and q.is_valid for q in parts)
assert p.bounds[0]>118 and p.bounds[1]>20 and p.bounds[2]<126 and p.bounds[3]<27
dump(G/'taiwan-wgs84.geojson',{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':'台湾省','adcode':710000,'crs':'EPSG:4326','transform':'standard fixed-point GCJ-02 inverse, <=8 iterations; forward residual <1e-8 degree','sourceSHA256':sha(raw),'ringCount':len(rings)},'geometry':mapping(p)}]})
w,s,e,n=p.bounds; w-=.08; s-=.08; e+=.08; n+=.08
Z=10; x0,y1=xyz(w,s,Z); x1,y0=xyz(e,n,Z); tiles=[(Z,x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]
tjraw,_,_=fetch('https://tiles.openfreemap.org/planet',O/'tilejson.json'); tj=json.loads(tjraw); template=tj['tiles'][0]
assert template.endswith('/{z}/{x}/{y}.pbf')
dump(Q/'osm-source.json',{'tileJsonURL':'https://tiles.openfreemap.org/planet','actualTemplate':template,'tileJSON':tj,'sha256':sha(tjraw),'zoom':Z})
def demJob(t):
    z,x,y=t; u=f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'; f=D/'raw'/str(z)/str(x)/(str(y)+'.png')
    b,c,k=fetch(u,f); im=Image.open(f).convert('RGB'); a=np.asarray(im,dtype=np.float64); assert im.size==(256,256)
    h=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
    return {'z':z,'x':x,'y':y,'url':u,'bytes':len(b),'sha256':sha(b),'httpStatus':c,'cached':k,'width':256,'height':256,'minElevation':float(h.min()),'maxElevation':float(h.max()),'encoding':'R*256+G+B/256-32768'}
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool: dm=list(pool.map(demJob,tiles))
dump(D/'manifest.json',{'source':'Mapzen Terrain Tiles / AWS Open Data Terrarium','registry':'https://registry.opendata.aws/terrain-tiles/','template':'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png','zoom':Z,'tileCount':len(dm),'tiles':dm})
print('2/3 DEM',len(dm),flush=True)
def osmJob(t):
    z,x,y=t; u=template.replace('{z}',str(z)).replace('{x}',str(x)).replace('{y}',str(y)); f=O/'raw'/str(z)/str(x)/(str(y)+'.pbf')
    b,c,k=fetch(u,f); assert b and not b.startswith(b'<!')
    return t,{'z':z,'x':x,'y':y,'url':u,'bytes':len(b),'sha256':sha(b),'httpStatus':c,'cached':k}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: om=list(pool.map(osmJob,tiles))
print('3/3 MVT conversion',len(om),flush=True)
layers={k:[] for k in ('place','water','waterway','water_name','mountain_peak','park')}; cities=[]; info=[]
for (z,x,y),m in om:
    f=O/'raw'/str(z)/str(x)/(str(y)+'.pbf'); data=mapbox_vector_tile.decode(f.read_bytes(),default_options={'y_coord_down':True}); count=0
    for name in layers:
        lay=data.get(name)
        if not lay: continue
        ext=float(lay['extent']); assert ext>0
        for feat in lay['features']:
            local=transform(lambda a,b,c=None,tx=x,ty=y,ee=ext:(a/ee+tx,b/ee+ty),shape(feat['geometry']))
            world=transform(lambda a,b,c=None,zz=z:(a/2**zz*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*b/2**zz))))),local)
            clip=world.intersection(p)
            if clip.is_empty: continue
            if clip.geom_type in ('Polygon','MultiPolygon'):
                clip=make_valid(clip)
                if clip.is_empty or clip.area<=0: continue
            props=dict(feat['properties']); props.update({'sourceLayer':name,'tile':f'{z}/{x}/{y}','extent':ext,'featureClass':feat.get('class')})
            layers[name].append({'type':'Feature','properties':props,'geometry':mapping(clip)}); count+=1
            if name=='place' and feat['properties'].get('name:en') in ('Taipei','Taichung','Kaohsiung') and feat['properties'].get('class')=='city' and clip.geom_type=='Point' and p.buffer(1e-8).contains(clip):
                cities.append({'name':feat['properties']['name:en'],'lon':clip.x,'lat':clip.y,'tile':props['tile'],'class':'city'})
    info.append({**m,'clipFeatureCount':count})
for name,layerFeatures in layers.items(): dump(O/'layers'/(name+'.geojson'),{'type':'FeatureCollection','name':'taiwan-osm-'+name,'features':layerFeatures})
assert {c['name'] for c in cities}>={'Taipei','Taichung','Kaohsiung'}
dump(O/'manifest.json',{'zoom':Z,'tiles':info})
dump(Q/'geography-audit.json',{'pass':True,'scope':'builder assertions only; independent audit separate','province':{'valid':p.is_valid,'bounds':p.bounds,'geometryType':p.geom_type,'multiPolygonParts':len(parts),'ringCount':len(rings),'ringPointMin':min(len(r.coords) for r in rings),'rawSHA256':sha(raw)},'countyLevel':county,'dem':{'tileCount':len(dm),'decodedFormula':'R*256+G+B/256-32768'},'osm':{'zoom':Z,'template':template,'rawTileCount':len(om),'featureCounts':{k:len(v) for k,v in layers.items()},'cityCoordinateChecks':cities,'clip':'Shapely intersection with WGS84 province polygon'},'generatedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
dump(R/'phase-status.json',{'phase':1,'status':'builder-complete-await-independent-audit','geographyAuditPass':None,'next':'scripts/audit_geo.py'})
print(json.dumps({'pass':True,'demTiles':len(dm),'osmTiles':len(om),'features':{k:len(v) for k,v in layers.items()},'cities':cities},ensure_ascii=False),flush=True)
