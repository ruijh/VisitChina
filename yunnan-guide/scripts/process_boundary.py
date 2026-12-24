# -*- coding: utf-8 -*-
"""Convert Yunnan DataV GCJ-02 boundaries to WGS-84 (iterative inverse), preserve holes/MultiPolygon, audit topology."""
import os, json, math, hashlib, time, sys
import numpy as np
from shapely.geometry import shape, mapping, Polygon
from shapely.ops import transform, unary_union
from shapely import make_valid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo'); RAW = os.path.join(GEO, 'raw'); OUT = os.path.join(GEO, 'cities_wgs84')
os.makedirs(OUT, exist_ok=True)

def _tlat(x, y):
    r = -100.0 + 2.0*x + 3.0*y + 0.2*y*y + 0.1*x*y + 0.2*np.sqrt(np.abs(x))
    r += (20.0*np.sin(6.0*x*np.pi) + 20.0*np.sin(2.0*x*np.pi))*2.0/3.0
    r += (20.0*np.sin(y*np.pi) + 40.0*np.sin(y/3.0*np.pi))*2.0/3.0
    r += (160.0*np.sin(y/12.0*np.pi) + 320.0*np.sin(y*np.pi/30.0))*2.0/3.0
    return r

def _tlon(x, y):
    r = 300.0 + x + 2.0*y + 0.1*x*x + 0.1*x*y + 0.1*np.sqrt(np.abs(x))
    r += (20.0*np.sin(6.0*x*np.pi) + 20.0*np.sin(2.0*x*np.pi))*2.0/3.0
    r += (20.0*np.sin(x*np.pi) + 40.0*np.sin(x/3.0*np.pi))*2.0/3.0
    r += (150.0*np.sin(x/12.0*np.pi) + 300.0*np.sin(x/30.0*np.pi))*2.0/3.0
    return r

def wgs2gcj(lon, lat):
    a, ee = 6378245.0, 0.00669342162296594323
    dlat = _tlat(lon-105.0, lat-35.0); dlon = _tlon(lon-105.0, lat-35.0)
    radlat = lat/180.0*np.pi; magic = 1 - ee*np.sin(radlat)**2; sq = np.sqrt(magic)
    dlat = (dlat*180.0)/((a*(1-ee))/(magic*sq)*np.pi)
    dlon = (dlon*180.0)/(a/sq*np.cos(radlat)*np.pi)
    return lon+dlon, lat+dlat

def gcj2wgs(lon, lat, iters=8):
    wlon, wlat = np.array(lon, dtype=float), np.array(lat, dtype=float)
    for _ in range(iters):
        glon, glat = wgs2gcj(wlon, wlat)
        wlon += np.asarray(lon) - glon; wlat += np.asarray(lat) - glat
    return np.round(wlon, 6), np.round(wlat, 6)

def tf(x, y, z=None):
    lo, la = gcj2wgs(x, y); return lo, la

def sha(path): return hashlib.sha256(open(path,'rb').read()).hexdigest()

def geom_area_km2(g):
    polys = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
    tot = 0.0
    for p in polys:
        c = p.representative_point(); tot += p.area*(111.32*math.cos(math.radians(c.y)))*110.574
    return tot

def polygon_parts(geom):
    out = []
    for g in (geom.geoms if hasattr(geom,'geoms') else [geom]):
        if g.geom_type == 'Polygon' and not g.is_empty: out.append(g)
        elif hasattr(g,'geoms'): out.extend(polygon_parts(g))
    return out

def cleanup(g):
    repaired = False
    if not g.is_valid:
        repaired = True; g = make_valid(g)
        parts = polygon_parts(g)
        if parts: g = unary_union(parts)
    return g, repaired

def inspect(geom, label):
    errs=[]; warnings=[]; polys=polygon_parts(geom); holes=verts=rings=0
    if not polys: errs.append('no_polygon_parts')
    for pi,p in enumerate(polys):
        for ri,r in enumerate([p.exterior]+list(p.interiors)):
            rings+=1; verts+=len(r.coords)
            if ri>0: holes+=1
            c=list(r.coords)
            if len(c)<4: errs.append('%s[p%d r%d]ring_points_lt_4:%d'%(label,pi,ri,len(c)))
            if tuple(c[0])!=tuple(c[-1]): errs.append('%s[p%d r%d]ring_not_closed'%(label,pi,ri))
            d=Polygon(c)
            if not d.is_valid: errs.append('%s[p%d r%d]ring_invalid'%(label,pi,ri))
            if abs(d.area)<=1e-12: errs.append('%s[p%d r%d]ring_zero_area'%(label,pi,ri))
    if not geom.is_valid: errs.append(label+':geom_invalid_topology')
    area=geom_area_km2(geom)
    if area<=0.01: errs.append(label+':geom_area_degenerate')
    return {'type':geom.geom_type,'polygons':len(polys),'rings':rings,'holes':holes,'vertices':verts,'valid':bool(geom.is_valid),'area_km2':round(area,1),'errors':errs,'warnings':warnings,'bounds_wgs84':[round(v,6) for v in geom.bounds]}

