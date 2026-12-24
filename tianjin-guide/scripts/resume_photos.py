# -*- coding: utf-8 -*-
"""One batched metadata query then delayed thumbnail downloads; no original-big retries."""
import hashlib,html,io,json,os,re,time
from pathlib import Path
from PIL import Image
import requests
R=Path(__file__).resolve().parents[1]
rows=json.loads((R/'photos/candidates.json').read_text(encoding='utf-8'))['items']
lib=json.loads((R/'photos/library.json').read_text(encoding='utf-8'))
old={x['id']:x for x in lib['items']}
s=requests.Session();s.headers['User-Agent']='TianjinOfflineGuide/1.0 (https://commons.wikimedia.org/wiki/User:TianjinOfflineGuide; geographic photo provenance) PythonRequests/2'
req=json.loads((R/'scripts/photo-requests.json').read_text(encoding='utf-8'))
response=s.get(req['base'],params=req['params'],timeout=75)
print('batch API',response.status_code,flush=True)
result={}
if response.status_code==200:
 (R/'research/photo-remaining-metadata.json').write_text(response.text,encoding='utf-8')
 for p in response.json().get('query',{}).get('pages',[]):
  result[p['title']]=p
else:response.raise_for_status()
def clean(x):return html.unescape(re.sub(r'<[^>]*>','',x or '')).replace('\n',' ').strip()
def get(url,path):
 if path.is_file():return path.read_bytes()
 time.sleep(1.5)
 response=s.get(url,timeout=60)
 response.raise_for_status()
 if len(response.content)<1000:raise ValueError('No usable image body')
 path.parent.mkdir(parents=True,exist_ok=True)
 path.with_suffix(path.suffix+'.part').write_bytes(response.content)
 os.replace(path.with_suffix(path.suffix+'.part'),path)
 return response.content
out=[]
for q in rows:
 x=old.get(q['id'],dict(q))
 if 'originalDecoded' in x:
  out.append(x);print('cached',q['id'],flush=True);continue
 if q.get('manualURL'):out.append(x);continue
 try:
  title=q['title'] if q['id']!='tianjin_18' else 'File:National Maritime Museum of China 20211002.jpg'
  p=result[title];ii=p['imageinfo'][0];m=ii.get('extmetadata',{})
  x.update(title=title,page=ii['descriptionurl'],artist=clean(m.get('Artist',{}).get('value')),license=clean(m.get('LicenseShortName',{}).get('value')) or '未确认许可',licenseURL=m.get('LicenseUrl',{}).get('value',''),sourceDescription=clean(m.get('ImageDescription',{}).get('value')),categories=m.get('Categories',{}).get('value','').split('|'),latitude=m.get('GPSLatitude',{}).get('value'),longitude=m.get('GPSLongitude',{}).get('value'),gpsDatum=m.get('GPSMapDatum',{}).get('value',''),originalURL=ii['url'].split('?')[0],previewURL=(ii.get('thumburl') or ii['url']).split('?')[0],originalDimensions=[ii['width'],ii['height']],checked=False)
  raw=get(x['previewURL'],R/'photos/original'/(q['id']+'.jpg'))
  with Image.open(io.BytesIO(raw)) as im:
   im.load();assert im.format in ('JPEG','PNG');assert min(im.size)>=400
   x['originalDecoded']={'size':list(im.size),'format':im.format,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
   im.convert('RGB').save(R/'photos/candidates'/(q['id']+'.jpg'),quality=90)
  x.pop('error',None);x['metadataStatus']='official metadata and bytes verified; autonomous visual identification pending'
  print('downloaded',q['id'],x['originalDecoded']['size'],flush=True)
 except Exception as e: x['error']=repr(e);print('ERROR',q['id'],repr(e),flush=True)
 out.append(x)
 (R/'photos/library.json').write_text(json.dumps({'items':out},ensure_ascii=False,indent=2),encoding='utf-8')
print('TOTAL',sum('originalDecoded' in x for x in out),'OF',len(out))
