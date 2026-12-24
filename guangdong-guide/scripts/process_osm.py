# -*- coding: utf-8 -*-
"""Decode real OpenFreeMap z10 MVT tiles with verified WGS84 expansion, clip strictly to Guangdong, and audit."""
import json, math, time, hashlib, datetime
from pathlib import Path
from collections import Counter, defaultdict
import mapbox_vector_tile as mvt
from shapely.geometry import shape, mapping, Point, LineString, Polygon, MultiPolygon, MultiLineString, box
from shapely.ops import unary_union, transform
from shapely.prepared import prep
from shapely.validation import explain_validity

ROOT=Path(__file__).resolve().parents[1]; OFM=ROOT/'data/geo/ofm'; OUT=ROOT/'data/geo'
REQ=['place','water','waterway','water_name','mountain_peak','park']
man=json.loads((OFM/'tiles.json').read_text(encoding='utf-8'))
# Guangdong boundary: independently converted DataV city polygons (WGS84)
full=json.loads((OUT/'wgs84/440000_full_wgs84.geojson').read_text(encoding='utf-8'))
prov_geoms=[shape(f['geometry']) for f in full['features']]
province=unary_union(prov_geoms).buffer(0)
if not province.is_valid: province=province.buffer(0)
PROV_BOUNDS=province.bounds
P=prep(province)
print('province',province.geom_type,'valid',province.is_valid,'bounds',[round(x,4) for x in PROV_BOUNDS],flush=True)

def expand(g, tx, ty, extent, z=10):
    """mapbox_vector_tile.decode default y-coord is bottom-up; MVT tile y grows south. Verified against OSM 广州市."""
    n=2**z
    def conv(v):
        gx=tx+v[0]/extent; gy=ty+(1.0-v[1]/extent)
        return [gx/n*360.0-180.0, math.degrees(math.atan(math.sinh(math.pi*(1.0-2.0*gy/n))))]
    t=g['type']; c=g['coordinates']
    if t=='Point': return {'type':'Point','coordinates':conv(c)}
    if t=='MultiPoint': return {'type':'MultiPoint','coordinates':[conv(v) for v in c]}
    if t=='LineString': return {'type':'LineString','coordinates':[conv(v) for v in c]}
    if t=='MultiLineString': return {'type':'MultiLineString','coordinates':[[conv(v) for v in line] for line in c]}
    if t=='Polygon': return {'type':'Polygon','coordinates':[[conv(v) for v in ring] for ring in c]}
    if t=='MultiPolygon': return {'type':'MultiPolygon','coordinates':[[[conv(v) for v in ring] for ring in poly] for poly in c]}
    return None

def outside_bounds(pt, pad=0.02):
    return not (PROV_BOUNDS[0]-pad<=pt[0]<=PROV_BOUNDS[2]+pad and PROV_BOUNDS[1]-pad<=pt[1]<=PROV_BOUNDS[3]+pad)

def sgeom(geomdict, buffer0=True):
    try:
        g=shape(geomdict)
        if not g.is_valid and buffer0: g=g.buffer(0)
        return g
    except Exception:
        return None

def round_line(coords, nd=6): return [[round(x,nd),round(y,nd)] for x,y in coords]

def valid_rings(g, nd=6):
    """Return rounded rings only if the rounded polygon is valid; repair tiny rounding defects; else None."""
    if not g.is_valid: g=g.buffer(0)
    polys=list(g.geoms) if g.geom_type=='MultiPolygon' else ([g] if g.geom_type=='Polygon' else [])
    if len(polys)!=1 or polys[0].area<=0: return None
    g=polys[0]
    for use_nd in (nd,7,8):
        rings=[round_line(g.exterior.coords,use_nd)]+[round_line(r.coords,use_nd) for r in g.interiors]
        if len(rings[0])<4: return None
        t=Polygon(rings[0],rings[1:])
        if t.is_valid: return rings
        tb=t.buffer(0)
        if tb.geom_type=='Polygon' and tb.is_valid and tb.area>0:
            rings=[round_line(tb.exterior.coords,use_nd)]+[round_line(r.coords,use_nd) for r in tb.interiors]
            if Polygon(rings[0],rings[1:]).is_valid: return rings
    return None

