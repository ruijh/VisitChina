# -*- coding: utf-8 -*-
"""Decode OpenFreeMap z10 MVT (y_coord_down=True) -> WGS84, clip strictly to Yunnan, write GeoJSON layers + report."""
import os, sys, json, math, time, collections
import numpy as np
import mapbox_vector_tile as mvt
from shapely.geometry import shape, mapping, Point, Polygon, MultiPolygon, LineString, MultiLineString, GeometryCollection
from shapely.ops import transform, unary_union
from shapely import make_valid

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO=os.path.join(ROOT,'data','geo'); OSM=os.path.join(GEO,'osm'); TILES=os.path.join(OSM,'tiles')
WANT=['place','water','waterway','water_name','mountain_peak','park']
MAN=json.load(open(os.path.join(OSM,'tiles_manifest.json'),encoding='utf-8')); Z=MAN['zoom']; N=1<<Z
PROV=shape(json.load(open(os.path.join(GEO,'yunnan_outline_wgs84.json'),encoding='utf-8'))['features'][0]['geometry'])
PLACE_CLASSES={'city','town','village','county','state','province','suburb','hamlet','quarter','neighbourhood'}
PROP_KEYS=['name','name:zh','name:en','name:en','name:latin','class','subclass','ele','ele_ft','rank','capital','type','protection_title','population','intermittent']
TOL={'place':1e-4,'water':1e-4,'waterway':1e-4,'water_name':1e-4,'mountain_peak':1e-4,'park':1e-4}

def tf(t,ext):
    def f(x,y):
        gx=t['x']*ext+np.asarray(x,dtype=np.float64); gy=t['y']*ext+np.asarray(y,dtype=np.float64)
        lon=gx/(ext*N)*360.0-180.0
        lat=np.degrees(np.arctan(np.sinh(np.pi*(1.0-2.0*gy/(ext*N)))))
        return lon,lat
    return f

def area_km2(g):
    if g.is_empty: return 0.0
    parts=list(g.geoms) if hasattr(g,'geoms') else [g]; tot=0.0
    for p in parts:
        if p.geom_type not in ('Polygon','MultiPolygon'): continue
        c=p.representative_point(); tot+=p.area*(111.32*math.cos(math.radians(c.y)))*110.574
    return tot

def len_km(g):
    if g.is_empty: return 0.0
    parts=list(g.geoms) if hasattr(g,'geoms') else [g]; c=g.representative_point()
    return sum(p.length for p in parts if p.geom_type in ('LineString','MultiLineString'))*(111.32*math.cos(math.radians(c.y)))*0.5+(0 if g.geom_type not in ('LineString','MultiLineString') else g.length*110.574*0.5)

def clean(g):
    if g is None: return None
    if not g.is_valid: g=make_valid(g)
    return g

def polygonal(g):
    if g.is_empty: return None
    if g.geom_type in ('Polygon','MultiPolygon'): return g
    ps=[q for q in getattr(g,'geoms',[]) if q.geom_type in ('Polygon','MultiPolygon')]
    return unary_union(ps) if ps else None

def linear(g):
    if g.is_empty: return None
    if g.geom_type in ('LineString','MultiLineString'): return g
    ls=[q for q in getattr(g,'geoms',[]) if q.geom_type in ('LineString','MultiLineString')]
    return unary_union(ls) if ls else None

def round_coords(o,nd=5):
    if isinstance(o,(list,tuple)):
        if o and isinstance(o[0],(int,float)): return [round(float(o[0]),nd),round(float(o[1]),nd)]
        return [round_coords(x,nd) for x in o]
    return o

def clean_props(p):
    out={}
    for k in PROP_KEYS:
        v=p.get(k)
        if v is None or v=='': continue
        if isinstance(v,float) and v.is_integer(): v=int(v)
        if isinstance(v,(dict,list)): continue
        out[k]=v
    return out

