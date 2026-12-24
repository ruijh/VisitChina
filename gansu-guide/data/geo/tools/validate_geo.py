# -*- coding: utf-8 -*-
"""Independent factual checks for gansu-guide; never create places or elevation.
Run from project root: py -3 data/geo/tools/validate_geo.py [--sources].
"""
import json, math, time
import requests
from PIL import Image
from shapely.geometry import Point, shape
from shapely import make_valid
from geo_utils import PROJECT_ROOT, ROOT, WORK, ZOOM, tile_bounds, bbox_dict, sha256, load_json, own, write_json, write_bytes
LAYERS = ['place','water','waterway','water_name','mountain_peak','park']
RIVERS = {'yellow':['黄河'],'tao':['洮河'],'daxia':['大夏河'],'heihe':['黑河','弱水'],'shule':['疏勒河'],'shiyang':['石羊河'],'weihe':['渭河'],'bailong':['白龙江'],'jinghe':['泾河']}
PREF_SEATS = {'兰州市':['兰州','兰州市'],'嘉峪关市':['嘉峪关','嘉峪关市'],'金昌市':['金昌','金昌市'],'白银市':['白银','白银市'],'天水市':['天水','天水市'],'武威市':['武威','武威市'],'张掖市':['张掖','张掖市'],'平凉市':['平凉','平凉市'],'酒泉市':['酒泉','酒泉市'],'庆阳市':['庆阳','庆阳市'],'定西市':['定西','定西市'],'陇南市':['陇南','陇南市'],'临夏回族自治州':['临夏','临夏市'],'甘南藏族自治州':['合作','合作市']}
def utc(): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
def coords_of(p):
 c=p.get('geometry',{}).get('coordinates',[]);g=p.get('geometry',{}).get('type')
 if p.get('type') != 1 or not c:return []
 return [c] if g=='Point' and len(c)==2 and isinstance(c[0],(int,float)) else (c if g=='MultiPoint' else [])
def record(p,target=None):
 return {'name':p['props'].get('name'),'properties':p['props'],'geometry':p['geometry'],'points':coords_of(p),'mvt_element_id':p.get('element_id'),'source_layer':p.get('source_layer'),'source_tile':p.get('source_tile'),'tile_body_sha256':p.get('tile_body_sha256'),'target_adcode':target.get('adcode') if target else None,'note':'Observed actual MVT place location only; target adcode is a separate DataV administrative reference.'}
def inside_bbox(p,b):
 cs=coords_of(p);return any(b[0]<=c[0]<=b[2] and b[1]<=c[1]<=b[3] for c in cs)