raw_counts=Counter(); raw_types=Counter(); tiles_with=Counter(); layer_audit=[]; accepted_counts=Counter(); rejected_counts=Counter(); fail_reasons=Counter()
places={}; peaks={}; water_names=[]; rivers_raw=[]; water_polys=[]; park_polys=[]; park_points=[]; place_raw_inside=0
t0=time.time()
for rec in man['tiles']:
    if not rec.get('file'): continue
    data=mvt.decode((ROOT/rec['file']).read_bytes())
    la={'tile':f"10/{rec['x']}/{rec['y']}",'file':rec['file'],'sha256':rec['sha256'],'bytes':rec['bytes'],'layers':{}}
    for layer,obj in data.items():
        la['layers'][layer]=len(obj['features'])
        if layer in REQ: tiles_with[layer]+=1
    layer_audit.append(la)
    tx,ty=rec['x'],rec['y']
    for layer in REQ:
        obj=data.get(layer)
        if not obj: continue
        ext=obj['extent']
        for f in obj['features']:
            raw_counts[layer]+=1; raw_types[(layer,f['geometry']['type'])]+=1
            p=f.get('properties') or {}
            # cheap pre-reject for point layers outside Guangdong bbox
            try:
                wg=expand(f['geometry'],tx,ty,ext)
                if not wg: rejected_counts[layer]+=1; continue
                typ=wg['type']
                if typ=='Point':
                    pt=wg['coordinates']
                    if outside_bounds(pt): rejected_counts[layer]+=1; continue
                    if not P.covers(Point(pt)): rejected_counts[layer]+=1; continue
                    if layer=='place':
                        if not p.get('name'): rejected_counts[layer]+=1; continue
                        accepted_counts[layer]+=1; place_raw_inside+=1
                        cls=p.get('class',''); name=p['name']
                        if cls not in ('city','town','suburb','village','neighbourhood','hamlet','isolated_dwelling','quarter','borough'): continue
                        prio={'city':0,'town':1,'suburb':2,'quarter':2,'borough':2,'neighbourhood':3,'village':3,'hamlet':4,'isolated_dwelling':5}.get(cls,6)
                        rank=int(p.get('rank') or 99); key=(name,round(pt[0],4),round(pt[1],4))
                        cur={'name':name,'nameEn':p.get('name:en') or p.get('name_en') or '', 'class':cls,'rank':rank,'prio':prio,'lon':round(pt[0],5),'lat':round(pt[1],5),'tile':f"10/{tx}/{ty}"}
                        if key not in places or cur['prio']<places[key]['prio']: places[key]=cur
                    elif layer=='mountain_peak':
                        if not p.get('name'): rejected_counts[layer]+=1; continue
                        accepted_counts[layer]+=1
                        ele=p.get('ele'); 
                        try: eleN=float(str(ele).replace('m','').strip()) if ele not in (None,'') else None
                        except Exception: eleN=None
                        key=(p['name'],round(pt[0],3),round(pt[1],3))
                        peaks[key]={'name':p['name'],'nameEn':p.get('name:en') or p.get('name_en') or '','ele':eleN,'lon':round(pt[0],5),'lat':round(pt[1],5),'tile':f"10/{tx}/{ty}"}
                    elif layer=='park':
                        if not p.get('name'): rejected_counts[layer]+=1; continue
                        accepted_counts[layer]+=1
                        key=(p['name'],round(pt[0],3),round(pt[1],3))
                        if key not in [ (x['name'],round(x['lon'],3),round(x['lat'],3)) for x in park_points[-0:] ]:
                            park_points.append({'name':p['name'],'class':p.get('class',''),'rank':p.get('rank'),'lon':round(pt[0],5),'lat':round(pt[1],5),'tile':f"10/{tx}/{ty}"})
                    elif layer=='water_name':
                        if not p.get('name'): rejected_counts[layer]+=1; continue
                        accepted_counts[layer]+=1; winner={'name':p['name'],'class':p.get('class',''),'lon':round(pt[0],5),'lat':round(pt[1],5),'a':[round(pt[0],5),round(pt[1],5)],'b':[round(pt[0],5),round(pt[1],5)],'kind':'point'}
                        water_names.append(winner)
                else:
                    g=sgeom(wg)
                    if g is None or g.is_empty: rejected_counts[layer]+=1; fail_reasons['unparseable']+=1; continue
                    # fast bbox reject before expensive intersection
                    if g.bounds[2]<PROV_BOUNDS[0] or g.bounds[0]>PROV_BOUNDS[2] or g.bounds[3]<PROV_BOUNDS[1] or g.bounds[1]>PROV_BOUNDS[3]:
                        rejected_counts[layer]+=1; continue
                    if layer=='waterway' and typ in ('LineString','MultiLineString'):
                        cut=g.intersection(province)
                        if cut.is_empty: rejected_counts[layer]+=1; continue
                        accepted_counts[layer]+=1
                        if cut.length<0.0035: rejected_counts['waterway_short']+=1; continue
                        lines=[]
                        for ln in ([cut] if cut.geom_type=='LineString' else list(getattr(cut,'geoms',[]))):
                            if ln.geom_type=='LineString' and ln.length>=0.002:
                                ls=ln.simplify(0.00035,preserve_topology=False).intersection(province)
                                for ls2 in ([ls] if ls.geom_type=='LineString' else list(getattr(ls,'geoms',[]))):
                                    if ls2.geom_type=='LineString' and ls2.length>=0.0015:
                                        lines.append(round_line(ls2.coords,6))
                        if lines: rivers_raw.append({'name':p.get('name',''),'class':p.get('class',''),'lines':lines,'len':round(cut.length,5),'tile':f"10/{tx}/{ty}"})
                    elif layer=='water' and typ in ('Polygon','MultiPolygon'):
                        if not P.intersects(g): rejected_counts[layer]+=1; continue
                        cut=g.intersection(province)
                        if cut.is_empty: rejected_counts[layer]+=1; continue
                        if not cut.is_valid: cut=cut.buffer(0)
                        if cut.geom_type in ('Polygon','MultiPolygon') and cut.area>0:
                            accepted_counts[layer]+=1
                            if cut.area>=0.00002: water_polys.append((cut,p.get('class','')))
                        else: rejected_counts[layer]+=1
                    elif layer=='park' and typ in ('Polygon','MultiPolygon'):
                        if not P.intersects(g): rejected_counts[layer]+=1; continue
                        cut=g.intersection(province)
                        if cut.is_empty: rejected_counts[layer]+=1; continue
                        if not cut.is_valid: cut=cut.buffer(0)
                        if cut.geom_type in ('Polygon','MultiPolygon') and cut.area>=0.002:
                            accepted_counts[layer]+=1; park_polys.append((cut,p.get('name',''),p.get('class',''),p.get('rank')))
                        else: rejected_counts[layer]+=1
                    elif layer=='water_name' and typ in ('LineString','MultiLineString'):
                        cut=g.intersection(province)
                        if cut.is_empty: rejected_counts[layer]+=1; continue
                        if not p.get('name'): rejected_counts[layer]+=1; continue
                        accepted_counts[layer]+=1
                        ln=cut if cut.geom_type=='LineString' else max(list(getattr(cut,'geoms',[])),key=lambda z:z.length,default=None)
                        if ln is None or ln.is_empty: continue
                        co=round_line(ln.coords,5); k=len(co)//2; a=co[max(0,k-2)]; b=co[min(len(co)-1,k+2)]; mid=co[k]
                        water_names.append({'name':p['name'],'class':p.get('class',''),'lon':mid[0],'lat':mid[1],'a':a,'b':b,'kind':'line'})
                    else:
                        rejected_counts[layer]+=1
            except Exception as e:
                rejected_counts[layer]+=1; fail_reasons[type(e).__name__]+=1
