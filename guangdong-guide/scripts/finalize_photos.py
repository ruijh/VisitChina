# -*- coding: utf-8 -*-
import json, hashlib, shutil, datetime
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; C=ROOT/'data/photos/candidates'; F=ROOT/'data/photos/final'; F.mkdir(parents=True,exist_ok=True)
pool=json.load(open(C/'candidate-pool.json',encoding='utf-8')); by={x['id']:x for x in pool}
log=json.load(open(C/'download-log.json',encoding='utf-8')); lm={(x['id'],x['idx']):x for x in log}
SEL={'gztower':0,'chenjiaci':1,'danxiashan':1,'nanhuasi':4,'kaiping':0,'qixingyan':6,'dinghushan':0,'huizhouxihu':0,'luofushan':16,'guangjiqiao':0,'nanaodao':6,'zhuhaiyvnv':5,'dapengsuocheng':2,'foshanzumiao':1,'lianzhoudixiahe':3,'meiguangudao':0,'wanlvhu':0,'taianlou':1,'huguangyan':0,'sunyatsen':3}
rows=[]
for sid,idx in SEL.items():
    c=by[sid]['candidates'][idx]; l=lm[(sid,idx)]; src=ROOT/l['file']; dest=F/(sid+'.jpg')
    shutil.copyfile(src,dest)
    b=dest.read_bytes(); im=Image.open(dest); im.load(); w,h=im.size
    th=im.convert('RGB'); th.thumbnail((360,360)); th.save(F/(sid+'.thumb.jpg'),'JPEG',quality=84,optimize=True)
    lic=c.get('license') or ''
    unconf=bool(c.get('unconfirmedLicence')) or ('未确认' in lic) or (not lic)
    rows.append({'id':sid,'file':'data/photos/final/'+sid+'.jpg','thumb':'data/photos/final/'+sid+'.thumb.jpg','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'decoded':{'format':im.format,'width':w,'height':h,'mode':im.mode},'title':c.get('title'),'artist':c.get('artist'),'artistRaw':c.get('artistRaw',''),'credit':c.get('credit',''),'license':lic,'licenseUrl':c.get('licenseUrl',''),'usageTerms':c.get('usageTerms',''),'pageUrl':c.get('pageUrl'),'originalUrl':c.get('url'),'downloadedUrl':c.get('thumburl') or c.get('url'),'source':c.get('source',''),'description':c.get('description',''),'downloadedAt':datetime.datetime.fromtimestamp(src.stat().st_mtime,datetime.timezone.utc).isoformat(),'candidateLocalFile':l['file'],'candidateIndex':idx,'licenseConfirmedOpen':not unconf,'unconfirmedLicence':unconf,'licenceCaution':('授权未确认：公开再利用前须先获得权利人许可。' if unconf else '开放许可不等于无条件分发：再使用须保留署名并遵守源页许可条款；第三方权利不在核验范围。'),'checked':{'jpegDecoded':True,'sourceMined':True,'candidateReviewed':True,'visualReview':'pending'}})
(F/'metadata.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
# retained candidate/rejection record
rej=[]
for x in log:
    s=SEL.get(x['id']); keep=(x['result']['ok'] and s==x['idx'])
    rej.append({'id':x['id'],'candidateIndex':x['idx'],'title':x['title'],'file':x['file'],'ok':x['result']['ok'],'selected':keep,'reason':('selected final' if keep else ('download failed: '+str(x['result'].get('error'))[:120] if not x['result']['ok'] else 'visually rejected or not chosen after contact-sheet review'))})
(C/'selection-record.json').write_text(json.dumps({'selected':SEL,'candidates':rej,'note':'All candidates were viewed on contact sheets generated from the downloaded local JPEGs. Only one real photo per station was promoted to final; rejected candidates remain here.'},ensure_ascii=False,indent=2),encoding='utf-8')
for r in rows: print(r['id'],r['decoded']['width'],'x',r['decoded']['height'],'|',r['license'],'|',r['artist'][:30],'|',r['title'][:55],'| unconf',r['unconfirmedLicence'])
