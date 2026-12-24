# -*- coding: utf-8 -*-
"""Decode real OpenFreeMap MVT z10 tiles, expand to WGS-84 using actual z/x/y+extent, clip to Shaanxi province, validate."""
import os, json, math, datetime, sys, time
import mapbox_vector_tile as mvt
from shapely.geometry import shape, mapping
from shapely.ops import transform as opstransform, unary_union
from shapely.validation import make_valid

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z = 10; N = float(1 << Z)
WANTED = ['place','water','waterway','water_name','mountain_peak','park']
SIMP_TOL = 0.0006
PLACE_KEEP = {'city','town','village','county','state','province','suburb','quarter'}   # ~55 m, keep geodata compact for offline single HTML
ROUND = 5

prov_fc = json.load(open(os.path.join(BASE,'data','boundary','shaanxi-province-wgs84.geojson'),encoding='utf-8'))
PROV = shape(prov_fc['features'][0]['geometry'])
PROV_BUF = PROV.buffer(0.0015)
cities_fc = json.load(open(os.path.join(BASE,'data','boundary','shaanxi-cities-wgs84.geojson'),encoding='utf-8'))
CITY_POLYS = {f['properties']['name']: shape(f['geometry']) for f in cities_fc['features']}
man = json.load(open(os.path.join(BASE,'data','osm','osm-download-manifest.json'),encoding='utf-8'))
tiles = [t for t in man['tiles'] if t.get('ok')]
print('tiles ok', len(tiles))

def expand_ring(ring, tx, ty, extent):
    out = []; ex = float(extent)
    for px, py in ring:
        lon = (tx + px / ex) / N * 360.0 - 180.0
        g = math.pi * (1.0 - 2.0 * (ty + py / ex) / N)
        lat = math.degrees(math.atan(math.sinh(g)))
        out.append((round(lon, ROUND), round(lat, ROUND)))
    return out

def expand_geom(g, tx, ty, extent):
    t = g['type']; c = g['coordinates']
    if t == 'Point': return {'type':'Point','coordinates':expand_ring([c], tx, ty, extent)[0]}
    if t == 'MultiPoint': return {'type':'MultiPoint','coordinates':expand_ring(c, tx, ty, extent)}
    if t == 'LineString': return {'type':'LineString','coordinates':expand_ring(c, tx, ty, extent)}
    if t == 'MultiLineString': return {'type':'MultiLineString','coordinates':[expand_ring(r, tx, ty, extent) for r in c]}
    if t == 'Polygon': return {'type':'Polygon','coordinates':[expand_ring(r, tx, ty, extent) for r in c]}
    if t == 'MultiPolygon': return {'type':'MultiPolygon','coordinates':[[expand_ring(r, tx, ty, extent) for r in p] for p in c]}
    raise ValueError('unknown geom '+t)

def polys_only(g):
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [g] if g.area > 0 else []
    if g.geom_type == 'MultiPolygon': return [p for p in g.geoms if p.area > 0]
    if g.geom_type == 'GeometryCollection':
        r = []
        for x in g.geoms: r.extend(polys_only(x))
        return r
    return []

def lines_only(g):
    if g.is_empty: return []
    if g.geom_type in ('LineString','LinearRing'): return [g] if g.length > 0 else []
    if g.geom_type in ('MultiLineString','GeometryCollection'):
        r = []
        for x in g.geoms: r.extend(lines_only(x))
        return r
    return []

def clean_props(p):
    out = {}
    for k, v in p.items():
        if isinstance(v, (str, int, float, bool)):
            if isinstance(v, str) and len(v) > 48: v = v[:48]
            out[k] = v
    return out

