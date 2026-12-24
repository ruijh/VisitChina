import sys,json,time,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from photo_fetch_candidates import R,OUT,meta_of,download_one
from photo_fetch_fallback import get,ok,II
IDXP=OUT/'index.json'
def reset(idx,sid):
  if not idx.get(sid): return
  rej=OUT/'_rejected'/sid; rej.mkdir(parents=True,exist_ok=True)
  for c in idx[sid]:
    fp=R/c['file']; js=fp.with_suffix('.json')
    for f in (fp,js):
      if f.exists() and not (rej/f.name).exists(): shutil.move(str(f),str(rej/f.name))
  idx[sid]=[]
EXPL={
'nanshanyikeshu':['File:Chongqing skyline at dusk from Nanshan with Dongshuimen Bridge.jpg','File:Night in Chongqing (20250501).jpg','File:雾霾中的重庆夜景 - panoramio.jpg','File:Light up the sky.jpg'],
'chaotianmen':['File:The junction of Yangtze River and Jialing River.jpg','File:Raffles City Chongqing from Jiangbeizui.jpg','File:Raffles City Chongqing 2019-9.jpg','File:朝天门 - Chaotianmen - 2015.04 - panoramio.jpg','File:Chongqing - View 03.jpg']}
PREF={'wushanxiaosanxia':['Wushan County Lesser','Small three gorge','小三峡 - The Little','Danning river - panoramio','大寧河 Daning River']}
def pool_titles(ts):
  out=[]
  for i in range(0,len(ts),12):
    j=get({'titles':'|'.join(ts[i:i+12]),**II}) or {}
    pages={p['title']:p for p in j.get('query',{}).get('pages',[])}
    for t in ts[i:i+12]:
      p=pages.get(t)
      if p and 'missing' not in p: out.append(meta_of(p,'explicit'))
    time.sleep(0.8)
  return [m for m in out if ok(m)]
def pool_pref(ps):
  out=[]; seen=set()
  for pre in ps:
    j=get({'generator':'allimages','gaiprefix':pre,'gailimit':10,**II}) or {}
    for p in j.get('query',{}).get('pages',[]):
      if p['title'] in seen: continue
      seen.add(p['title']); m=meta_of(p,'prefix:'+pre)
      if ok(m): out.append(m)
    time.sleep(0.8)
  return out
def main():
  want=[x for x in sys.argv[1:] if not x.startswith('--')]
  idx=json.loads(IDXP.read_text('utf-8'))
  for sid in list(EXPL)+list(PREF):
    if want and sid not in want: continue
    reset(idx,sid); d=OUT/sid; d.mkdir(parents=True,exist_ok=True)
    pool=pool_titles(EXPL[sid]) if sid in EXPL else pool_pref(PREF[sid])
    got=[]
    for m in pool:
      if len(got)>=4: break
      x=download_one(m,sid,len(got)+1,d)
      if x: got.append(x); time.sleep(0.4)
    idx[sid]=got; IDXP.write_text(json.dumps(idx,ensure_ascii=False,indent=1),'utf-8')
    print(sid,'pool',len(pool),'got',len(got),[(x['title'][:42],x['license']) for x in got])
if __name__=='__main__': main()