def extract():
    t0=time.time(); stats={k:{'tilesWithLayer':0,'rawFeatures':0,'rawGeomTypes':collections.Counter(),'kept':0,'filteredOut':0,'outsideProvince':0,'invalidRepaired':0,'deduped':0,'sampleNames':[]} for k in WANT}
    feats={k:[] for k in WANT}; seen={k:set() for k in WANT}; all_layers=collections.Counter(); empty=0
    for t in MAN['tiles']:
        fp=os.path.join(TILES,str(Z),str(t['x']),'%d.pbf'%t['y'])
        if not os.path.exists(fp) or os.path.getsize(fp)==0: empty+=1; continue
        d=mvt.decode(open(fp,'rb').read(),default_options={'y_coord_down':True})
        for lk in d: all_layers[lk]+=1
        for layer in WANT:
            if layer not in d: continue
            L=d[layer]; ext=L.get('extent',4096); st=stats[layer]; st['tilesWithLayer']+=1
            for f in L['features']:
                st['rawFeatures']+=1; gm=f['geometry']; props=f['properties'] or {}; st['rawGeomTypes'][gm['type']]+=1
                try:
                    g=transform(tf(t,ext),shape(gm)); st['invalidRepaired']+= not g.is_valid; g=clean(g)
                except Exception:
                    st['filteredOut']+=1; continue
                p=clean_props(props); keep=None
                if layer=='place':
                    if gm['type'] not in ('Point','MultiPoint') or props.get('class') not in PLACE_CLASSES or not p.get('name'): st['filteredOut']+=1; continue
                    pts=[g] if g.geom_type=='Point' else list(g.geoms); pts=[q for q in pts if PROV.covers(q)]
                    if not pts: st['outsideProvince']+=1; st['filteredOut']+=1; continue
                    keep=pts[0]
                    key=(p.get('name'),p.get('class'),round(keep.x,4),round(keep.y,4))
                elif layer=='mountain_peak':
                    if gm['type'] not in ('Point','MultiPoint') or not p.get('name'): st['filteredOut']+=1; continue
                    pts=[g] if g.geom_type=='Point' else list(g.geoms); pts=[q for q in pts if PROV.covers(q)]
                    if not pts: st['outsideProvince']+=1; st['filteredOut']+=1; continue
                    keep=pts[0]; key=(p.get('name'),round(keep.x,4),round(keep.y,4))
                elif layer=='water_name':
                    if not p.get('name'): st['filteredOut']+=1; continue
                    pts=[]
                    for q in ([g] if g.geom_type=='Point' else [q for q in getattr(g,'geoms',[]) if q.geom_type in ('Point','LineString','MultiLineString')]):
                        if q.geom_type=='Point':
                            if PROV.covers(q): pts.append(q)
                        else:
                            qc=clean(linear(q.intersection(PROV)))
                            if qc is not None and not qc.is_empty and len_km(qc)>0.05: pts.append(qc)
                    if not pts: st['outsideProvince']+=1; st['filteredOut']+=1; continue
                    keep=pts[0] if len(pts)==1 else unary_union(pts)
                    if keep.geom_type not in ('Point','MultiPoint','LineString','MultiLineString'): st['filteredOut']+=1; continue
                    key=(p.get('name'),p.get('class'),tuple(round(v,3) for v in keep.bounds))
                elif layer in ('water','park'):
                    if not PROV.intersects(g): st['outsideProvince']+=1; st['filteredOut']+=1; continue
                    g=clean(polygonal(g))
                    if g is None: st['filteredOut']+=1; continue
                    tol=0.00035 if layer=='water' else 0.0005; mina=0.02 if layer=='water' else 0.25
                    # simplify in raw space then clip strictly to province
                    raw=mapping(g); rawg=shape(raw)
                    g=clean(polygonal(rawg.simplify(tol,preserve_topology=True).intersection(PROV)))
                    if g is None or area_km2(g)<mina: st['filteredOut']+=1; continue
                    keep=g; key=(p.get('name'),p.get('class'),round(area_km2(g),2),tuple(round(v,2) for v in g.bounds))
                elif layer=='waterway':
                    if not PROV.intersects(g): st['outsideProvince']+=1; st['filteredOut']+=1; continue
                    g=clean(linear(g))
                    if g is None: st['filteredOut']+=1; continue
                    g=clean(linear(g.simplify(0.0004,preserve_topology=True).intersection(PROV)))
                    if g is None or len_km(g)<0.8: st['filteredOut']+=1; continue
                    keep=g; key=(p.get('name'),p.get('class'),tuple(round(v,2) for v in g.bounds))
                if key in seen[layer]: st['deduped']+=1; continue
                seen[layer].add(key)
                gj=mapping(keep); gj['coordinates']=round_coords(gj['coordinates'])
                if layer in ('water','park'):
                    rg=shape(gj)
                    if (not rg.is_valid) or rg.area<=0:
                        rg=polygonal(clean(rg))
                        if rg is None: st['filteredOut']+=1; continue
                        gj=mapping(rg); gj['coordinates']=round_coords(gj['coordinates'])
                        rg=shape(gj)
                        if (not rg.is_valid) or rg.area<=0: st['filteredOut']+=1; continue
                feats[layer].append({'type':'Feature','properties':p,'geometry':gj}); st['kept']+=1
                if p.get('name') and len(st['sampleNames'])<10: st['sampleNames'].append(p['name'])
    # write layers
    for layer in WANT:
        fc={'type':'FeatureCollection','name':'yunnan_osm_'+layer+'_wgs84','source':'OpenFreeMap z10 '+MAN['release'],'features':feats[layer]}
        json.dump(fc,open(os.path.join(GEO,'osm_'+layer+'.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    # coordinate validation on known cities
    places=feats['place']; checks=[]
    refs=[('昆明市',102.71693,25.03996),('大理市',100.23,25.60),('丽江市',100.23,26.87),('景洪市',100.79,22.01),('香格里拉市',99.70,27.82),('腾冲市',98.49,25.02)]
    for nm,rlon,rlat in refs:
        cand=[(abs(f['geometry']['coordinates'][0]-rlon)+abs(f['geometry']['coordinates'][1]-rlat),f['properties'].get('name'),f['geometry']['coordinates']) for f in places if f['geometry']['type']=='Point' and isinstance(f['properties'].get('name'),str)]
        if not cand: checks.append({'expectedName':nm,'found':False}); continue
        # nearest named place to expected city coordinate, and exact-name match if exists
        nearest=min(cand,key=lambda x:x[0]); exact=[c for c in cand if nm in c[1]]
        pick=min(exact,key=lambda x:x[0]) if exact else nearest
        checks.append({'expectedName':nm,'referenceWgs84':[rlon,rlat],'matchedName':pick[1],'matchedWgs84':[round(pick[2][0],5),round(pick[2][1],5)],'deltaDeg':round(pick[0],4),'approxKm':round(pick[0]*90,2),'exactNameMatch':bool(exact)})
    rep={'generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'source':'OpenFreeMap planet TileJSON','release':MAN['release'],'template':MAN['template'],'zoom':Z,'tileCount':len(MAN['tiles']),'emptyTiles':empty,'decode':'mapbox_vector_tile default_options y_coord_down=True; global gx=tx*extent+px, gy=ty*extent+py; lon=gx/(extent*2^z)*360-180; lat=deg(atan(sinh(pi*(1-2*gy/(extent*2^z)))))','clip':'strict intersection with WGS84 Yunnan province polygon; place/mountain_peak points must be covered by province','layers':{k:{'tilesWithLayer':v['tilesWithLayer'],'rawFeatures':v['rawFeatures'],'rawGeomTypes':dict(v['rawGeomTypes']),'kept':v['kept'],'filteredOut':v['filteredOut'],'outsideProvince':v['outsideProvince'],'invalidRepaired':v['invalidRepaired'],'deduped':v['deduped'],'sampleNames':v['sampleNames']} for k,v in stats.items()},'allTileLayerPresence':dict(all_layers),'coordinateValidation':checks,'elapsedSec':round(time.time()-t0,1)}
    json.dump(rep,open(os.path.join(GEO,'osm_extract_report.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('kept', {k:stats[k]['kept'] for k in WANT}, 'empty',empty,'sec',rep['elapsedSec'])
    for c in checks: print('  city',c)

if __name__=='__main__': extract()
