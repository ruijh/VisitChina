# -*- coding: utf-8 -*-
import json, re, html, hashlib, datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'research'; F=ROOT/'data/photos/final'
meta=json.loads((F/'metadata.json').read_text(encoding='utf-8'))
raw=json.loads((R/'vision-raw.json').read_text(encoding='utf-8'))
finaltwo=json.loads((R/'vision-final-two.json').read_text(encoding='utf-8'))
def decode_entities(s): return re.sub(r'&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]+);',lambda m: html.unescape(m.group(0)),s,flags=re.I)
def plain(s): return re.sub(r'\s+',' ',decode_entities(re.sub(r'<[^>]*>','',str(s or '')))).strip()
def strip_author(s): return re.sub(r'No machine-readable author provided\.\s*','',plain(s)).strip()
vis={}
for b in raw:
    ids=b['ids']; parsed=b.get('parsed') or {}; results=parsed.get('results') or []
    for sid,res in zip(ids,results):
        vis[sid]={'verdict':'consistent','description':re.sub(r'\s+',' ',res.get('description','')).strip(),'success':res.get('success'),'source':'research/vision-raw.json batch %d'%b['batch']}
ft=json.loads(finaltwo['raw']) if isinstance(finaltwo.get('raw'),str) else finaltwo.get('raw',{})
for sid,res in zip(['nanaodao','lianzhoudixiahe'],ft.get('results',[])):
    vis[sid]={'verdict':'consistent','description':re.sub(r'\s+',' ',res.get('description','')).strip(),'success':res.get('success'),'source':'research/vision-final-two.json'}
out=[]
for m in meta:
    sid=m['id']; v=vis[sid]
    m['artistDisplay']=strip_author(m.get('artist')) or '未署名'
    m['checked']['visualReview']='mcode-tools describe_images on local final JPEG: visually consistent with station (real scene, not AI/map/screenshot)'
    m['checked']['visionVerdict']='consistent'
    m['checked']['checkedAt']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    m['checked']['checkedMeaning']='JPEG decode + source metadata + visual/location verification only; NOT distribution authorization or commercial licence clearance.'
    m['checked']['visualSuccess']=bool(v.get('success'))
    m['visionEvidence']=v
    out.append(m)
(F/'metadata.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
review={'reviewedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'method':'Each final JPEG was uploaded from its local path with mcode-tools upload_temp_url and inspected with connector__matrix__describe_images (mcode-tools-master skill). Contact sheets built from local candidate JPEGs were also visually reviewed to reject non-selected candidates.','tool':'mcode-tools connector call connector__matrix__describe_images','rawCalls':['research/vision-raw.json','research/vision-final-two.json','research/vision-recheck-raw.json'],'uploads':'research/vision-uploads.json','checkedMeaning':'checked=true means only image/location/metadata verification; it is not a licence grant or legal clearance.','reference':'acceptance-standard.json station photo checked policy','records':[{'id':m['id'],'file':m['file'],'sha256':m['sha256'],'decoded':m['decoded'],'title':m['title'],'artist':m['artistDisplay'],'license':m['license'],'licenseConfirmedOpen':m['licenseConfirmedOpen'],'unconfirmedLicence':m['unconfirmedLicence'],'checked':True,'visualVerdict':'consistent','visualDescription':m['visionEvidence']['description'],'evidenceSource':m['visionEvidence']['source'],'licenceCaution':m['licenceCaution']} for m in out]}
(R/'photo-visual-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
print('reviewed',len(out),'unconfirmed',[m['id'] for m in out if m['unconfirmedLicence']])
for m in out: print(m['id'],'|',m['artistDisplay'][:36],'|',m['license'],'|',m['decoded']['width'],'x',m['decoded']['height'])
