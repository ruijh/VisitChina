import sys,json,hashlib
from pathlib import Path
from collections import Counter
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[1]
data=json.loads((R/'data/stations.json').read_text('utf-8'))
fin=json.loads((R/'photos/final/index.json').read_text('utf-8'))
cidx=json.loads((R/'photos/candidates/index.json').read_text('utf-8'))
assert len(data['stations'])==20 and data['meta']['count']==20 and len(fin)==20
req=['file','url','author','license','licenseUrl','sourcePage','sha256','naturalWidth','naturalHeight','bytes','usageConfirmed','licenseWarning','checked','checkedScope','caption']
lic=Counter(); ev=[]; vis=[]; errs=[]
for s in data['stations']:
  sid=s['id']; p=s['photo']; f=fin.get(sid)
  for k in req:
    if k not in p: errs.append(f'{sid}:missing {k}')
  fp=R/p['file'] if p['file'] else None
  if not fp or not fp.exists(): errs.append(f'{sid}:file missing'); continue
  b=fp.read_bytes(); im=Image.open(fp); im.load()
  if im.format!='JPEG' or im.width<400 or im.height<400: errs.append(f'{sid}:bad image')
  if hashlib.sha256(b).hexdigest()!=p['sha256']: errs.append(f'{sid}:sha mismatch')
  if (im.width,im.height,len(b))!=(p['naturalWidth'],p['naturalHeight'],p['bytes']): errs.append(f'{sid}:dim/bytes mismatch')
  if not f or f['finalSha256']!=p['sha256']: errs.append(f'{sid}:final index mismatch')
  if not (p['usageConfirmed'] and p['checked']): errs.append(f'{sid}:not confirmed/checked')
  if p['licenseWarning'] is not None: errs.append(f'{sid}:unexpected warning')
  if '不等于分发授权' not in (p['checkedScope'] or ''): errs.append(f'{sid}:scope missing')
  if not p['caption'] or not p['sourcePage'] or 'commons.wikimedia.org/wiki/File:' not in p['sourcePage']: errs.append(f'{sid}:caption/source')
  v=json.loads((R/'research/photo-vision'/(sid+'.json')).read_text('utf-8'))
  if not v.get('success'): errs.append(f'{sid}:vision failed')
  lic[p['license']]+=1
  ev.append({k:p[k] for k in ['file','url','author','license','licenseUrl','sourcePage','sha256','naturalWidth','naturalHeight','bytes','usageConfirmed','checked','checkedScope','caption']}|{'id':sid,'name':s['name']})
  vis.append({'id':sid,'name':s['name'],'file':p['file'],'success':v.get('success'),'method':v.get('method'),'checkedAt':v.get('checkedAt'),'description':v.get('description'),'caption':p['caption']})
rej=list((R/'photos/candidates/_rejected').glob('*/*.jpg')) if (R/'photos/candidates/_rejected').exists() else []
cand_total=sum(len(v) for v in cidx.values())
w=json.loads((R/'research/wiki-title-check3.json').read_text('utf-8'))
wpages=(w.get('result') or {}).get('query',{}).get('pages',[])
w3=[{'title':p['title'],'exists':('missing' not in p)} for p in wpages]
(R/'research/photo-vision-check.json').write_text(json.dumps({'meta':{'province':'重庆市','checkedCount':len(vis),'method':'mcode-tools upload_temp_url + connector__matrix__describe_images（逐张终图实看）','checkedAt':'2026-12-24','scopeNote':'仅画面/地点/元数据核验，不等于分发授权'},'stations':vis},ensure_ascii=False,indent=1),'utf-8')
(R/'research/photo-stage-evidence.json').write_text(json.dumps({'meta':{'stage':'3_photos','updated':'2026-12-24','candidateSource':'Wikimedia Commons API（search/categorymembers/geosearch/pageimages）+ Pillow解码校验 + mcode-tools识图','candidatesPerStation':4,'finalPerStation':1,'stations':20,'checked':20,'usageConfirmed':20,'replacements':[]},'licenses':dict(lic),'candidateEntries':cand_total,'rejectedArchived':len(rej),'wikiTitleRecheck':w3,'stations':ev},ensure_ascii=False,indent=1),'utf-8')
print('AUDIT',('PASS' if not errs else 'FAIL'),'errors',len(errs),errs[:10])
print('STATIONS',len(data['stations']),'CANDIDATES',cand_total,'FINAL',len(fin),'REJECTED_ARCHIVED',len(rej),'VISION_OK',sum(1 for x in vis if x['success']))
print('LICENSES',dict(lic)); print('WIKI3',w3)
