import sys,json,time,re,requests
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from photo_fetch_candidates import R,OUT,UA,API,BAD,meta_of,download_one
OUT.mkdir(parents=True,exist_ok=True)
TARGET=4
CATS={
'jiefangbei':['Category:Jiefangbei'],'ciqikou':['Category:Ciqikou, Chongqing'],'liziba':['Category:Liziba Station'],
'changjiangsuodao':['Category:Yangtze River Cableway'],'chaotianmen':['Category:Chaotianmen Wharf','Category:Chaotianmen','Category:Raffles City Chongqing'],
'zhazidong':['Category:Zhazidong'],'dazushike':['Category:Dazu Rock Carvings'],'wushanxiaosanxia':['Category:Wushan County, Chongqing'],
'baidicheng':['Category:Baidicheng'],'fengduguicheng':['Category:Fengdu Ghost City'],'wulongtianshengsanqiao':['Category:Wulong Karst'],'huguangguiguan':['Category:Huguang Guild Hall']}
RAD={
'hongyadong':900,'jiefangbei':1200,'ciqikou':1400,'liziba':1200,'changjiangsuodao':1400,'nanshanyikeshu':2600,
'chaotianmen':1400,'sanxiamuseum':700,'renmindalitang':700,'huguangguiguan':900,'baigongguan':1400,'zhazidong':1400,
'dazushike':4500,'wulongtianshengsanqiao':6000,'xiannvshan':8000,'jinfoshan':8000,'wushanxiaosanxia':20000,
'baidicheng':3000,'fengduguicheng':2500,'youyangtaohuayuan':5000}
BADT=re.compile(r'\bISS0|View of Earth|NASA|Satellite|banner\b|logo|map\b',re.I)
def get(params,tries=6):
  for a in range(tries):
    try:
      r=requests.get(API,params={'action':'query','format':'json','formatversion':2,**params},headers=UA,timeout=35)
      if r.status_code==429: time.sleep(7+a*5); continue
      j=r.json()
      if 'error' in j: time.sleep(4+a*3); continue
      return j
    except Exception: time.sleep(3+a*3)
  return None
II={'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':1600}
def ok(m):
  return bool(m.get('sourcePage') and m.get('mime')=='image/jpeg' and (m.get('width') or 0)>=800 and (m.get('height') or 0)>=500 and not BAD.search(m['title']) and not BADT.search(m['title']))
def pool_for(sid,pgs):
  pool=[]; seen=set()
  def add(ms):
    for m in ms:
      if m['title'] in seen or m['sourcePage'] in seen or not ok(m): continue
      seen.add(m['title']); seen.add(m['sourcePage']); pool.append(m)
  for lang in ('zh','en'):
    fn=((pgs.get('pageimages',{}).get(sid,{}) or {}).get(lang,{}) or {}).get('pageimage')
    if not fn: continue
    t=fn if fn.startswith('File:') else 'File:'+fn
    j=get({'titles':t,**II})
    if j: add([meta_of(p,'pageimage:'+lang) for p in j.get('query',{}).get('pages',[]) if 'missing' not in p]); time.sleep(0.8)
  for cat in CATS.get(sid,[]):
    j=get({'generator':'categorymembers','gcmtitle':cat,'gcmtype':'file','gcmlimit':20,**II})
    if j: add([meta_of(p,'cat:'+cat) for p in j.get('query',{}).get('pages',[])])
    time.sleep(0.9)
  lat,lon=next((s['lat'],s['lon']) for s in json.loads((R/'data'/'stations.json').read_text('utf-8'))['stations'] if s['id']==sid)
  j=get({'generator':'geosearch','ggscoord':f'{lat}|{lon}','ggsradius':RAD[sid],'ggsnamespace':6,'ggslimit':20,**II})
  if j: add([meta_of(p,'geosearch:%dm'%RAD[sid]) for p in j.get('query',{}).get('pages',[])])
  return pool
def main():
  want=[x for x in sys.argv[1:] if not x.startswith('--')]
  pgs=json.loads((R/'research'/'photo-source-probe.json').read_text('utf-8'))
  idxp=OUT/'index.json'; idx=json.loads(idxp.read_text('utf-8')) if idxp.exists() else {}
  for sid in RAD:
    if want and sid not in want: continue
    d=OUT/sid; d.mkdir(parents=True,exist_ok=True)
    got=list(idx.get(sid,[]))
    if len(got)>=TARGET: print(sid,'full',len(got)); continue
    pool=pool_for(sid,pgs)
    added=0
    for m in pool:
      if len(got)>=TARGET: break
      x=download_one(m,sid,len(got)+1,d)
      if x: got.append(x); added+=1; time.sleep(0.5)
    idx[sid]=got; idxp.write_text(json.dumps(idx,ensure_ascii=False,indent=1),'utf-8')
    print(sid,'pool',len(pool),'added',added,'now',len(got),'|',[x['title'][:34] for x in got[-min(added,2):]])
    time.sleep(0.8)
  print('DONE total',sum(len(v) for v in idx.values()),'stations',len(idx),'lt3',[k for k,v in idx.items() if len(v)<3])
if __name__=='__main__': main()
