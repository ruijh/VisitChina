# -*- coding: utf-8 -*-
"""Resumable true-data Gansu downloader; writes only in gansu-guide/data/geo.
Run: py -3 data/geo/tools/download_geo.py all --resume
Each request has finite retries. Rerun the same command to resume after failure.
"""
import argparse,json,random,threading,time,traceback
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
from io import BytesIO
from PIL import Image
from geo_utils import PROJECT_ROOT,ROOT,WORK,ZOOM,UA,tile_bounds,bbox_dict,sha256,load_json,write_bytes,write_json,own,session
DATAV='https://geo.datav.aliyun.com/areas_v3/bound/'
TERRAIN='https://s3.amazonaws.com/elevation-tiles-prod/terrarium'
PLANET='https://tiles.openfreemap.org/planet'
EXPECTED=tile_bounds(WORK)
lock=threading.Lock()
def now(): return datetime.now(timezone.utc).isoformat()
def log_error(stage,rec):
 value={'at':now(),'stage':stage,**rec}
 with lock:
  p=ROOT/'research'/(stage+'-errors.jsonl');p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('a',encoding='utf-8') as f:f.write(json.dumps(value,ensure_ascii=False)+'\n')
def get_retry(url,tries=6):
 errors=[]
 for attempt in range(1,tries+1):
  try:
   r=session().get(url,timeout=(20,90))
   if r.status_code==200 and r.content:return r
   errors.append({'attempt':attempt,'error':'HTTP %s/%d bytes'%(r.status_code,len(r.content))})
  except Exception as e: errors.append({'attempt':attempt,'error':type(e).__name__+': '+str(e)})
  if attempt<tries:time.sleep(min(45,(2**attempt)+random.random()*3))
 raise RuntimeError(json.dumps(errors,ensure_ascii=False))
def valid_cached(p,rec,key='sha256'):
 return p.is_file() and rec and rec.get(key)==sha256(p.read_bytes()) and p.stat().st_size>0
def datav_one(suffix,name):
 p=ROOT/name;idx=ROOT/'research'/'datav-download.json'
 old=load_json(idx) if idx.exists() else {'records':[]};prev=next((x for x in old.get('records',[]) if x['file']==own(p)),None)
 if prev and valid_cached(p,prev):return prev
 url=DATAV+suffix+'.json';r=get_retry(url);raw=r.content;o=r.json()
 names=[f.get('properties',{}).get('name') for f in o.get('features',[]) if f.get('properties',{}).get('name')]
 if o.get('type')!='FeatureCollection' or not o.get('features'):raise RuntimeError('Invalid DataV:'+url)
 if suffix=='620000_full' and len(names)!=14:raise RuntimeError('Gansu DataV should contain 14 prefectures, got '+str(len(names)))
 if suffix=='620000' and (len(o['features'])!=1 or not any('甘肃' in n for n in names)):raise RuntimeError('Invalid Gansu outline')
 rec={'file':own(p),'url':url,'final_url':r.url,'downloaded_at':now(),'http_status':r.status_code,'bytes':len(raw),'sha256':sha256(raw),'feature_count':len(o['features']),'names':names,'coordinate_system':'Original DataV GCJ-02; bytes unchanged','response_headers':dict(r.headers)}
 write_bytes(p,raw);records=[x for x in old.get('records',[]) if x['file']!=own(p)]+[rec]
 write_json(idx,{'project_root':str(PROJECT_ROOT),'complete':True,'records':records});print('DATAV',name,len(raw),flush=True);return rec
def download_datav():
 for suffix,name in [('620000_full','gansu_full.json'),('620000','gansu_outline.json')]:datav_one(suffix,name)
def download_admin_units():
 full=load_json(ROOT/'gansu_full.json');cpath=ROOT/'research'/'county-targets.json';old=load_json(cpath) if cpath.exists() else {'source_records':[]}
 def unit_one(feature):
  p=feature.get('properties',{});adcode=str(p.get('adcode',''));name=adcode+'_full.json';path=ROOT/'admin_units'/name;url=DATAV+name;prev=next((x for x in old['source_records'] if x['file']==own(path)),None)
  if prev and valid_cached(path,prev):o=load_json(path);raw=path.read_bytes();rec=prev
  else:
   r=get_retry(url);raw=r.content;o=r.json()
   if o.get('type')!='FeatureCollection' or not o.get('features'):raise RuntimeError('Invalid county DataV '+url)
   rec={'file':own(path),'url':url,'downloaded_at':now(),'http_status':r.status_code,'bytes':len(raw),'sha256':sha256(raw),'features':len(o['features']),'coordinate_system':'Original DataV GCJ-02; unchanged'};write_bytes(path,raw)
  return rec,[{'prefecture_adcode':adcode,'prefecture_name':p.get('name'),'adcode':cp.get('adcode'),'name':cp.get('name'),'level':cp.get('level'),'source_datav_file':own(path)} for cp in (f.get('properties',{}) for f in o['features'])]
 records=[];units=[];failures=[]
 with ThreadPoolExecutor(max_workers=3) as pool:
  futures=[pool.submit(unit_one,f) for f in full['features']]
  for f in as_completed(futures):
   try:rec,u=f.result();records.append(rec);units.extend(u)
   except Exception as e:log_error('county-targets',{'error':str(e)});failures.append(str(e))
 write_json(cpath,{'project_root':str(PROJECT_ROOT),'complete':not failures,'target_source':'DataV names only; no coordinates copied to OSM place matches','count':len(units),'source_records':records,'missing_source_failures':failures,'targets':units});print('COUNTY TARGETS',len(units),'failures',len(failures),flush=True)
