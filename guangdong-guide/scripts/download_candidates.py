# -*- coding: utf-8 -*-
import json, time, io, concurrent.futures, urllib.request
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; C=ROOT/'data/photos/candidates'
pool=json.loads((C/'candidate-pool.json').read_text(encoding='utf-8')); by={x['id']:x for x in pool}
PICK={'gztower':[0,1,2,3],'chenjiaci':[0,1,5,6],'danxiashan':[0,1,2,4,5,6],'nanhuasi':[4,7,3,0,5],'kaiping':[0,1,2,3,4,5,8,9],'qixingyan':[0,1,2,4,6],'dinghushan':[0,8,9,10,11,12,13,15],'huizhouxihu':[0,1,2,3],'luofushan':[2,6,8,9,16,20,23],'guangjiqiao':[0,1,2,4,5,6],'nanaodao':[2,3,4,5,6,7],'zhuhaiyvnv':[0,1,4,5,6],'dapengsuocheng':[0,2,3,4],'foshanzumiao':[0,1,2,4,6,7],'lianzhoudixiahe':[0,1,2,3],'meiguangudao':[0,1],'wanlvhu':[0,1,3,5,6],'taianlou':[0,1,2,3,4,5,6,7,8,9],'huguangyan':[0,1],'sunyatsen':[0,1,3,4,5,6]}
UA='Guangdong20StopOfflineMap/1.0 (real photo download for offline map; independent province project)'
def fetch(url, dest, tries=4):
    last=None
    for att in range(1,tries+1):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept':'image/jpeg,image/*;q=0.8,*/*;q=0.5'})
            with urllib.request.urlopen(req,timeout=45) as r: b=r.read(); status=getattr(r,'status',200); ct=r.headers.get('Content-Type','')
            if not b: raise ValueError('empty')
            im=Image.open(io.BytesIO(b)); im.load(); fmt=im.format; size=list(im.size)
            if fmt!='JPEG': raise ValueError('not JPEG: '+str(fmt))
            dest.write_bytes(b)
            return {'ok':True,'attempts':att,'bytes':len(b),'contentType':ct,'format':fmt,'size':size,'httpStatus':status,'error':None}
        except Exception as e:
            last=repr(e)
            if att<tries: time.sleep(1.2*(2**(att-1)))
    return {'ok':False,'attempts':tries,'error':last}
def work(job):
    sid,idx,c=job; d=C/sid; d.mkdir(parents=True,exist_ok=True); dest=d/('%02d.jpg'%idx)
    url=c.get('thumburl') or c.get('url')
    res=fetch(url,dest)
    return {'id':sid,'idx':idx,'title':c.get('title'),'url':url,'sourceUrl':c.get('url'),'pageUrl':c.get('pageUrl'),'license':c.get('license'),'artist':c.get('artist'),'file':str(dest.relative_to(ROOT)) if res['ok'] else None,'result':res}
jobs=[]
for sid,idxs in PICK.items():
    cs=by[sid]['candidates']
    for idx in idxs:
        if idx<len(cs): jobs.append((sid,idx,cs[idx]))
print('jobs',len(jobs),flush=True)
log=[]; lock=__import__('threading').Lock(); n=[0]
def wrap(j):
    r=work(j)
    with lock:
        n[0]+=1; log.append(r)
        print(n[0],'/',len(jobs),r['id'],r['idx'],'OK' if r['result']['ok'] else 'FAIL','size',r['result'].get('size'),flush=True)
        (C/'download-log.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf-8')
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: list(ex.map(wrap,jobs))
print('DONE',sum(1 for x in log if x['result']['ok']),'of',len(log),flush=True)