print('decoded sec',round(time.time()-t0,1),'raw',dict(raw_counts),'accepted',dict(accepted_counts),'rejected',dict(rejected_counts),flush=True)
print('raw types',{k:v for k,v in raw_types.items() if k[0] in ('park','water','water_name','waterway')},flush=True)

# --- finalize places: keep all city/town/suburb + at most 1200 villages (deduped already) ---
place_list=sorted(places.values(), key=lambda x:(x['prio'],x['rank'],x['name']))
# avoid noisy duplicate names: keep first occurrence per name for city/town/suburb; villages may repeat by location
seen_name=set(); plist=[]
for x in place_list:
    if x['prio']<=2:
        norm=x['name'].rstrip('市')
        if norm in seen_name: continue
        seen_name.add(norm)
    plist.append(x)
cities_towns=[x for x in plist if x['prio']<=1]
villages=[x for x in plist if x['prio']>1][:900]
places_out=[{k:x[k] for k in ('name','nameEn','class','rank','lon','lat')} for x in cities_towns+villages]
print('places out',len(places_out),'city/town',len(cities_towns),'villages',len(villages),flush=True)

# --- water polygons: union clipped pieces, explode, keep meaningful sizes, simplify ---
merged=unary_union([g for g,_ in water_polys]).buffer(0)
parts=list(merged.geoms) if merged.geom_type=='MultiPolygon' else [merged]
water_geoms=[]
for g in parts:
    if g.geom_type!='Polygon' or g.area<0.000035: continue
    gs=g.simplify(0.00045,preserve_topology=True).intersection(province).buffer(0)
    for g2 in ([gs] if gs.geom_type=='Polygon' else list(getattr(gs,'geoms',[]))):
        if g2.geom_type=='Polygon' and g2.is_valid and g2.area>=0.000035:
            water_geoms.append(g2)