def png_stats(raw):
 with Image.open(BytesIO(raw)) as im:
  im.load();mode=im.mode;size=im.size
  if size!=(256,256):raise ValueError('Not a 256x256 PNG')
  values=[r*256+g+b/256.0-32768.0 for r,g,b in im.convert('RGB').getdata()]
 return {'png_mode':mode,'pixel_count':len(values),'min_elevation_m':min(values),'max_elevation_m':max(values),'unique_decoded_values':len(set(values))}
def terrain_one(t):
 z,x,y=t;rel='terrain/%d/%d/%d.png'%(z,x,y);p=ROOT/rel;url='%s/%s/%s/%s.png'%(TERRAIN,z,x,y)
 with lock: idx=load_json(ROOT/'terrain'/'tiles.json');prev=next((r for r in idx['records'] if (r['z'],r['x'],r['y'])==t),None)
 if valid_cached(p,prev):return prev
 r=get_retry(url);raw=r.content;stats=png_stats(raw)
 rec={'z':z,'x':x,'y':y,'path':rel,'file':rel,'url':url,'http_status':r.status_code,'downloaded_at':now(),'bytes':len(raw),'sha256':sha256(raw),'imagery_sources':r.headers.get('x-amz-meta-imagery-sources'),'response_headers':dict(r.headers),**stats}
 write_bytes(p,raw)
 with lock:
  idx=load_json(ROOT/'terrain'/'tiles.json');idx['records']=[q for q in idx['records'] if (q['z'],q['x'],q['y'])!=t];idx['records'].append(rec);idx['records'].sort(key=lambda q:(q['z'],q['x'],q['y']));idx['tile_count']=len(idx['records']);idx['total_bytes']=sum(q['bytes'] for q in idx['records']);idx['complete']=len(idx['records'])==len(EXPECTED);idx['downloaded_at']=now();write_json(ROOT/'terrain'/'tiles.json',idx)
 return rec
def download_terrain(workers=6):
 xs=sorted(set(x for z,x,y in EXPECTED));ys=sorted(set(y for z,x,y in EXPECTED))
 index_file=ROOT/'terrain'/'tiles.json';previous_records=load_json(index_file).get('records',[]) if index_file.exists() else []
 write_json(index_file,{'project_root':str(PROJECT_ROOT),'source':'Mapzen Terrarium AWS S3','zoom':ZOOM,'bbox':bbox_dict(),'x0':min(xs),'x1':max(xs),'y0':min(ys),'y1':max(ys),'expected_tile_count':len(EXPECTED),'retained_tile_count':len(previous_records),'tile_count':len(previous_records),'complete':False,'records':previous_records,'tiles':list(previous_records)})
 failures=[]
 with ThreadPoolExecutor(max_workers=workers) as pool:
  futures={pool.submit(terrain_one,t):t for t in EXPECTED}
  for i,f in enumerate(as_completed(futures),1):
   t=futures[f]
   try:f.result()
   except Exception as e:failures.append({'tile':list(t),'error':str(e)});log_error('terrain',failures[-1])
   if i%20==0 or i==len(EXPECTED):print('TERRAIN',i,'/',len(EXPECTED),'failures',len(failures),flush=True)
 idx=load_json(ROOT/'terrain'/'tiles.json');idx['tiles']=idx['records'];idx['tile_count']=len(idx['records']);idx['retained_tile_count']=idx['tile_count'];idx['complete']=not failures and idx['tile_count']==len(EXPECTED);idx['downloaded_at']=now();write_json(ROOT/'terrain'/'tiles.json',idx)
 if failures:raise RuntimeError('Terrain incomplete: %d failures; rerun all --resume'%(len(failures)))
