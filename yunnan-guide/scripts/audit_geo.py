# -*- coding: utf-8 -*-
"""Independent audit of Yunnan geo assets: DataV boundary, Terrarium DEM, OSM clipped layers."""
import os, json, math, hashlib, time, sys
import numpy as np
from PIL import Image
from shapely.geometry import shape, Point, Polygon, MultiPolygon
from shapely.ops import transform, unary_union
import shapely

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO=os.path.join(ROOT,'data','geo'); DEM=os.path.join(ROOT,'data','dem'); OSM=os.path.join(GEO,'osm'); TILES=os.path.join(OSM,'tiles')
WANT=['place','water','waterway','water_name','mountain_peak','park']
def sha(fp): return hashlib.sha256(open(fp,'rb').read()).hexdigest()
def lonlat2tile(lon,lat,z):
    n=1<<z; x=(lon+180.0)/360.0*n
    r=math.radians(lat); y=(1.0-math.asinh(math.tan(r))/math.pi)/2.0*n
    return x,y
out={'generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'pass':False,'checks':{},'issues':[]}
issues=out['issues']

# ---- boundary ----
brep=json.load(open(os.path.join(GEO,'boundary_report.json'),encoding='utf-8'))
prov=shape(json.load(open(os.path.join(GEO,'yunnan_outline_wgs84.json'),encoding='utf-8'))['features'][0]['geometry'])
fullj=json.load(open(os.path.join(GEO,'yunnan_full_wgs84.json'),encoding='utf-8'))
raw_ok=all(os.path.exists(os.path.join(GEO,s['rawFile'])) and sha(os.path.join(GEO,s['rawFile']))==s['rawSha256'] for s in brep['sources'].values())
b={'rawBytesAndShaPreserved':raw_ok,'provinceValid':brep['province']['valid'],'provinceAreaKm2':brep['province']['area_km2'],'prefectureCount':len(fullj['features']),'prefecturesAllValid':all(brep['prefecturesUnion']['valid'] and not p['errors'] and p['valid'] for p in brep['prefectures']),'areaChecks':brep['areaChecks'],'unionSymmetricDiffKm2':brep['areaChecks']['unionProvinceSymmetricDiffKm2']}
b['ok']=raw_ok and b['provinceValid'] and b['prefecturesAllValid'] and b['prefectureCount']==16 and b['areaChecks']['allValid'] and b['unionSymmetricDiffKm2']<0.5
out['checks']['boundary']=b
if not b['ok']: issues.append('boundary check failed')

# ---- DEM ----
man=json.load(open(os.path.join(DEM,'tiles.json'),encoding='utf-8'))
bad=[]; emin=1e9; emax=-1e9; esum=0.0; en=0; sample_elev={}
for t in man['tiles']:
    fp=os.path.join(DEM,'tiles',t['file'])
    if not os.path.exists(fp) or sha(fp)!=t['sha256']: bad.append([t['z'],t['x'],t['y'],'missing_or_sha']); continue
    im=Image.open(fp); im.load()
    if im.size!=(256,256) or im.mode not in ('RGB','RGBA'): bad.append([t['z'],t['x'],t['y'],'size_or_mode']); continue
    a=np.asarray(im.convert('RGB'),dtype=np.float32); e=a[:,:,0]*256.0+a[:,:,1]+a[:,:,2]/256.0-32768.0
    emin=min(emin,float(e.min())); emax=max(emax,float(e.max())); esum+=float(e.sum()); en+=e.size
    # cache for point samples
    for key,pt in {'kunming':(102.71693,25.03996),'lijiang':(100.234,26.872),'shangriLa':(99.70,27.82),'dali':(100.16,25.69),'jinghong':(100.797,22.01)}.items():
        xt,yt=lonlat2tile(pt[0],pt[1],man['zoom']); tx,ty=int(math.floor(xt)),int(math.floor(yt))
        if (tx,ty)==(t['x'],t['y']):
            px=min(255,max(0,int((xt-tx)*256))); py=min(255,max(0,int((yt-ty)*256)))
            sample_elev[key]={'lon':pt[0],'lat':pt[1],'z':man['zoom'],'x':tx,'y':ty,'px':px,'py':py,'elevationM':round(float(e[py,px]),1)}
# coverage: all province bounds within DEM tile x/y range
nx0=min(t['x'] for t in man['tiles']); nx1=max(t['x'] for t in man['tiles']); ny0=min(t['y'] for t in man['tiles']); ny1=max(t['y'] for t in man['tiles'])
def tile_bounds(x,y,z):
    n=1<<z; lon0=x/n*360-180; lon1=(x+1)/n*360-180
    lat0=math.degrees(math.atan(math.sinh(math.pi*(1-2*(y+1)/n)))); lat1=math.degrees(math.atan(math.sinh(math.pi*(1-2*y/n))))
    return lon0,lat0,lon1,lat1
cov=tile_bounds(nx0,ny0,man['zoom']); cov1=tile_bounds(nx1,ny1,man['zoom']); pb=prov.bounds
covered=cov[0]<=pb[0] and cov1[1]<=pb[1] and cov1[2]>=pb[2] and cov[3]>=pb[3]
expected_ranges={'kunming':(1700,2100),'lijiang':(2200,2600),'shangriLa':(3000,3600),'dali':(1800,2300),'jinghong':(450,800)}
elev_ok=all(k in sample_elev and expected_ranges[k][0]<=sample_elev[k]['elevationM']<=expected_ranges[k][1] for k in expected_ranges)
d={'source':man['source'],'encoding':'R*256 + G + B/256 - 32768','tileCount':len(man['tiles']),'expectedCount':man['expectedCount'],'errors':len(man['errors']),'badTiles':bad[:10],'badTileCount':len(bad),'allSizes256':not any(x[3]=='size_or_mode' for x in bad),'shaMismatch':sum(1 for x in bad if x[3]=='missing_or_sha'),'elevationMinM':round(emin,2),'elevationMaxM':round(emax,2),'meanM':round(esum/max(1,en),2),'coveredProvinceBounds':covered,'provinceBounds':[round(v,5) for v in pb],'demCoverageBounds':[round(cov[0],5),round(cov1[1],5),round(cov1[2],5),round(cov[3],5)],'pointElevations':sample_elev,'pointElevationRangesOk':elev_ok}
d['ok']=len(man['tiles'])==man['expectedCount']==196 and not bad and not man['errors'] and covered and elev_ok and (emin<-100 and emax>5500)
out['checks']['dem']=d
if not d['ok']: issues.append('DEM check failed')

# ---- OSM ----
erep=json.load(open(os.path.join(GEO,'osm_extract_report.json'),encoding='utf-8'))
osm={'release':erep['release'],'template':erep['template'],'zoom':erep['zoom'],'tileCount':erep['tileCount'],'layers':{},'rawTilePresence':erep['allTileLayerPresence']}
osm_ok=True
for layer in WANT:
    fp=os.path.join(GEO,'osm_'+layer+'.json'); fc=json.load(open(fp,encoding='utf-8')); feats=fc['features']
    allpts=[]; invalid=0; geomtypes={}; named=0
    for f in feats:
        g=shape(f['geometry']); gt=g.geom_type; geomtypes[gt]=geomtypes.get(gt,0)+1
        if f['properties'].get('name'): named+=1
        if gt in ('Polygon','MultiPolygon') and (not g.is_valid or g.area<=0): invalid+=1
        def walk(o):
            if isinstance(o,(list,tuple)):
                if o and isinstance(o[0],(int,float)): allpts.append((o[0],o[1]))
                else:
                    for z in o: walk(z)
        walk(f['geometry']['coordinates'])
    arr=np.array(allpts,dtype=float); pts=shapely.points(arr[:,0],arr[:,1])
    dist=shapely.distance(pts,prov); maxd=float(dist.max()) if len(dist) else 0.0; outside=int((dist>2e-4).sum())
    size=os.path.getsize(fp)
    L={'featureCount':len(feats),'bytes':size,'geomTypes':geomtypes,'namedFeatures':named,'invalidFeatures':invalid,'vertices':len(allpts),'maxDistanceOutsideProvinceDeg':round(maxd,7),'verticesOutsideTolerance':outside,'toleranceDeg':0.0002}
    L['ok']=len(feats)>0 and invalid==0 and outside==0
    if not L['ok']: osm_ok=False; issues.append('OSM layer failed: '+layer)
    osm['layers'][layer]=L
osm['coordinateValidation']=erep['coordinateValidation']
cv_ok=all(c.get('exactNameMatch') and c.get('approxKm',99)<=3.0 for c in erep['coordinateValidation'])
osm['knownCitiesOk']=cv_ok; osm['allLayersOk']=osm_ok and cv_ok and not erep['allTileLayerPresence'].get('water') is None
osm['ok']=osm['allLayersOk']
out['checks']['osm']=osm
if not osm['ok']: issues.append('OSM aggregate check failed')

out['pass']=not issues
json.dump(out,open(os.path.join(GEO,'geo_audit.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('PASS' if out['pass'] else 'FAIL', 'boundary',b['ok'],'dem',d['ok'],'osm',osm['ok'],'issues',issues)
print('DEM', 'tiles',d['tileCount'],'range',d['elevationMinM'],d['elevationMaxM'],'mean',d['meanM'],'points',{k:v['elevationM'] for k,v in sample_elev.items()},'covered',covered)
print('OSM', {k:(v['featureCount'],v['invalidFeatures'],v['verticesOutsideTolerance'],v['maxDistanceOutsideProvinceDeg'],v['bytes']) for k,v in osm['layers'].items()})
if not out['pass']: sys.exit(2)