# The exact same GCJ transform used by the consuming project; for point-vs-parent tests only.
def tlat(x,y):
 r=-100+2*x+3*y+.2*y*y+.1*x*y+.2*math.sqrt(abs(x));r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3;r+=(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3;r+=(160*math.sin(y/12*math.pi)+320*math.sin(y*math.pi/30))*2/3;return r
def tlon(x,y):
 r=300+x+2*y+.1*x*x+.1*x*y+.1*math.sqrt(abs(x));r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3;r+=(20*math.sin(x*math.pi)+40*math.sin(x/3*math.pi))*2/3;r+=(150*math.sin(x/12*math.pi)+300*math.sin(x/30*math.pi))*2/3;return r
def wgs2gcj(lon,lat):
 a = 6378245.0
 ee = 0.00669342162296594323
 rad = lat/180.0*math.pi
 dlat = tlat(lon-105.0,lat-35.0)
 dlon = tlon(lon-105.0,lat-35.0)
 magic = 1-ee*math.sin(rad)**2
 sqrt_magic = math.sqrt(magic)
 dlat = (dlat*180.0)/((a*(1-ee))/(magic*sqrt_magic)*math.pi)
 dlon = (dlon*180.0)/(a/sqrt_magic*math.cos(rad)*math.pi)
 return lon+dlon,lat+dlat

def gcj2wgs(lon,lat):
 x,y=lon,lat
 for _ in range(4):
  a,b=wgs2gcj(x,y);x+=lon-a;y+=lat-b
 return x,y
def to_wgs(g):
 def c(v):
  if isinstance(v,list) and len(v)>=2 and isinstance(v[0],(int,float)) and isinstance(v[1],(int,float)):return list(gcj2wgs(v[0],v[1]))
  if isinstance(v,list):return [c(x) for x in v]
  return v
 return solid_shape({'type':g['type'],'coordinates':c(g['coordinates'])})
def solid_shape(g):
 # Normalise only invalid boundary topology; never shift the actual OSM points.
 return make_valid(shape(g))
def resolve_parents(rows):
 cache={}
 for row in rows:
  if row['adcode'] in cache:continue
  fc=load_json(PROJECT_ROOT/row['source_datav_file']);feature=next((f for f in fc.get('features',[]) if str(f.get('properties',{}).get('adcode'))==str(row['adcode'])),None)
  if feature:cache[row['adcode']]=to_wgs(feature['geometry'])
 return cache
def county_aliases(name):
 names=[name];suffixes=['蒙古族自治县','保安族东乡族撒拉族自治县','裕固族自治县','东乡族自治县','藏族自治县','自治县','矿区','特区','新区','市','县']
 for s in suffixes:
  if name.endswith(s) and len(name)>len(s):names.append(name[:-len(s)]);break
 return sorted(set(n for n in names if n))
def county_point_matches(rows,features,parents):
 result=[]
 for row in rows:
  candidates=[f for f in features if f.get('props',{}).get('name') in county_aliases(row['name']) and inside_bbox(f,WORK)]
  parent=parents.get(row['adcode']);found=[]
  for f in candidates:
   if parent is None:continue
   if any(parent.covers(Point(c)) for c in coords_of(f)):found.append(record(f,row))
  if not found:
   # Fallback explicitly retained as UNVERIFIED, never passed as proven county seats.
   in_pref=[f for f in candidates if parent_bbox(f,parents,row['prefecture_adcode'])]
   result.append({'target_adcode':row['adcode'],'target_name':row['name'],'target_prefecture':row['prefecture_name'],'matched_county_seats':False,'parent_validated_count':0,'points':[],'source_polygon_adcode':row['adcode'],'unverified_same_name_candidates':[record(f) for f in in_pref],'status':'No observed name-matched point in the actual converted DataV county polygon.'});continue
  found.sort(key=lambda f:(f['properties'].get('class')!='town',-int(f['properties'].get('capital') or 0)))
  result.append({'target_adcode':row['adcode'],'target_name':row['name'],'target_prefecture':row['prefecture_name'],'matched_county_seats':True,'parent_validated_count':len(found),'points':found,'source_polygon_adcode':row['adcode']})
 return result
def parent_bbox(f,parents,adcode):
 if adcode not in parents:
  p=ROOT/'admin_units'/(str(adcode)+'_full.json')

  if not p.exists():return True
  fc=load_json(p);polys=[to_wgs(x['geometry']) for x in fc['features']];poly=__import__('shapely').unary_union(polys);parents[adcode]=poly
 return any(parents[adcode].covers(Point(c)) for c in coords_of(f))
def main():
 errors=[];checks={}
 def check(n,passed,det):checks[n]={'pass':bool(passed),**det};errors.extend([] if passed else [n+' failed'])
 dv=load_json(ROOT/'research'/'datav-download.json') if (ROOT/'research'/'datav-download.json').exists() else {'complete':False,'records':[]};dd=[]
 for r in dv.get('records',[]):
  p=PROJECT_ROOT/r['file'];raw=p.read_bytes() if p.exists() else b'';o=json.loads(raw) if raw else {};dd.append({'file':r['file'],'url':r['url'],'exists':p.exists(),'bytes':len(raw),'sha256':sha256(raw),'hash_match':sha256(raw)==r.get('sha256'),'features':len(o.get('features',[])),'coordinate_system':r['coordinate_system']})
 check('datav',dv.get('complete') is True and len(dd)==2 and all(x['hash_match'] for x in dd),{'records':dd})
 ti=load_json(ROOT/'terrain'/'tiles.json') if (ROOT/'terrain'/'tiles.json').exists() else {'complete':False,'records':[]};actual=set();checked=0
 for r in ti.get('records',[]):
  p=PROJECT_ROOT/r['path'] if r.get('path','').startswith('data/geo/') else ROOT/r['path'] if r.get('path','').startswith('terrain/') else ROOT/'terrain'/r['path'];t=(r['z'],r['x'],r['y'])
  if t in actual or not p.exists() or sha256(p.read_bytes())!=r['sha256']:errors.append('terrain hash/missing '+str(t));continue

  actual.add(t)
  with Image.open(p) as im:
   im.load()
   if im.size!=(256,256):errors.append('terrain size '+str(t));continue
  checked+=1
 check('terrain',ti.get('complete') is True and checked==572 and actual==set(tile_bounds(WORK)),{'expected_tiles':572,'verified_tiles':checked,'total_bytes':sum(x.get('bytes',0) for x in ti.get('records',[])),'decoded_elevation_range_m':[min((x['min_elevation_m'] for x in ti.get('records',[])),default=None),max((x['max_elevation_m'] for x in ti.get('records',[])),default=None)],'x_range':[min((x[0] for x in actual),default=None),max((x[0] for x in actual),default=None)],'y_range':[min((x[1] for x in actual),default=None),max((x[1] for x in actual),default=None)]})
 oi=load_json(ROOT/'ofm'/'tiles.json') if (ROOT/'ofm'/'tiles.json').exists() else {'complete':False,'records':[]};actual=set();total=0
 for r in oi.get('records',[]):
  p=PROJECT_ROOT/r['path'] if r.get('path','').startswith('data/geo/') else ROOT/'ofm'/r['path'];t=(r['z'],r['x'],r['y'])
  if t in actual or not p.exists() or sha256(p.read_bytes())!=r.get('body_sha256'):errors.append('OFM hash/missing '+str(t));continue
  actual.add(t);total+=p.stat().st_size
 check('ofm_cache',oi.get('complete') is True and actual==set(tile_bounds(WORK)),{'expected_tiles':572,'verified_tiles':len(actual),'total_bytes':total,'tilejson':oi.get('tilejson')})
 loaded={};stats={}
 for n in LAYERS:
  p=ROOT/('osm_'+n+'.json');o=load_json(p) if p.exists() else {'complete':False,'features':[]};loaded[n]=o['features'];invalid=sum(not f.get('props') or f.get('geometry') is None or f.get('geometry_raw') is None or 'element_id' not in f or not f.get('source_layer') or not f.get('tile_body_sha256') for f in o['features'])
  stats['osm_'+n+'.json']={'feature_count':len(o['features']),'complete':o.get('complete'),'invalid_record_count':invalid,'bytes':p.stat().st_size if p.exists() else 0,'sha256':sha256(p.read_bytes()) if p.exists() else None}
 check('six_osm_layers',all(stats['osm_'+n+'.json']['complete'] is True and not stats['osm_'+n+'.json']['invalid_record_count'] for n in LAYERS),stats)
 rr={}
 for key,aliases in RIVERS.items():
  found=[{'name':f['props'].get('name'),'file':'data/geo/osm_'+n+'.json','source_tile':f['source_tile'],'element_id':f.get('element_id')} for n in ['water_name','waterway','water'] for f in loaded[n] if any(a in f['props'].get('name','') for a in aliases)];rr[key]={'match_count':len(found),'matches':found}
  if not found:errors.append('river missing '+key)
 check('river_names',not any(e.startswith('river missing ') for e in errors),rr)
 prefs={}
 for n,aliases in PREF_SEATS.items():
  fs=[f for f in loaded['place'] if (f['props'].get('name') in aliases or f['props'].get('name:zh') in aliases) and f.get('props',{}).get('class') in ['city','town'] and inside_bbox(f,WORK)];prefs[n]={'observed_count':len(fs),'points':[record(f) for f in fs],'aliases':aliases}
  if not fs:errors.append('prefecture missing '+n)
 check('prefecture_seats',not any(e.startswith('prefecture missing ') for e in errors),{'expected':14,'matched':sum(bool(v['observed_count']) for v in prefs.values()),'cities':prefs})
 targets=load_json(ROOT/'research'/'county-targets.json') if (ROOT/'research'/'county-targets.json').exists() else {'targets':[],'complete':False};rows=[r for r in targets.get('targets',[]) if r.get('level')=='district'];parents=resolve_parents(rows+ [{'adcode':r['prefecture_adcode'],'source_datav_file':r['source_datav_file'],'level':'city'} for r in rows]);counties=county_point_matches(rows,loaded['place'],parents)
 validation={'checked_at':utc(),'project_root':str(PROJECT_ROOT),'work_bbox':bbox_dict(),'scope':'gansu-guide only; no external province data at run time','complete':not errors,'checks':checks,'county_seats':{'expected_count':len(rows),'parent_validated_count':sum(x['matched_county_seats'] for x in counties),'counties':counties,'unverified_same_name_candidates_do_not_pass_coverage':True},'limited_data_acknowledgements':{'county_reference_download_complete':targets.get('complete'),'no_count_children_of_directly_administered_city':['嘉峪关市 was HTTP 404 _full; same prefecture adcode does not require county-seat labels.']},'limitations':['MVT tile IDs are tile-local and are not asserted to be OSM global element IDs.','MVT buffer edges can repeat geometries and include other provinces; downstream must clip/filter.','Scope uses z9 for both downloads. Six layers are actual source-derived, but a tile service filters available tags at that zoom.','OSM labels here are not claimed to be all administrative seats or all counties.','No DataV administrative centers were substituted for OSM place coordinates; same-name candidates outside the actual parent polygon remain unverified in place-seats.json.'],'errors':errors}
 write_json(ROOT/'research'/'place-seats.json',{'project_root':str(PROJECT_ROOT),'protected_source':'Actual MVT points retained unchanged','prefectures':prefs,'counties':counties,'not_supplied':['No synthetic county locations','No county-major official-survey completeness claim']});write_json(ROOT/'research'/'self-validate.json',validation)
 print(json.dumps({'complete':not errors,'errors':errors,'terrain':len(ti.get('records',[])),'ofm':len(oi.get('records',[])),'features':{n:len(loaded[n]) for n in LAYERS},'prefectures_matched':sum(bool(v['observed_count']) for v in prefs.values()),'parent_validated_counties':sum(x['matched_county_seats'] for x in counties),'target_districts':len(rows)},ensure_ascii=False,indent=2),flush=True)
 if errors:raise RuntimeError('Incomplete verification; see research/self-validate.json')
 return validation
def record_sources():
 docs={'mapzen_attribution':'https://raw.githubusercontent.com/tilezen/joerd/master/docs/attribution.md','mapzen_formats':'https://raw.githubusercontent.com/tilezen/joerd/master/docs/formats.md','aws_terrain_registry':'https://registry.opendata.aws/terrain-tiles/','mvt_21_spec':'https://raw.githubusercontent.com/mapbox/vector-tile-spec/master/2.1/vector_tile.proto','openfreemap_tos':'https://openfreemap.org/tos/','openfreemap_home':'https://openfreemap.org/','openstreetmap_copyright':'https://www.openstreetmap.org/copyright'};ev={};errs=[];s=requests.Session();s.headers['User-Agent']='GansuGuideGeoInput/1.0 documentation validation'
 for key,url in docs.items():
  try:
   r=s.get(url,timeout=(20,60));r.raise_for_status();p=ROOT/'research'/'upstream-evidence'/(key+'.bin');write_bytes(p,r.content);ev[key]={'url':url,'final_url':r.url,'http_status':r.status_code,'bytes':len(r.content),'sha256':sha256(r.content),'file':own(p),'downloaded_at':utc()}
  except Exception as e:ev[key]={'url':url,'download_error':str(e),'at':utc()};errs.append(str(e))
 vp=ROOT/'research'/'self-validate.json';tp=ROOT/'terrain'/'tiles.json';op=ROOT/'ofm'/'tiles.json';dp=ROOT/'research'/'datav-download.json'
 val=load_json(vp) if vp.exists() else {'complete':False,'errors':['validation pending']};ti=load_json(tp) if tp.exists() else {'records':[]};oi=load_json(op) if op.exists() else {'records':[]};dv=load_json(dp) if dp.exists() else {'records':[]};out=[]
 for p in sorted(ROOT.rglob('*')):
  if p.is_file() and p.name!='geo-sources.json':out.append({'file':own(p),'bytes':p.stat().st_size,'sha256':sha256(p.read_bytes())})
 src={'schema_version':1,'project_root':str(PROJECT_ROOT),'record_created_at':utc(),'adcode':620000,'scope':'gansu-guide independent inputs only','work_bbox':bbox_dict(),'data_authenticity_status':'complete' if val.get('complete') and not errs else 'incomplete_or_validation_failure','verification_complete':val.get('complete',False),'datav':{'source':'Alibaba DataV areas_v3','coordinate_system':'Original unmodified GCJ-02 bytes','download_index':'research/datav-download.json','records':dv.get('records',[]),'urls':['https://geo.datav.aliyun.com/areas_v3/bound/620000_full.json','https://geo.datav.aliyun.com/areas_v3/bound/620000.json'],'license_note':'No explicit blanket redistribution license in downloaded GeoJSON; not OSM and not an official surveying approval.'},'terrain':{'source':'Mapzen Terrarium elevation tiles on AWS S3','zoom':9,'url_template':'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png','expected_tile_count':572,'actual_tile_count':len(ti.get('records',[])),'total_downloaded_bytes':sum(r.get('bytes',0) for r in ti.get('records',[])),'all_hashes':'data/geo/terrain/tiles.json','complete':ti.get('complete'),'decode_formula':'R * 256 + G + B / 256 - 32768','units':'metres','quality_note':'Resampled z9 grid, not locally surveyed DEM values. Full rectangular tile range covers WORK bbox.'},'openstreetmap':{'provider':'OpenFreeMap, Planetiler OpenMapTiles style MVT','metadata_url':'https://tiles.openfreemap.org/planet','tile_template':oi.get('url'),'tilejson':oi.get('tilejson'),'zoom':9,'expected_tile_count':572,'actual_tile_count':len(oi.get('records',[])),'total_downloaded_bytes':sum(r.get('bytes',0) for r in oi.get('records',[])),'complete':oi.get('complete'),'all_hashes':'data/geo/ofm/tiles.json','six_files':['data/geo/osm_'+n+'.json' for n in LAYERS],'attribution':'© OpenStreetMap contributors (ODbL); © OpenMapTiles','feature_provenance':'Decoded actual MVT properties, tile-local numeric element ID and full raw geometry retained; no fabricated joins.','resumable_policy':'6 finite per-request attempts with exponential backoff + jitter; whole tile stages up to 3 passes, 20/40s pause; cached hashes checked. Rerun `py -3 data/geo/tools/download_geo.py ofm --resume`, then `py -3 data/geo/tools/extract_mvt.py`, then `py -3 data/geo/tools/validate_geo.py`. Six terrain workers, two OFM workers. No zero-byte file counts as downloaded.'},'upstream_document_evidence':ev,'documentation_errors':errs,'validation_file':'research/self-validate.json','place_seats_file':'research/place-seats.json','output_files_full_sha256':out,'known_limitations':val.get('limitations',[]),'missing_policy':'No placeholders complete coverage; failures remain errors in self-validate.json and the ledger is not marked complete.'}
 write_json(ROOT/'research'/'geo-sources.json',src);print('LEDGER STATUS',src['data_authenticity_status'],own(ROOT/'research'/'geo-sources.json'),flush=True)
if __name__=='__main__':
 import argparse;a=argparse.ArgumentParser();a.add_argument('--sources',action='store_true');arg=a.parse_args()
 if not arg.sources:main()
 record_sources()
