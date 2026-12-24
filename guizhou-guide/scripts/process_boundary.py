"""Convert Guizhou DataV GCJ-02 boundaries to WGS-84 with the standard iterative inverse,
using shapely shape()/ops.transform()/mapping(); preserve holes and MultiPolygon; audit topology."""
import os, json, math, time
from shapely.geometry import shape, mapping
from shapely.ops import transform, unary_union
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data'); RAW = os.path.join(DATA, 'raw')
A = 6378245.0; EE = 0.00669342162296594323
def _tlat(x, y):
    r = -100.0 + 2.0*x + 3.0*y + 0.2*y*y + 0.1*x*y + 0.2*math.sqrt(abs(x))
    r += (20.0*math.sin(6.0*x*math.pi) + 20.0*math.sin(2.0*x*math.pi))*2.0/3.0
    r += (20.0*math.sin(y*math.pi) + 40.0*math.sin(y/3.0*math.pi))*2.0/3.0
    r += (160.0*math.sin(y/12.0*math.pi) + 320*math.sin(y*math.pi/30.0))*2.0/3.0
    return r
def _tlng(x, y):
    r = 300.0 + x + 2.0*y + 0.1*x*x + 0.1*x*y + 0.1*math.sqrt(abs(x))
    r += (20.0*math.sin(6.0*x*math.pi) + 20.0*math.sin(2.0*x*math.pi))*2.0/3.0
    r += (20.0*math.sin(x*math.pi) + 40.0*math.sin(x/3.0*math.pi))*2.0/3.0
    r += (150.0*math.sin(x/12.0*math.pi) + 300.0*math.sin(x/30.0*math.pi))*2.0/3.0
    return r
def wgs2gcj(lon, lat):
    dlat = _tlat(lon-105.0, lat-35.0); dlng = _tlng(lon-105.0, lat-35.0)
    rad = lat/180.0*math.pi; m = 1.0 - EE*math.sin(rad)**2; sm = math.sqrt(m)
    dlat = dlat*180.0/((A*(1-EE))/(m*sm)*math.pi); dlng = dlng*180.0/(A/sm*math.cos(rad)*math.pi)
    return lon+dlng, lat+dlat
def gcj2wgs(lon, lat, iters=12):
    wlon, wlat = lon, lat
    for _ in range(iters):
        glon, glat = wgs2gcj(wlon, wlat)
        wlon -= glon-lon; wlat -= glat-lat
    return wlon, wlat
def conv_xy(x, y, z=None): return gcj2wgs(x, y)
def inspect(g, name, adcode):
    poly = [g] if g.geom_type == 'Polygon' else list(g.geoms)
    rings=holes=verts=0; minpts=999999; bad=[]; areas=[]
    for p in poly:
        rs=[p.exterior]+list(p.interiors); holes += len(p.interiors)
        for i, r in enumerate(rs):
            c=list(r.coords); rings+=1; verts+=len(c); minpts=min(minpts,len(c))
            a=0.0
            for (x1,y1),(x2,y2) in zip(c,c[1:]): a += x1*y2-x2*y1
            if len(c)<4 or abs(a/2.0)<=1e-14: bad.append({'poly':len(areas),'ring':i,'n':len(c),'area':a/2})
        areas.append(abs(p.area))
    lon0, lat0 = g.centroid.x, g.centroid.y
    km = transform(lambda x,y,z=None: ((x-lon0)*111.32*math.cos(math.radians(lat0)), (y-lat0)*110.574), g).area
    return {'name':name,'adcode':adcode,'type':g.geom_type,'polygons':len(poly),'holes':holes,'rings':rings,
            'vertices':verts,'minRingPoints':minpts,'degenerateOrShortRings':bad,'valid':bool(g.is_valid),
            'areaKm2':round(km,2),'boundsWgs84':[round(v,6) for v in g.bounds]}
raws=json.load(open(os.path.join(RAW,'source_manifest.json'),encoding='utf-8'))['items']
pj=json.load(open(os.path.join(RAW,'guizhou_520000.json'),encoding='utf-8'))
pjf=json.load(open(os.path.join(RAW,'guizhou_520000_full.json'),encoding='utf-8'))
pg=shape(pj['features'][0]['geometry']).buffer(0)
if not pg.is_valid: raise SystemExit('raw province invalid')
pw=transform(conv_xy, pg)
if not pw.is_valid: raise SystemExit('wgs province invalid')
if pw.geom_type not in ('Polygon','MultiPolygon'): raise SystemExit('province type '+pw.geom_type)
pinfo=inspect(pw,'贵州省',520000)
os.makedirs(os.path.join(DATA,'cities_wgs84'),exist_ok=True)
prov={'type':'FeatureCollection','name':'guizhou_outline_wgs84','source':raws['province']['url'],
      'sourceCrs':'GCJ-02 raw bytes preserved','crs':'WGS-84 (EPSG:4326)',
      'conversion':'standard iterative GCJ-02 inverse, 12 iterations','features':[{'type':'Feature','properties':{'name':'贵州省','adcode':520000,'level':'province'},'geometry':mapping(pw)}]}