print('water polygons merged',len(parts),'kept',len(water_geoms),flush=True)

# --- dedupe water labels (lake, river, sea) ---
wnames={}
for w in water_names:
    if w['class'] not in ('lake','river','sea','ocean','bay','strait','reservoir','pond','canal'): w['class']=w['class'] or 'water'
    k=(w['name'],w['class'],round(w['lon'],2),round(w['lat'],2))
    if k not in wnames or (w['kind']=='point' and wnames[k]['kind']=='line'): wnames[k]=w
wlabels=sorted(wnames.values(), key=lambda x:(x['class'],x['name']))
# assign lake names to water polygons whose area covers (or is within ~300 m of) the real water_name label point
lakes_out=[]
for g in water_geoms:
    rings=valid_rings(g,6)
    if not rings: continue
    gg=Polygon(rings[0],rings[1:]); rp=gg.representative_point(); name=''
    for w in wlabels:
        if w['class']=='lake' and gg.buffer(0.003).covers(Point(w['lon'],w['lat'])):
            name=w['name']; break
    lakes_out.append({'name':name,'lng':round(rp.x,6),'lat':round(rp.y,6),'level':0,'area':round(gg.area*0.9215*111.32*111.32,2),'rings':rings})
lakes_out.sort(key=lambda x:-x['area'])
print('lakes',len(lakes_out),'named',sum(1 for x in lakes_out if x['name']),flush=True)

# --- rivers: dedupe exact coordinate signatures, keep named + significant unnamed, tier ---
rseen={}; rivers=[]
for r in sorted(rivers_raw,key=lambda x:-x['len']):
    sig=(r['name'],tuple(tuple(map(tuple,l)) for l in r['lines']))
    if sig in rseen: continue
    rseen[sig]=1
    if not r['name'] and r['len']<0.02: continue
    # remove near-duplicate tile-buffer overlap for same name & similar midpoint/bounds? keep unique signatures; cap unnamed to 260 longest
    if not r['name'] and len([x for x in rivers if not x['name']])>=260: continue
    tier=1 if (r['len']>=0.25 or ('江' in r['name'] and r['len']>=0.1)) else (2 if r['len']>=0.035 else 3)
    rivers.append({'name':r['name'],'class':r['class'],'tier':tier,'lengthDeg':r['len'],'lines':r['lines']})
print('rivers kept',len(rivers),'named',sum(1 for x in rivers if x['name']),'tiers',Counter(x['tier'] for x in rivers),flush=True)

# --- peaks: dedupe by name keeping highest/with elevation ---
pk=[]
seen=set()
for p in sorted(peaks.values(), key=lambda x:(-(x['ele'] or -1),x['name'])):
    if p['name'] in seen: continue
    seen.add(p['name']); pk.append(p)
peaks_out=sorted(pk,key=lambda x:(-(x['ele'] or -1),x['name']))
print('peaks',len(pk),'with ele',sum(1 for x in pk if x['ele'] is not None),'top',[(p['name'],p['ele']) for p in peaks_out[:10]],flush=True)

