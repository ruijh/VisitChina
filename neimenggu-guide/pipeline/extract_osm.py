"""OSM MVT XYZ -> WGS84. No raw Mercator metre coordinates in output."""
import json,hashlib,datetime
from collections import defaultdict
from pathlib import Path
import mapbox_vector_tile
import time
from shapely.geometry import shape,mapping,Polygon,MultiPolygon,LineString,Point
from shapely.ops import unary_union,linemerge
from http_utils import ROOT,sha256_bytes
from coordinate import tile_to_lng_lat

FC=json.loads((ROOT/'data/boundary-wgs84.json').read_text(encoding='utf-8'))
province_polys,province=[],[]
for f in FC['features']:
    polys=[]
    rings=f['geometry']['coordinates']
    if f['geometry']['type']=='Polygon': rings=[rings]
    for poly in rings:
        p=Polygon(poly[0],poly[1:]); polys.append(p); province_polys.append(p)
    province.extend(polys)
boundary=unary_union(province_polys)
REGION=json.loads((ROOT/'data/region.json').read_text(encoding='utf-8'))
major=set(REGION['majorRivers'])
ledger=json.loads((ROOT/'data/tiles/ledger.json').read_text(encoding='utf-8'))
items=[r for r in ledger['items'] if r['kind']=='osm' and r.get('status')=='downloaded_pending_extract']
if len(items)!=sum(1 for r in ledger['items'] if r['kind']=='osm' and r.get('bytes',0)>0):
    raise RuntimeError('MVT ledger mismatch, rerun fetch after all failures are resolved')

lines=[]; lakes=[]; points=[]; counts=defaultdict(int)
provenance=set(); decode_failures=[]
started=time.time()
for tileIndex,rec in enumerate(items):
    if tileIndex%100==0:print("OSM tile",tileIndex,"seconds",round(time.time()-started),flush=True)
    path=ROOT/rec['file']
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=rec['sha256']: raise ValueError('MVT SHA mismatch '+rec['file'])
    try:
        decoded=mapbox_vector_tile.decode(data,default_options={'y_coord_down':True,'geojson':True})
        # Decode once more without geojson, then correctly project each tile-local coordinate.
    except Exception as e:
        decode_failures.append({'file':rec['file'],'error':repr(e)}); continue
    for layer,body in decoded.items():
        if layer not in ('water','waterway','place','mountain_peak'): continue
        for f in body['features']:
            g=f['geometry']; tags=f['properties']; name=tags.get('name') or tags.get('name:zh')
            extent=body['extent']
            def convert(geom):
                typ=geom['type']; cs=geom['coordinates']
                def pt(c):
                    lon,lat=tile_to_lng_lat(rec['x']+float(c[0])/extent,rec['y']+float(c[1])/extent,rec['z'])
                    return (lon,lat)
                if typ=='Point': return {'type':typ,'coordinates':pt(cs)}
                if typ=='MultiPoint': return {'type':typ,'coordinates':[pt(c) for c in cs]}
                if typ=='LineString': return {'type':typ,'coordinates':[pt(c) for c in cs]}
                if typ=='MultiLineString': return {'type':typ,'coordinates':[[pt(c) for c in line] for line in cs]}
                if typ=='Polygon': return {'type':typ,'coordinates':[[pt(c) for c in ring] for ring in cs]}
                if typ=='MultiPolygon': return {'type':typ,'coordinates':[[[pt(c) for c in ring] for ring in poly] for poly in cs]}
                return None
            geom=convert(g)
            if geom is None: continue
            counts[layer]+=1
            try:
                shp=shape(geom)
                if layer=='waterway' and name in major and shp.geom_type in ('LineString','MultiLineString'):
                    for x in ([shp] if shp.geom_type=='LineString' else shp.geoms):
                        lines.append({'name':name,'geometry':mapping(x.intersection(boundary)),'sourceTile':rec['file']})
                elif layer=='water' and shp.geom_type in ('Polygon','MultiPolygon'):
                    clipped=shp.buffer(0).intersection(boundary)
                    if not clipped.is_empty and clipped.area>.003:
                        lakes.append({'name':name or '未命名水域','area':clipped.area,'geometry':mapping(clipped),'sourceTile':rec['file']})
                elif layer=='place' and shp.geom_type=='Point':
                    cls=tags.get('class') or tags.get('type') or tags.get('place')
                    if name and boundary.contains(shp) and cls in ('city','town'):
                        points.append({'name':name,'level':1 if cls=='city' else 2,'lng':shp.x,'lat':shp.y,'class':cls,'sourceTile':rec['file'],'osmId':f.get('id')})
                elif layer=='mountain_peak' and shp.geom_type=='Point' and name and boundary.contains(shp):
                    points.append({'name':name,'level':3,'lng':shp.x,'lat':shp.y,'class':'peak','ele':tags.get('ele'),'sourceTile':rec['file'],'osmId':f.get('id')})
            except Exception as e:
                decode_failures.append({'file':rec['file'],'layer':layer,'error':repr(e)})

def unique(items):
    seen={}
    for r in items:
        key=(r.get('name'),r.get('class'),round(r['lng'],6),round(r['lat'],6))
        seen[key]=r
    return list(seen.values())
# Keep actual WGS84 point list separate; no invented administrative markers from region.json.
cities=unique([r for r in points if r['class']!='peak'])
peaks=unique([r for r in points if r['class']=='peak'])
# Conflate crossing-tile line duplicates geometrically, never translate to supplied 'administrativeSeats'.
grouped=[]
for name in major:
    geometries=[shape(r['geometry']) for r in lines if r['name']==name and not shape(r['geometry']).is_empty]
    if not geometries: continue
    merged=unary_union(geometries)
    ls=[merged] if merged.geom_type=='LineString' else list(merged.geoms)
    gls=[]
    for g in ls:
        if g.geom_type=='LineString' and g.length>.04:
            gls.append([[round(x,7),round(y,7)] for x,y in g.coords])
    grouped.append({'name':name,'lines':gls,'tier':1 if name in ('黄河','额尔古纳河','黑龙江','嫩江','西辽河') else 2,'source':'OpenFreeMap OSM waterway; XYZ global inverse Web Mercator; clipped to DataV-derived boundary'})
lake_unique=[]
seen=set()
for p in sorted(lakes,key=lambda q:q['area'],reverse=True):
    geom=shape(p['geometry'])
    if not p['name'] or p['name']=='未命名水域': continue
    if p['name'] in seen: continue
    if not geom.is_empty:
        rp=geom.representative_point()
        seen.add(p['name'])
        lake_unique.append({'name':p['name'],'lng':rp.x,'lat':rp.y,'areaDeg2':p['area'],'sourceTile':p['sourceTile']})
OUTPUT={'type':'FeatureCollection','datum':'WGS84','source':'OpenFreeMap z10 raw Planet VectorTiles; local coords interpreted at feature extent then converted using inverse XYZ WebMercator','featureCount':len(items),'decodeFailures':decode_failures,'cities':cities,'peaks':peaks,'lakes':lake_unique,'rivers':grouped,'boundaryDerivedProvince':[mapping(p) for p in province]}
(ROOT/'data/osm-wgs84.json').write_text(json.dumps(OUTPUT,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
summary={'inputTiles':len(items),'layersCounts':dict(counts),'cities':len(cities),'peaks':len(peaks),'lakes':len(lake_unique),'majorRiversPresent':list(major.intersection(r['name'] for r in grouped)),'decodeFailures':decode_failures,'sha256':sha256_bytes((ROOT/'data/osm-wgs84.json').read_bytes())}
(ROOT/'research/osm-decode-report.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