json.dump(prov,open(os.path.join(DATA,'guizhou_outline_wgs84.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
feats=[]; city_infos=[]; city_geoms=[]
for f in pjf['features']:
    pr=f['properties']; g0=shape(f['geometry']).buffer(0)
    g=transform(conv_xy,g0)
    if not g.is_valid: g=g.buffer(0)
    if g.geom_type=='MultiPolygon':
        g=type(g)([q for q in g.geoms if q.area>1e-12])
    assert g.geom_type in ('Polygon','MultiPolygon') and g.is_valid and g.area>0
    info=inspect(g,pr.get('name'),pr.get('adcode')); city_infos.append(info); city_geoms.append(g)
    props={k:v for k,v in pr.items() if k not in ('center','centroid','acroutes')}
    if pr.get('center'): props['centerWgs84']=[round(v,6) for v in gcj2wgs(*pr['center'][:2])]
    if pr.get('centroid'): props['centroidWgs84']=[round(v,6) for v in gcj2wgs(*pr['centroid'][:2])]
    feat={'type':'Feature','properties':props,'geometry':mapping(g)}; feats.append(feat)
    cf={'type':'FeatureCollection','name':'guizhou_city_'+str(pr.get('adcode'))+'_wgs84','features':[feat]}
    json.dump(cf,open(os.path.join(DATA,'cities_wgs84',str(pr.get('adcode'))+'_'+pr.get('name')+'_wgs84.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
full={'type':'FeatureCollection','name':'guizhou_prefectures_wgs84','source':raws['province_full']['url'],'crs':'WGS-84 (EPSG:4326)','features':feats}
json.dump(full,open(os.path.join(DATA,'guizhou_prefectures_wgs84.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
union=unary_union(city_geoms); uinfo=inspect(union,'prefectures_union',None)
inter=pw.intersection(union).area; diff_area=pw.symmetric_difference(union).area
# small sliver tolerance from independent generalization
tol=pw.buffer(2e-5); outside=[c['name'] for c,g in zip(city_infos,city_geoms) if not tol.covers(g)]
report={'generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'method':'DataV raw GCJ-02 bytes preserved; standard iterative inverse to WGS-84 (12 iterations); shapely shape()/transform()/mapping(); 9 prefecture geometries assembled into union',
 'sources':{'province':raws['province'],'provinceFull':raws['province_full']},'province':pinfo,'cities':city_infos,
 'union':{'info':uinfo,'provinceAreaKm2':pinfo['areaKm2'],'unionAreaKm2':uinfo['areaKm2'],'intersectionAreaKm2':round(inter*(pinfo['areaKm2']/pw.area),2),'symmetricDiffAreaKm2':round(diff_area*(pinfo['areaKm2']/pw.area),4),'absoluteAreaDiffPct':round(abs(uinfo['areaKm2']-pinfo['areaKm2'])/pinfo['areaKm2']*100,4),'symmetricDiffPct':round(diff_area/pw.area*100,4),'citiesOutsideProvince2e-5Buffer':outside},
 'checks':{'provinceValid':pinfo['valid'],'provinceHasNoDegenerateRings':not pinfo['degenerateOrShortRings'],'allCitiesValid':all(c['valid'] for c in city_infos),'allCitiesNoDegenerateRings':all(not c['degenerateOrShortRings'] for c in city_infos),'unionValid':bool(union.is_valid),'cityCount':len(city_infos),'unionCoverageOk':not outside and diff_area/pw.area<0.002}}
assert all(report['checks'][k] for k in ('provinceValid','provinceHasNoDegenerateRings','allCitiesValid','allCitiesNoDegenerateRings','unionValid','unionCoverageOk')), report['checks']
json.dump(report,open(os.path.join(DATA,'guizhou_boundary_audit.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps({'province':pinfo,'cityCount':len(city_infos),'union':report['union'],'checks':report['checks']},ensure_ascii=False,indent=1))