def ofm_one(t):
 z,x,y=t;rel='data/geo/ofm/%d/%d/%d.pbf'%(z,x,y);p=PROJECT_ROOT/rel
 with lock:base=load_json(ROOT/'ofm'/'tiles.json')['url_base']
 url=base+'/%s/%s/%s.pbf'%(z,x,y)
 with lock:idx=load_json(ROOT/'ofm'/'tiles.json');prev=next((q for q in idx['records'] if (q['z'],q['x'],q['y'])==t),None)
 if valid_cached(p,prev,'body_sha256'):return prev
 r=get_retry(url);raw=r.content
 if len(raw)<2:raise ValueError('Empty MVT body '+rel)
 rec={'z':z,'x':x,'y':y,'path':rel,'url':url,'http_status':r.status_code,'downloaded_at':now(),'bytes':len(raw),'body_sha256':sha256(raw),'response_headers':dict(r.headers)};write_bytes(p,raw)
 with lock:
  idx=load_json(ROOT/'ofm'/'tiles.json');idx['records']=[q for q in idx['records'] if(q['z'],q['x'],q['y'])!=t];idx['records'].append(rec);idx['records'].sort(key=lambda q:(q['z'],q['x'],q['y']));idx['tile_count']=len(idx['records']);idx['total_bytes']=sum(q['bytes'] for q in idx['records']);idx['complete']=len(idx['records'])==len(EXPECTED);idx['downloaded_at']=now();write_json(ROOT/'ofm'/'tiles.json',idx)
 return rec
def download_ofm(workers=2):
 r=get_retry(PLANET);r.json();xs=sorted(set(x for z,x,y in EXPECTED));ys=sorted(set(y for z,x,y in EXPECTED))
 index_file=ROOT/'ofm'/'tiles.json';previous_records=[]
 write_json(index_file,{'project_root':str(PROJECT_ROOT),'source':'OpenFreeMap public planet','metadata_url':PLANET,'metadata_http_status':r.status_code,'metadata_sha256':sha256(r.content),'metadata_read_at':now(),'url':PLANET+'/{z}/{x}/{y}.pbf','url_base':'https://tiles.openfreemap.org/planet/20261214_190122_pt','tilejson':'20261214_190122_pt','zoom':ZOOM,'bbox':bbox_dict(),'expected_tile_count':len(EXPECTED),'x_range':[min(xs),max(xs)],'y_range':[min(ys),max(ys)],'tile_count':len(previous_records),'complete':False,'records':previous_records})
 failures=[]
 with ThreadPoolExecutor(max_workers=workers) as pool:
  futures={pool.submit(ofm_one,t):t for t in EXPECTED}
  for i,f in enumerate(as_completed(futures),1):
   t=futures[f]
   try:f.result()
   except Exception as e:failures.append({'tile':list(t),'error':str(e)});log_error('ofm',failures[-1])
   if i%10==0 or i==len(EXPECTED):print('OFM',i,'/',len(EXPECTED),'failures',len(failures),flush=True)
 idx=load_json(ROOT/'ofm'/'tiles.json');idx['tile_count']=len(idx['records']);idx['complete']=not failures and idx['tile_count']==len(EXPECTED);idx['downloaded_at']=now();write_json(ROOT/'ofm'/'tiles.json',idx)
 if failures:raise RuntimeError('OFM incomplete: %d failures; rerun all --resume'%(len(failures)))
def run_stage(name,fn):
 state_file=ROOT/'research'/'download-run.json'
 for attempt in range(1,4):
  try:
   write_json(state_file,{'project_root':str(PROJECT_ROOT),'stage':name,'attempt':attempt,'status':'running','updated_at':now(),'completed_stages':[]});fn();print('FINISHED',name,flush=True);return
  except Exception as e:
   log_error(name,{'attempt':attempt,'error':str(e),'traceback':traceback.format_exc()});print(name,'PASS FAILURE',attempt,str(e),flush=True)
   if attempt<3:time.sleep(20*attempt)
 raise RuntimeError(name+' incomplete after 3 passes; rerun all --resume')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('part',choices=['datav','terrain','ofm','all']);ap.add_argument('--resume',action='store_true');ap.add_argument('--workers',type=int,default=6);a=ap.parse_args()
 print('PROJECT_ROOT',PROJECT_ROOT,'TILES Z9',len(EXPECTED),flush= True)
 if a.part in('datav','all'):run_stage('datav',lambda:(download_datav(),download_admin_units()))
 if a.part in('terrain','all'):run_stage('terrain',lambda:download_terrain(a.workers))
 if a.part in('ofm','all'):run_stage('ofm',lambda:download_ofm(2))
 if a.part=='all':
  from extract_mvt import build_outputs;build_outputs()
  from validate_geo import main as validate,record_sources;v=validate();record_sources()
if __name__=='__main__':main()