keep = {k: [] for k in WANTED}
stats = {k: {'raw':0,'kept':0,'outside':0,'clipped':0} for k in WANTED}
t0 = time.time(); outside_ratio_max = 0.0; nfail = 0
for ti, t in enumerate(tiles):
    p = os.path.join(BASE, t['path'])
    try:
        data = open(p,'rb').read()
        dec = mvt.decode(data, y_coord_down=True)
    except Exception as e:
        nfail += 1; print('decode fail', t['x'], t['y'], repr(e)[:120]); continue
    tx, ty = t['x'], t['y']
    for layer in WANTED:
        if layer not in dec: continue
        L = dec[layer]; extent = L.get('extent', 4096) or 4096
        for feat in L.get('features', []):
            g = feat.get('geometry')
            if not g or not g.get('coordinates'): continue
            stats[layer]['raw'] += 1
            props = clean_props(feat.get('properties', {}))
            gj = expand_geom(g, tx, ty, extent)
            try:
                shp = shape(gj)
                if not shp.is_valid: shp = make_valid(shp)
            except Exception:
                continue
            if not shp.intersects(PROV_BUF):
                stats[layer]['outside'] += 1; continue
            gt = shp.geom_type
            if layer in ('water','park') and gt in ('Polygon','MultiPolygon'):
                parts = polys_only(shp.intersection(PROV))
                geoms = []
                for q in parts:
                    q = q.simplify(SIMP_TOL, preserve_topology=True)
                    if q.is_valid and q.area > 1e-7: geoms.append(q)
                if not geoms: stats[layer]['outside'] += 1; continue
                if len(geoms) > 1:
                    u = unary_union(geoms); parts2 = polys_only(u)
                    geom = parts2[0] if len(parts2)==1 else u
                else: geom = geoms[0]
                # residue check: fraction outside province (allow tiny numerical boundary tolerance)
                out_area = geom.difference(PROV_BUF).area; ratio = out_area / max(geom.area, 1e-12)
                outside_ratio_max = max(outside_ratio_max, ratio)
                rec = {'name': props.get('name') or props.get('name:zh') or '', 'cls': props.get('class',''), 'sub': props.get('subclass',''), 'props': props, 'geom': mapping(geom)}
            elif layer == 'waterway':
                parts = lines_only(shp.intersection(PROV_BUF))
                if not parts: stats[layer]['outside'] += 1; continue
                parts = [x for q in parts if q.length > 0.001 for x in lines_only(q.simplify(SIMP_TOL).intersection(PROV)) if x.length > 0.0005]
                if not parts: stats[layer]['outside'] += 1; continue
                u = unary_union(parts)
                out_len = u.difference(PROV_BUF).length; ratio = out_len / max(u.length, 1e-12)
                outside_ratio_max = max(outside_ratio_max, ratio)
                rec = {'name': props.get('name') or props.get('name:zh') or '', 'cls': props.get('class',''), 'props': props, 'geom': mapping(u)}
            elif layer in ('place','mountain_peak','park'):
                if layer == 'place' and props.get('class') not in PLACE_KEEP:
                    stats[layer]['filtered'] = stats[layer].get('filtered',0) + 1; continue
                if gt not in ('Point','MultiPoint'): 
                    pts = [shp.representative_point()] if shp.geom_type != 'Point' else [shp]
                else: pts = [shp] if gt == 'Point' else list(shp.geoms)
                for pt in pts:
                    if not PROV_BUF.contains(pt): continue
                    if not props.get('name') and not props.get('name:zh'): continue
                    rec = {'name': props.get('name') or props.get('name:zh') or '', 'name_zh': props.get('name:zh') or props.get('name') or '', 'cls': props.get('class',''), 'sub': props.get('subclass',''), 'props': props, 'lon': round(pt.x,5), 'lat': round(pt.y,5)}
                    if layer == 'mountain_peak':
                        rec['ele'] = props.get('ele'); rec['rank'] = props.get('rank')
                    keep[layer].append(rec); stats[layer]['kept'] += 1
                continue
            else:  # water_name
                if gt in ('Point',): pts = [shp]
                elif gt == 'MultiPoint': pts = list(shp.geoms)
                else:
                    c = shp.representative_point(); pts = [c] if PROV_BUF.contains(c) else []
                for pt in pts:
                    if not PROV_BUF.contains(pt): continue
                    rec = {'name': props.get('name') or props.get('name:zh') or '', 'cls': props.get('class',''), 'props': props, 'lon': round(pt.x,5), 'lat': round(pt.y,5)}
                    keep[layer].append(rec); stats[layer]['kept'] += 1
                continue
            keep[layer].append(rec); stats[layer]['kept'] += 1
    if (ti+1) % 100 == 0: print('  processed', ti+1, '/', len(tiles), round(time.time()-t0,1), 's', flush=True)

# dedupe water/waterway identical names+geom centroid (tile-edge duplicated features)
def dedupe(layer):
    seen = set(); out = []
    for r in keep[layer]:
        g = r.get('geom'); key = None
        if g:
            shp = shape(g); c = shp.centroid
            key = (r['name'], r['cls'], round(c.x,3), round(c.y,3), g['type'], round(shp.area,5) if 'Poly' in g['type'] else round(shp.length,4))
        else:
            key = (r['name'], r['cls'], r.get('lon'), r.get('lat'))
        if key in seen: continue
        seen.add(key); out.append(r)
    return out
