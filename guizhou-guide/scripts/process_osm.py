"""Decode Guizhou OpenFreeMap z10 MVT tiles to WGS-84, clip to Guizhou WGS-84 boundary, audit residue."""
import os, json, math, time, collections
import mapbox_vector_tile as mvt
from shapely.geometry import shape, Point, mapping
from shapely.prepared import prep
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OSM=os.path.join(ROOT,'data','osm'); OUT=os.path.join(OSM,'layers')
KEEP=['place','water','waterway','water_name','mountain_peak','park']; Z=10
PROPS={'place':['name','name:zh','name:en','class','subclass','rank','capital','iso3166_1_alpha_2'],
 'water':['name','name:zh','class','subclass','intermittent','brunnel'],
 'waterway':['name','name:zh','name:en','class','subclass','intermittent','bridge','tunnel'],
 'water_name':['name','name:zh','name:en','class','subclass'],
 'mountain_peak':['name','name:zh','name:en','class','subclass','ele','rank'],
 'park':['name','name:zh','name:en','class','subclass','rank']}
def rnd(c):
    if isinstance(c,(list,tuple)):
        if c and isinstance(c[0],(int,float)): return [round(float(c[0]),6),round(float(c[1]),6)]
        return [rnd(q) for q in c]
    return c
def shptype(t):
    return {'Point':Point,'LineString':__import__('shapely').geometry.LineString,'Polygon':__import__('shapely').geometry.Polygon,'MultiPoint':__import__('shapely').geometry.MultiPoint,'MultiLineString':__import__('shapely').geometry.MultiLineString,'MultiPolygon':__import__('shapely').geometry.MultiPolygon}[t]
def sanitize(v):
    if isinstance(v,bytes):
        try: v=v.decode('utf-8')
        except Exception: return None
    if isinstance(v,(str,int,float,bool)) or v is None: return v
    return None
os.makedirs(OUT,exist_ok=True)
man=json.load(open(os.path.join(OSM,'tiles_manifest.json'),encoding='utf-8'))
prov_geo=json.load(open(os.path.join(ROOT,'data','guizhou_outline_wgs84.json'),encoding='utf-8'))['features'][0]['geometry']
prov=shape(prov_geo); assert prov.is_valid; pp=prep(prov); n=1<<Z
layers={k:[] for k in KEEP}; tileHits=collections.Counter(); skipped=collections.Counter(); rawTotal=collections.Counter(); outside=0; sampleBoundary=[]
for ti,t in enumerate(man['tiles']):
    tx,ty=t['x'],t['y']; b=open(os.path.join(ROOT,t['path']),'rb').read(); dec=mvt.decode(b,default_options={'y_coord_down':True})
    ext_default=4096
    for lname,dat in dec.items():
        if lname not in layers: continue
        ext=dat.get('extent',ext_default) or ext_default; feats=dat.get('features',[]); rawTotal[lname]+=len(feats)
        for f in feats:
            mg=f.get('geometry'); mt=mg.get('type') if mg else None
            if mt not in ('Point','MultiPoint','LineString','MultiLineString','Polygon','MultiPolygon'): skipped[(lname,'badtype')]+=1; continue
            def tr(c):
                if c and isinstance(c[0],(int,float)):
                    px,py=c[0],c[1]; gx=(tx+px/ext)/n; gy=(ty+py/ext)/n
                    return [gx*360.0-180.0, math.degrees(math.atan(math.sinh(math.pi*(1.0-2.0*gy))))]
                return [tr(q) for q in c]
            wgsg={'type':mt,'coordinates':tr(mg['coordinates'])}
            try: sg=shape(wgsg)
            except Exception: skipped[(lname,'shape')]+=1; continue
            p=layers[lname]
            if mt=='Point':
                if not pp.covers(sg):
                    continue
                clipped=sg
            else:
                try: clipped=sg.intersection(prov)
                except Exception:
                    try: clipped=sg.buffer(0).intersection(prov)
                    except Exception: skipped[(lname,'intersection')]+=1; continue
                if clipped.is_empty: continue
            # collect target geometry types
            def parts(g):
                if g.is_empty: return []
                if g.geom_type=='GeometryCollection':
                    out=[]
                    for q in g.geoms: out+=parts(q)
                    return out
                return [g]
            want_poly=lname in ('water','park'); want_line=lname in ('waterway','water_name')
            ok=[]
            for q in parts(clipped):
                qt=q.geom_type
                if lname=='place' and qt=='Point' and q.area==0: ok.append(('Point',q))
                elif lname in ('mountain_peak',) and qt in ('Point','MultiPoint'): ok.append((qt,q))
                elif want_poly and qt in ('Polygon','MultiPolygon') and q.area>1e-12: ok.append((qt,q))
                elif want_line and qt in ('LineString','MultiLineString') and q.length>1e-9: ok.append((qt,q))
            if not ok: continue
            props={k:sanitize(f.get('properties',{}).get(k)) for k in PROPS[lname] if k in f.get('properties',{})}
            props={k:v for k,v in props.items() if v is not None}
            for qt,q in ok:
                gm=mapping(q); gm={'type':gm['type'],'coordinates':rnd(gm['coordinates'])}
                # residue test: coordinates must be inside province + tiny rounding tolerance
                sq=shape(gm)
                if not prov.buffer(2e-6).covers(sq):
                    outside+=1
                    if len(sampleBoundary)<5: sampleBoundary.append({'layer':lname,'geom':qt,'bounds':list(sq.bounds),'tile':[Z,tx,ty]})
                pr=dict(props); pr['layer']=lname
                if lname=='place' and mt=='Point': pr['srcTile']=[Z,tx,ty]
                elif lname=='mountain_peak': pr['srcTile']=[Z,tx,ty]
                p.append({'type':'Feature','properties':pr,'geometry':gm})
        if feats: tileHits[lname]+=1
