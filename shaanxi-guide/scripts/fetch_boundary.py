# -*- coding: utf-8 -*-
"""Fetch DataV Shaanxi boundary raw bytes (GCJ-02) and derive WGS-84 GeoJSON with Shapely."""
import json, os, hashlib, math, datetime, sys
import numpy as np, requests
from shapely.geometry import shape, mapping
from shapely import transform as shp_transform
from shapely.ops import unary_union
from shapely.validation import make_valid
def clean_polygonal(g):
    if g.is_valid: return g, False
    v = make_valid(g); polys = []
    geoms = list(v.geoms) if v.geom_type == 'GeometryCollection' else [v]
    for p in geoms:
        if p.geom_type == 'Polygon' and p.area > 0: polys.append(p)
        elif p.geom_type == 'MultiPolygon': polys.extend([q for q in p.geoms if q.area > 0])
    out = unary_union(polys)
    return out, True

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'data', 'raw', 'boundary')
OUT = os.path.join(BASE, 'data', 'boundary')
os.makedirs(RAW, exist_ok=True); os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36'}
SRC = {
  'province_full': ('https://geo.datav.aliyun.com/areas_v3/bound/610000_full.json', 'datav-610000-full.json'),
  'province': ('https://geo.datav.aliyun.com/areas_v3/bound/610000.json', 'datav-610000.json'),
}