for layer in ('water','waterway','park','place','water_name','mountain_peak'):
    before = len(keep[layer]); keep[layer] = dedupe(layer); print(layer,'raw',stats[layer]['raw'],'kept',before,'deduped',len(keep[layer]),'outside-dropped',stats[layer]['outside'])

# --- validation: known city coordinates must land on matching places inside matching city polygons ---
CITIES = [('西安','西安市',108.9402,34.3416),('铜川','铜川市',108.9452,34.8967),('宝鸡','宝鸡市',107.2371,34.3614),('咸阳','咸阳市',108.7089,34.3296),('渭南','渭南市',109.5100,34.4999),('延安','延安市',109.4898,36.5853),('汉中','汉中市',107.0238,33.0677),('榆林','榆林市',109.7346,38.2853),('安康','安康市',109.0293,32.6849),('商洛','商洛市',109.9402,33.8683)]
places = keep['place']
checks = []
for short, full, lon, lat in CITIES:
    from shapely.geometry import Point
    pt = Point(lon, lat)
    in_poly = bool(CITY_POLYS[full].buffer(0.002).contains(pt))
    cands = [p for p in places if short in (p.get('name') or '') or short in (p.get('name_zh') or '')]
    best = min(cands, key=lambda p: (p['lon']-lon)**2 + (p['lat']-lat)**2) if cands else None
    dist_km = None
    if best:
        dx = (best['lon']-lon)*111.32*math.cos(math.radians(lat)); dy = (best['lat']-lat)*110.57
        dist_km = round(math.hypot(dx, dy), 2)
    checks.append({'city': short, 'center': [lon, lat], 'inCityPolygon': in_poly, 'nearestPlace': best['name'] if best else None, 'nearestPlaceClass': best['cls'] if best else None, 'distKm': dist_km, 'ok': bool(in_poly and best and dist_km is not None and dist_km <= 12)})

max_ele = max([float(r['ele']) for r in keep['mountain_peak'] if r.get('ele') not in (None,'') and str(r.get('ele')).replace('.','',1).isdigit()] or [0])
report = {
 'generatedAt': datetime.datetime.now().isoformat(),
 'source': 'OpenFreeMap planet vector tiles (OpenMapTiles v3.16.0 schema, OpenStreetMap data)',
 'tilejsonVersion': man['tilejson']['version'], 'tileTemplate': man['tileTemplate'], 'zoom': Z,
 'decoder': 'mapbox_vector_tile.decode(tile, y_coord_down=True); lon=(tx+px/extent)/2^z*360-180; lat=deg(atan(sinh(pi*(1-2*(ty+py/extent)/2^z))))',
 'clipping': {'method':'Shapely intersection with WGS-84 province polygon (data/boundary/shaanxi-province-wgs84.geojson)','simplifyToleranceDeg':SIMP_TOL,'coordRoundDecimals':ROUND},
 'tilesUsed': len(tiles), 'decodeFailures': nfail,
 'layers': {k: {'raw': stats[k]['raw'], 'kept': len(keep[k]), 'droppedOutsideProvince': stats[k]['outside'], 'filteredByClass': stats[k].get('filtered',0)} for k in WANTED},
 'residueCheck': {'outsideRatioMax': outside_ratio_max, 'passed': bool(outside_ratio_max < 1e-3), 'note': 'every output geometry is the intersection with / inside the Shaanxi province polygon; fragments of neighbouring provinces from border tiles were dropped'},
 'placeNameSample': [p['name'] for p in places][:12],
 'cityCoordinateChecks': checks, 'cityChecksPassed': all(c['ok'] for c in checks),
 'mountainPeakCount': len(keep['mountain_peak']), 'maxPeakEle': max_ele,
}
out = {'meta': {'generatedAt': report['generatedAt'], 'source': report['source'], 'zoom': Z, 'attribution': man['tilejson']['attribution']}, 'layers': keep}
op = os.path.join(BASE,'data','osm','osm-layers.json')
json.dump(out, open(op,'w',encoding='utf-8'), ensure_ascii=False, separators=(',',':'))
report['output'] = {'path':'data/osm/osm-layers.json','bytes':os.path.getsize(op)}
json.dump(report, open(os.path.join(BASE,'data','osm','osm-report.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('REPORT', json.dumps({'layers':report['layers'],'residue':report['residueCheck'],'cityPassed':report['cityChecksPassed'],'checks':[(c['city'],c['nearestPlace'],c['distKm']) for c in checks],'maxPeakEle':max_ele,'bytes':os.path.getsize(op),'secs':round(time.time()-t0,1)}, ensure_ascii=False))