# city validation
cities={'贵阳':(106.6302,26.6477),'遵义':(106.9373,27.7066),'六盘水':(104.8302,26.5928),'安顺':(105.9476,26.2531),'毕节':(105.2917,27.3017),'铜仁':(109.1917,27.7183),'凯里':(107.9812,26.5669),'都匀':(107.5180,26.2594),'兴义':(104.8955,25.0920)}
place_pts=[shape(f['geometry']) for f in layers['place'] if f['geometry']['type']=='Point']
def dist(a,b): return math.hypot((a[0]-b[0])*math.cos(math.radians(b[1])),a[1]-b[1])
checks={}
for cn,ll in cities.items():
    cand=[(dist((q.x,q.y),ll),q.x,q.y) for q,f in zip(place_pts,layers['place']) if f['geometry']['type']=='Point' and (f['properties'].get('name') or '').startswith(cn)]
    if cand:
        d,x,y=min(cand); checks[cn]={'expected':ll,'nearestFeature':[round(x,5),round(y,5)],'distanceDeg':round(d,5),'ok':d<0.12}
    else: checks[cn]={'expected':ll,'ok':False,'error':'no named place feature'}
summary={k:{'rawFeatures':rawTotal[k],'clippedFeatures':len(v),'tilesWithLayer':tileHits[k],'geometryTypes':dict(collections.Counter(f['geometry']['type'] for f in v))} for k,v in layers.items()}
metadata={'source':'OpenFreeMap planet vector tiles (OpenMapTiles schema)','tilejsonUrl':man['tilejsonUrl'],'tilejsonSha256':man['tilejsonSha256'],'template':man['template'],'release':man['release'],'zoom':Z,
 'tileRange':{'z':Z,'x0':man['x0'],'x1':man['x1'],'y0':man['y0'],'y1':man['y1'],'count':man['tileCount']},
 'decode':'mapbox_vector_tile.decode(default_options={y_coord_down: True}); px/py measured top-down in tile extent',
 'expansion':'globalX=(tileX+px/extent)/2^z; globalY=(tileY+py/extent)/2^z; lon=globalX*360-180; lat=degrees(atan(sinh(pi*(1-2*globalY))))',
 'clipping':'shapely intersection with Guizhou WGS-84 province boundary; points covered_by province; polygons/water/park and lines/waterway/water_name clipped',
 'layers':KEEP,'generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z')}
for k,v in layers.items():
    json.dump({'type':'FeatureCollection','name':'guizhou_osm_'+k+'_wgs84','features':v},open(os.path.join(OUT,k+'.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
audit={'metadata':metadata,'tileManifest':{'url':man['tilejsonUrl'],'template':man['template'],'release':man['release'],'tileCount':man['tileCount'],'errors':len(man['errors'])},
 'layerSummary':summary,'outsideResidueCount':outside,'outsideSamples':sampleBoundary,'skippedInvalid':{str(k):v for k,v in skipped.items()},'cityExpansionChecks':checks,
 'checks':{'allSixLayersPresent':all(len(layers[k])>0 for k in KEEP),'zeroOutsideResidue':outside==0,'allCitiesWithinTolerance':all(c.get('ok') for c in checks.values()),'tileErrorsZero':len(man['errors'])==0}}
json.dump(audit,open(os.path.join(OSM,'osm_audit.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps({'summary':summary,'outside':outside,'skipped':audit['skippedInvalid'],'cityChecks':checks,'checks':audit['checks']},ensure_ascii=False,indent=1))
assert all(audit['checks'].values()), audit['checks']