raw_outline=os.path.join(RAW,'530000.json'); raw_full=os.path.join(RAW,'530000_full.json')
outline_j=json.load(open(raw_outline,encoding='utf-8')); full_j=json.load(open(raw_full,encoding='utf-8'))
method='DataV GeoAtlas GCJ-02 raw bytes kept untouched; standard iterative GCJ-02->WGS-84 inverse (8 iterations, residual <1e-9 deg); shapely.geometry.shape -> shapely.ops.transform -> shapely.geometry.mapping; holes and MultiPolygon preserved'
rep={'generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'method':method,'sources':{
 'province_outline':{'url':'https://geo.datav.aliyun.com/areas_v3/bound/530000.json','rawFile':'raw/530000.json','rawSha256':sha(raw_outline),'rawBytes':os.path.getsize(raw_outline),'coordSysRaw':'GCJ-02'},
 'province_full':{'url':'https://geo.datav.aliyun.com/areas_v3/bound/530000_full.json','rawFile':'raw/530000_full.json','rawSha256':sha(raw_full),'rawBytes':os.path.getsize(raw_full),'coordSysRaw':'GCJ-02'}},'province':{},'prefectures':[],'conversionResiduals':{}}

ofeat=outline_j['features'][0]; g_raw=shape(ofeat['geometry']); g_wgs=transform(tf,g_raw); g_wgs,prov_repaired=cleanup(g_wgs)
pinfo=inspect(g_wgs,'province'); pinfo.update({'name':ofeat['properties'].get('name'),'adcode':str(ofeat['properties'].get('adcode')),'repaired':prov_repaired})
rep['province']=pinfo
# conversion residual check: inverse-convert WGS -> GCJ vs raw GCJ
g0=polygon_parts(g_wgs)[0]; r0=polygon_parts(g_raw)[0]
sample=list(g0.exterior.coords)[:200]; glon,glat=wgs2gcj(np.array([p[0] for p in sample]),np.array([p[1] for p in sample]))
raws=list(r0.exterior.coords)[:len(sample)]
dlon=max(abs(glon[i]-raws[i][0]) for i in range(len(sample))); dlat=max(abs(glat[i]-raws[i][1]) for i in range(len(sample)))
rep['conversionResiduals']={'roundTripMaxLonDeg':dlon,'roundTripMaxLatDeg':dlat,'approxMeters':round(max(dlon,dlat)*111320,4),'samples':len(sample)}
print('province',pinfo['type'],'polys',pinfo['polygons'],'holes',pinfo['holes'],'verts',pinfo['vertices'],'area',pinfo['area_km2'],'valid',pinfo['valid'],'err',pinfo['errors'][:2],'resid_m',rep['conversionResiduals']['approxMeters'])
pout={'type':'FeatureCollection','name':'yunnan_province_wgs84','source':rep['sources']['province_outline'],'conversion':method,'features':[{'type':'Feature','properties':{'name':pinfo['name'],'adcode':pinfo['adcode']},'geometry':mapping(g_wgs)}]}
json.dump(pout,open(os.path.join(GEO,'yunnan_outline_wgs84.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))

prefs=[]; all_valid=True
for f in full_j['features']:
    pr=f['properties']; g,repaired=cleanup(transform(tf,shape(f['geometry'])))
    info=inspect(g,str(pr.get('name'))); info.update({'name':pr.get('name'),'adcode':str(pr.get('adcode')),'repaired':repaired})
    if info['errors']: all_valid=False
    rep['prefectures'].append(info)
    prefs.append({'type':'Feature','properties':{'name':pr.get('name'),'adcode':str(pr.get('adcode'))},'geometry':mapping(g)})
    cj=os.path.join(GEO,'cities_wgs84',str(pr.get('adcode'))+'.json')
    json.dump({'type':'FeatureCollection','name':'yunnan_prefecture_wgs84','source':rep['sources']['province_full'],'conversion':method,'features':[prefs[-1]]},open(cj,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    print('  pref',pr.get('adcode'),pr.get('name'),info['type'],'polys',info['polygons'],'holes',info['holes'],'area',info['area_km2'],'valid',info['valid'],'repaired',repaired,'err',info['errors'][:1])
fullout={'type':'FeatureCollection','name':'yunnan_prefectures_wgs84','source':rep['sources']['province_full'],'conversion':method,'features':prefs}
json.dump(fullout,open(os.path.join(GEO,'yunnan_full_wgs84.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))

pref_union=unary_union([shape(f['geometry']).buffer(0) for f in prefs]).buffer(0)
pu=inspect(pref_union,'prefectures_union'); rep['prefecturesUnion']=pu
sum_area=sum(p['area_km2'] for p in rep['prefectures'])
symdiff=pref_union.symmetric_difference(g_wgs.buffer(0))
sd_area=geom_area_km2(symdiff) if not symdiff.is_empty else 0.0
rep['areaChecks']={'provinceAreaKm2':pinfo['area_km2'],'sumOfPrefectureAreasKm2':round(sum_area,1),'prefecturesUnionAreaKm2':pu['area_km2'],'sumVsProvincePct':round((sum_area-pinfo['area_km2'])/pinfo['area_km2']*100,4),'unionVsProvincePct':round((pu['area_km2']-pinfo['area_km2'])/pinfo['area_km2']*100,4),'unionProvinceSymmetricDiffKm2':round(sd_area,2),'officialReferenceAreaKm2':394100,'provinceWithinReasonableRange':340000<=pinfo['area_km2']<=430000,'prefectureCount':len(rep['prefectures']),'prefectureCountExpected':16,'allValid':all_valid and not pinfo['errors'] and not pu['errors'] and len(rep['prefectures'])==16 and abs((pu['area_km2']-pinfo['area_km2'])/pinfo['area_km2'])<0.01}
rep['outputs']={'outline':'yunnan_outline_wgs84.json','full':'yunnan_full_wgs84.json','citiesDir':'cities_wgs84'}
json.dump(rep,open(os.path.join(GEO,'boundary_report.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('areaChecks',json.dumps(rep['areaChecks'],ensure_ascii=False))
print('union area',pu['area_km2'],'valid',pu['valid'],'err',pu['errors'][:2])
if not rep['areaChecks']['allValid']: sys.exit(2)