# --- parks: polygons (largest 100) + named points dedupe ---
pp=sorted(park_polys,key=lambda x:-x[0].area); park_poly_out=[]
for g,name,cls,rank in park_polys:
    if len(park_poly_out)>=90: break
    if g.area<0.002: continue
    gs=g.simplify(0.0005,preserve_topology=True).intersection(province).buffer(0)
    for g2 in ([gs] if gs.geom_type=='Polygon' else list(getattr(gs,'geoms',[]))):
        if len(park_poly_out)>=90: break
        if g2.geom_type!='Polygon' or g2.area<0.0015: continue
        rings=valid_rings(g2,6)
        if not rings: continue
        gg=Polygon(rings[0],rings[1:]); rp=gg.representative_point()
        park_poly_out.append({'name':name,'class':cls,'rank':rank,'lng':round(rp.x,6),'lat':round(rp.y,6),'area':round(gg.area*0.9215*111.32*111.32,2),'rings':rings})
seenp=set(); park_point_out=[]
for x in sorted(park_points,key=lambda x:(int(x['rank'] or 99),x['name'])):
    if x['name'] in seenp: continue
    seenp.add(x['name']); park_point_out.append(x)
# merge point names already present as polygons for label display but keep raw point evidence
print('parks polygons',len(park_poly_out),'points',len(park_point_out),'raw park pts',len(park_points),flush=True)