def fetch(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return open(path, 'rb').read(), 'cached'
    r = requests.get(url, headers=UA, timeout=60); r.raise_for_status()
    open(path, 'wb').write(r.content)
    return r.content, 'downloaded'

def sha(b): return hashlib.sha256(b).hexdigest()

# --- standard GCJ-02 -> WGS-84 inverse (iterative, numpy-vectorised) ---
A = 6378245.0; EE = 0.00669342162296594323; PI = np.pi
def _tlat(x, y):
    r = -100.0 + 2.0*x + 3.0*y + 0.2*y*y + 0.1*x*y + 0.2*np.sqrt(np.abs(x))
    r += (20.0*np.sin(6.0*x*PI) + 20.0*np.sin(2.0*x*PI)) * 2.0/3.0
    r += (20.0*np.sin(y*PI) + 40.0*np.sin(y/3.0*PI)) * 2.0/3.0
    r += (160.0*np.sin(y/12.0*PI) + 320*np.sin(y*PI/30.0)) * 2.0/3.0
    return r
def _tlng(x, y):
    r = 300.0 + x + 2.0*y + 0.1*x*x + 0.1*x*y + 0.1*np.sqrt(np.abs(x))
    r += (20.0*np.sin(6.0*x*PI) + 20.0*np.sin(2.0*x*PI)) * 2.0/3.0
    r += (20.0*np.sin(x*PI) + 40.0*np.sin(x/3.0*PI)) * 2.0/3.0
    r += (150.0*np.sin(x/12.0*PI) + 300.0*np.sin(x/30.0*PI)) * 2.0/3.0
    return r
def _delta(lng, lat):
    dlat = _tlat(lng-105.0, lat-35.0); dlng = _tlng(lng-105.0, lat-35.0)
    rad = lat/180.0*PI; mag = np.sin(rad); mag = 1 - EE*mag*mag; sq = np.sqrt(mag)
    dlat = (dlat*180.0) / ((A*(1-EE)) / (mag*sq) * PI)
    dlng = (dlng*180.0) / (A/sq*np.cos(rad)*PI)
    return dlng, dlat

def gcj2wgs_arr(coords):
    arr = np.asarray(coords, dtype=float).copy()
    lon = arr[:, 0].copy(); lat = arr[:, 1].copy()
    wlng = lon.copy(); wlat = lat.copy()
    for _ in range(12):
        dlng, dlat = _delta(wlng, wlat)
        wlng = lon - dlng; wlat = lat - dlat
    # verify residual
    dlng, dlat = _delta(wlng, wlat)
    res = float(np.max(np.abs((wlng + dlng) - lon)) + np.max(np.abs((wlat + dlat) - lat)))
    arr[:, 0] = wlng; arr[:, 1] = wlat
    return arr, res

def ring_stats(geom):
    rings = []
    polys = list(geom.geoms) if geom.geom_type == 'MultiPolygon' else [geom]
    for p in polys:
        rings.append(p.exterior); rings.extend(list(p.interiors))
    return {
      'polygons': len(polys), 'rings': len(rings), 'holes': sum(len(p.interiors) for p in polys),
      'min_ring_points': min(len(r.coords) for r in rings),
      'min_ring_area': min(r.area if hasattr(r,'area') else 0 for r in [__import__('shapely').geometry.Polygon(r) for r in rings]),
      'valid': bool(geom.is_valid), 'area_deg2': geom.area,
      'bounds': [round(v, 6) for v in geom.bounds],
    }

report = {'generatedAt': datetime.datetime.now().isoformat(), 'source': 'DataV areas_v3 (GCJ-02 raw preserved)', 'files': {}}
_pb, _ = fetch(SRC['province'][0], os.path.join(RAW, SRC['province'][1]))
prov_raw = shape(json.loads(_pb.decode('utf-8'))['features'][0]['geometry'])
city_bytes, how = fetch(SRC['province_full'][0], os.path.join(RAW, SRC['province_full'][1]))
report['files']['province'] = {'url': SRC['province'][0], 'path': 'data/raw/boundary/'+SRC['province'][1], 'sha256': sha(open(os.path.join(RAW, SRC['province'][1]),'rb').read())}
report['files']['cities'] = {'url': SRC['province_full'][0], 'path': 'data/raw/boundary/'+SRC['province_full'][1], 'sha256': sha(city_bytes), 'fetch': how}
cities_gcj = json.loads(city_bytes.decode('utf-8'))
print('province raw type', prov_raw.geom_type, 'cities', len(cities_gcj['features']))

# province: union of city geometry is the true province; also transform 610000.json and compare
prov_city_gcj = unary_union([shape(f['geometry']) for f in cities_gcj['features']])

def conv(g):
    maxres = [0.0]
    def f(c):
        out, res = gcj2wgs_arr(c); maxres[0] = max(maxres[0], res); return out
    g2 = shp_transform(g, f)
    g2, repaired = clean_polygonal(g2)
    print('  conv', g.geom_type, '->', g2.geom_type, 'repaired=', repaired, 'valid=', g2.is_valid)
    return g2, maxres[0]

prov_from_city_wgs, res1 = conv(prov_city_gcj)
prov_outline_wgs, res2 = conv(prov_raw)
cities_out = []
for f in cities_gcj['features']:
    g, res = conv(shape(f['geometry']))
    props = f['properties']
    cities_out.append({'type':'Feature','properties':{'adcode':props.get('adcode'),'name':props.get('name'),'center_gcj02':props.get('center'),'centroid_gcj02':props.get('centroid')},'geometry':mapping(g)})
    report.setdefault('cities',[]).append({'adcode':props.get('adcode'),'name':props.get('name'),'wgs84':ring_stats(g),'max_residual_deg':res})

# province output: prefer the 610000 province outline (official province feature), record union diff vs cities union
diff = prov_outline_wgs.symmetric_difference(prov_from_city_wgs)
union_ratio = diff.area / prov_outline_wgs.area
report['province'] = {'wgs84': ring_stats(prov_outline_wgs), 'max_residual_deg': res2}
report['province_source'] = 'areas_v3/bound/610000.json (province feature)'
report['city_union'] = ring_stats(prov_from_city_wgs)
report['union_check'] = {'symmetric_diff_area_deg2': diff.area, 'province_area_deg2': prov_outline_wgs.area, 'symdiff_ratio': union_ratio, 'city_area_sum_deg2': sum(shape(c['geometry']).area for c in cities_out), 'city_overlap_check': 'pairwise overlaps measured below'}
ov = 0.0
gs = [shape(c['geometry']) for c in cities_out]
for i in range(len(gs)):
    for j in range(i+1, len(gs)):
        a = gs[i].intersection(gs[j]).area
        if a > 0: ov += a
report['union_check']['pairwise_overlap_area_deg2'] = ov
report['union_check']['passed'] = bool(union_ratio < 0.01 and ov < 1e-6 and all(c['wgs84']['valid'] and c['wgs84']['min_ring_points'] >= 4 for c in report['cities']) and report['province']['wgs84']['valid'])
report['union_check']['note'] = 'province outline from DataV 610000.json vs union of 10 prefecture cities from 610000_full.json; both transformed independently GCJ-02 -> WGS-84 (12 fixed-point iterations)'

wgs_prov = {'type':'FeatureCollection','name':'shaanxi_province_wgs84','features':[{'type':'Feature','properties':{'adcode':610000,'name':'陕西省','source':'DataV 610000.json','crs':'WGS84 (iteratively converted from GCJ-02)'},'geometry':mapping(prov_outline_wgs)}]}
wgs_cities = {'type':'FeatureCollection','name':'shaanxi_cities_wgs84','features':cities_out}
p1 = os.path.join(OUT,'shaanxi-province-wgs84.geojson'); p2 = os.path.join(OUT,'shaanxi-cities-wgs84.geojson')
json.dump(wgs_prov, open(p1,'w',encoding='utf-8'), ensure_ascii=False)
json.dump(wgs_cities, open(p2,'w',encoding='utf-8'), ensure_ascii=False)
report['outputs'] = {'province': {'path':'data/boundary/shaanxi-province-wgs84.geojson','sha256':sha(open(p1,'rb').read()),'bytes':os.path.getsize(p1)}, 'cities': {'path':'data/boundary/shaanxi-cities-wgs84.geojson','sha256':sha(open(p2,'rb').read()),'bytes':os.path.getsize(p2)}}
json.dump(report, open(os.path.join(OUT,'boundary-report.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({'province':report['province'],'union':report['union_check'],'cities':[(c['name'],c['wgs84']['polygons'],c['wgs84']['rings'],c['wgs84']['holes'],c['wgs84']['valid'],c['wgs84']['min_ring_points']) for c in report['cities']]}, ensure_ascii=False))
