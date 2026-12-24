# -*- coding: utf-8 -*-
"""Independent disk re-check of Taiwan-only inputs. Not a browser/product pass."""
import datetime, hashlib, json, math
from pathlib import Path
import numpy as np
from PIL import Image
from shapely.geometry import shape
from shapely.validation import make_valid
import mapbox_vector_tile
R=Path(__file__).resolve().parents[1]; D=R/'data'; Q=R/'research'
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
issues=[]
source=load(D/'geo'/'boundary-source.json'); raw=D/'geo'/'taiwan-gcj02-datav.json'
boundary=load(D/'geo'/'taiwan-wgs84.geojson'); p=shape(boundary['features'][0]['geometry'])
if sha(raw)!=source['sha256']: issues.append('DataV原始字节哈希改变')
parts=[p] if p.geom_type=='Polygon' else list(p.geoms); rings=[r for q in parts for r in [q.exterior,*q.interiors]]
if not p.is_valid or p.area<=0 or min(len(r.coords) for r in rings)<4: issues.append('边界退化或无效')
cityChecks=[]
for name,ref in (('Taipei',(121.5654,25.0330)),('Taichung',(120.6737,24.1477)),('Kaohsiung',(120.3014,22.6273))):
    points=[]
    for tile in load(D/'osm'/'manifest.json')['tiles']:
        fp=D/'osm'/'raw'/str(tile['z'])/str(tile['x'])/(str(tile['y'])+'.pbf')
        data=mapbox_vector_tile.decode(fp.read_bytes(),default_options={'y_coord_down':True})
        for feature in data.get('place',{}).get('features',[]):
            pr=feature['properties']; geom=feature['geometry']
            if pr.get('name:en')!=name or pr.get('class')!='city' or geom['type']!='Point': continue
            ext=data['place']['extent']; z,x,y=tile['z'],tile['x'],tile['y']
            xx=x+geom['coordinates'][0]/ext; yy=y+geom['coordinates'][1]/ext
            lon=xx/(2**z)*360-180; lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*yy/(2**z)))))
            q=shape({'type':'Point','coordinates':[lon,lat]})
            dist=math.hypot((lon-ref[0])*111*math.cos(math.radians(ref[1])),(lat-ref[1])*111)
            inside=bool(p.buffer(1e-8).contains(q))
            if dist>=30 or not inside: issues.append('真实城市坐标越界 '+name)
            points.append({'name':name,'lon':lon,'lat':lat,'tile':f'{z}/{x}/{y}','distanceKmFromReference':round(dist,3),'insideDataVProvince':inside,'pass':dist<30 and inside})
    if not points: issues.append('原始瓦片缺少城市 '+name)
    cityChecks.extend(points)
featureCount=0; outside=None; graph={}
for f in sorted((D/'osm'/'layers').glob('*.geojson')):
    fs=load(f)['features']; graph[f.stem]=len(fs); featureCount+=len(fs)
    for feature in fs:
        geom=shape(feature['geometry'])
        if geom.is_empty or not geom.is_valid: issues.append('空或无效几何 '+f.name)
        if not p.buffer(1e-8).covers(geom):
            outside={'file':f.name,'name':feature['properties'].get('name'),'tile':feature['properties'].get('tile')}
            issues.append('裁剪残余位于界外 '+f.name); break
for name,count in graph.items():
    if count<=0: issues.append('缺少必需图层 '+name)
dem=load(D/'dem'/'manifest.json'); mins=[]; maxs=[]
for tile in dem['tiles']:
    fp=D/'dem'/'raw'/str(tile['z'])/str(tile['x'])/(str(tile['y'])+'.png')
    if sha(fp)!=tile['sha256']: issues.append('DEM哈希不匹配')
    im=Image.open(fp).convert('RGB'); a=np.asarray(im,dtype=np.float64)
    if a.shape!=(256,256,3): issues.append('DEM尺寸不符')
    h=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
    mins.append(float(h.min())); maxs.append(float(h.max()))
    if h.min()<-12000 or h.max()>9000: issues.append('高程域异常')
    if round(float(h.min()),6)!=round(tile['minElevation'],6) or round(float(h.max()),6)!=round(tile['maxElevation'],6): issues.append('DEM清单统计与实际不同')
tileJSONSource=load(Q/'osm-source.json')
for tile in load(D/'osm'/'manifest.json')['tiles']:
    fp=D/'osm'/'raw'/str(tile['z'])/str(tile['x'])/(str(tile['y'])+'.pbf')
    if sha(fp)!=tile['sha256']: issues.append('OSM哈希不匹配')
report={'pass':not issues,'schema':'taiwan-independent-geography-audit-v1','scope':'台湾目录真实磁盘地理数据检查，不是最终HTML/Chrome报告','provenance':{'dataVSource':source,'openFreeMapTemplate':tileJSONSource['actualTemplate'],'openFreeMapTileJSONSHA256':tileJSONSource['sha256'],'mapzenRegistry':'https://registry.opendata.aws/terrain-tiles/'},'boundary':{'sourceSHA256':sha(raw),'valid':p.is_valid,'geometryType':p.geom_type,'parts':len(parts),'ringCount':len(rings),'minRingPoints':min(len(r.coords) for r in rings),'holes':sum(len(q.interiors) for q in parts),'bounds':p.bounds},'countyLevel':source['countyLevel'],'dem':{'tileCount':len(dem['tiles']),'sha256AndDecodeChecked':True,'decodedGrid':'256x256 RGB','formula':'R*256+G+B/256-32768','globalMinElevation':min(mins),'globalMaxElevation':max(maxs)},'osm':{'rawTileCount':len(load(D/'osm'/'manifest.json')['tiles']),'decodedDirectlyFromLocalPBF':True,'featureCount':featureCount,'layerFeatureCounts':graph,'outsideResidual':outside,'duplicateTileFeaturesRetainedForProvenance':True},'cityCoordinateChecks':cityChecks,'uniqueCities':sorted(set(c['name'] for c in cityChecks)),'issues':issues,'generatedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(Q/'independent-geography-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pass':report['pass'],'dem':report['dem'],'osm':report['osm'],'cities':report['uniqueCities'],'issues':issues},ensure_ascii=False))
raise SystemExit(0 if not issues else 1)