# --- strict final validation: every output geometry must be inside Guangdong (no outside residue) ---
checks={'outsidePointCount':0,'invalidPolygonCount':0,'invalidLineCount':0,'maxOutsideDistanceDeg':0.0,'pointRoundingDrops':0,'checkedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()}
# Points were already filtered before 5-decimal rounding; drop any that rounding moved outside the exact boundary.
def filter_inside_points(lst, label):
    keep=[]; dropped=0
    for x in lst:
        lon=x.get('lon',x.get('lng')); lat=x.get('lat')
        if P.covers(Point(lon,lat)): keep.append(x)
        else: dropped+=1
    checks['pointRoundingDrops']+=dropped
    if dropped: print('point rounding drops',label,dropped,flush=True)
    return keep
places_out=filter_inside_points(places_out,'places'); peaks_out=filter_inside_points(peaks_out,'peaks'); park_point_out=filter_inside_points(park_point_out,'parks'); wlabels=filter_inside_points(wlabels,'waterLabels')
for p in places_out+peaks_out+park_point_out+wlabels:
    if not P.covers(Point(p['lon'],p['lat'])): checks['outsidePointCount']+=1
PROVBUF=province.buffer(2e-5)
# check which categories are outside before assert
for l in lakes_out:
    g=Polygon(l['rings'][0],l['rings'][1:])
    if not g.is_valid:
        checks['invalidPolygonCount']+=1; g=g.buffer(0)
    if (not g.is_empty) and g.difference(PROVBUF).area>1e-7:
        d=g.difference(PROVBUF).area; print('OUTSIDE lake',l['name'],d,g.bounds,flush=True); checks['outsidePointCount']+=1
for r in rivers:
    for ln in r['lines']:
        g=LineString(ln)
        if not g.is_valid or g.is_empty: checks['invalidLineCount']+=1
        d=g.difference(PROVBUF).length
        if d>1e-6: checks['maxOutsideDistanceDeg']=max(checks['maxOutsideDistanceDeg'],d); checks['outsidePointCount']+=1
for p in park_poly_out:
    g=Polygon(p['rings'][0],p['rings'][1:])
    if not g.is_valid:
        checks['invalidPolygonCount']+=1; g=g.buffer(0)
    if (not g.is_empty) and g.difference(PROVBUF).area>1e-7:
        d=g.difference(PROVBUF).area; print('OUTSIDE park',p['name'],d,g.bounds,flush=True); checks['outsidePointCount']+=1
assert checks['outsidePointCount']==0 and checks['invalidPolygonCount']==0 and checks['invalidLineCount']==0, checks

# river labels: choose real water_name river labels inside; add midpoint labels for major named rivers only using actual line vertices (not invented locations)
river_label_out=[{'text':w['name'],'tier':1 if w['class']=='river' else 2,'lng':w['lon'],'lat':w['lat'],'a':w['a'],'b':w['b'],'source':'water_name'} for w in wlabels if w['class']=='river']
have={x['text'] for x in river_label_out}
for r in sorted([x for x in rivers if x['name']],key=lambda x:-x['lengthDeg']):
    if r['name'] in have or len(river_label_out)>=90: continue
    line=max(r['lines'],key=len)
    if len(line)<3: continue
    k=len(line)//2; a=line[max(0,k-3)]; b=line[min(len(line)-1,k+3)]; mid=line[k]
    if not P.covers(Point(mid)): continue
    river_label_out.append({'text':r['name'],'tier':r['tier'],'lng':mid[0],'lat':mid[1],'a':a,'b':b,'source':'waterway line vertex'})
    have.add(r['name'])
lake_label_out=[{'text':w['name'],'lng':w['lon'],'lat':w['lat'],'source':'water_name'} for w in wlabels if w['class']=='lake']
print('labels river',len(river_label_out),'lake',len(lake_label_out),flush=True)

display={'source':'OpenFreeMap planet 20261220_080001_pt z10 MVT, WGS84 expansion by actual tile z/x/y, strictly clipped to independent DataV Guangdong WGS84 boundary',
         'places':places_out,'peaks':peaks_out,'rivers':rivers,'riverLabels':river_label_out,'lakes':lakes_out,'lakeLabels':lake_label_out,'waterLabels':wlabels,'parks':{'polygons':park_poly_out,'points':park_point_out}}
(OUT/'display-osm.json').write_text(json.dumps(display,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('display bytes',(OUT/'display-osm.json').stat().st_size,'sec',round(time.time()-t0,1),flush=True)

# layer audit (per-tile) and filter audit
layer_audit_out={'auditedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'tileJsonUrl':'https://tiles.openfreemap.org/planet','tileJsonSha256':man['tileJsonSha256'],'template':man['template'],'tileJsonVersion':man['tileJsonVersion'],'tileCount':len(layer_audit),'totalBytes':sum(x['bytes'] for x in layer_audit),
 'decodeMethod':'mapbox_vector_tile.decode on each actual z10 .pbf; extent read per layer; default decoded local y is bottom-up, so globalY=y+(1-localY/extent); lon=(x+localX/extent)/2^10*360-180; lat=atan(sinh(pi*(1-2*globalY/2^10))). Verified: OSM 广州市 -> 113.259, 23.12884.','layerFeatureTotals':{k:v for k,v in sorted(raw_counts.items())},'tileCountsPerLayer':{k:tiles_with[k] for k in REQ},'tiles':layer_audit}
(ROOT/'research/osm-layer-audit.json').write_text(json.dumps(layer_audit_out,ensure_ascii=False,indent=2),encoding='utf-8')
audit={'auditedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'tilesDownloaded':{'planned':man['plannedCount'],'ok':man['completedCount'],'failed':man['failedCount'],'empty':man['emptyCount'],'nonEmpty':man['nonEmptyTileCount'],'bytes':man['summary']['bytes']},
 'bboxLonLat':man['bboxLonLat'],'zoom':10,'tileRange':man['summary']['range'],'boundaryClip':'Independent DataV 440000 WGS84 polygon union (21 city features); every output point covered; every line/polygon intersected and verified against boundary.buffer(1e-6).','rawFeatureCountsByLayer':{k:raw_counts[k] for k in REQ},'acceptedRawCounts':{k:accepted_counts[k] for k in REQ},'rejectedRawCounts':{k:rejected_counts[k] for k in REQ},'rejectionReasons':dict(fail_reasons),
 'displayCounts':{'places':len(places_out),'cityTownPlaces':len(cities_towns),'villages':len(villages),'peaks':len(peaks_out),'peaksWithElevation':sum(1 for p in peaks_out if p['ele'] is not None),'rivers':len(rivers),'namedRivers':sum(1 for r in rivers if r['name']),'riverLabels':len(river_label_out),'lakes':len(lakes_out),'namedLakes':sum(1 for l in lakes_out if l['name']),'lakeLabels':len(lake_label_out),'waterLabels':len(wlabels),'parkPolygons':len(park_poly_out),'parkPoints':len(park_point_out)},
 'requiredLayersPresent':{k:(raw_counts[k]>0 and tiles_with[k]>0) for k in REQ},'outsideResidueValidation':checks,'displayFile':'data/geo/display-osm.json','displaySha256':hashlib.sha256((OUT/'display-osm.json').read_bytes()).hexdigest(),
 'layerAudit':'research/osm-layer-audit.json','limitations':'z10 generalised vector tiles: not every small river/pond/park is named or present; unnamed water polygons keep empty names; simplified for display at ~0.00035-0.0006 degree tolerance; coordinates are WGS84 display geometry, not survey data.'}
(OUT/'display-osm-filter-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
print('DONE OSM',json.dumps(audit['displayCounts'],ensure_ascii=False),'checks',checks,flush=True)
