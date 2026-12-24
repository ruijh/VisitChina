# -*- coding: utf-8 -*-
"""Get source proofs and original JPEGs. Automatic parsing is not visual verification."""
import hashlib, html, io, json, os, re, time
from pathlib import Path
from PIL import Image
import requests
ROOT=Path(__file__).resolve().parents[1]
rows=json.loads((ROOT/'photos/candidates.json').read_text(encoding='utf-8'))['items']
s=requests.Session();s.headers['User-Agent']='TianjinOfflineGuide/1.0 (https://commons.wikimedia.org/wiki/User:TianjinOfflineGuide; civic offline travel research) PythonRequests/2'
out=[]
def clean(x):return html.unescape(re.sub(r'<[^>]*>','',str(x or ''))).replace('\n',' ').strip()
for row in rows:
 rec=dict(row);rec['checked']=False
 try:
  if 'title' in row:
   ps={'action':'query','format':'json','formatversion':'2','prop':'imageinfo','iiprop':'url|extmetadata|size','iiurlwidth':'1280','titles':row['title']}
   for n in range(4):
    try:r=s.get('https://commons.wikimedia.org/w/api.php',params=ps,timeout=60);r.raise_for_status();d=r.json();break
    except Exception:
     if n==3:raise
     time.sleep(n+1)
   p=d.get('query',{}).get('pages',[{}])[0];i=p.get('imageinfo',[{}])[0];m=i.get('extmetadata',{})
   if not i.get('url'):raise ValueError('Commons file missing ' + row['title'])
   rec.update(page=i['descriptionurl'],artist=clean(m.get('Artist',{}).get('value')),license=clean(m.get('LicenseShortName',{}).get('value')) or '未确认开放许可',licenseURL=m.get('LicenseUrl',{}).get('value',''),sourceDescription=clean(m.get('ImageDescription',{}).get('value')),categories=m.get('Categories',{}).get('value','').split('|'),latitude=m.get('GPSLatitude',{}).get('value'),longitude=m.get('GPSLongitude',{}).get('value'),gpsDatum=m.get('GPSMapDatum',{}).get('value',''),originalURL=i['url'].split('?')[0],previewURL=(i.get('thumburl') or i['url']).split('?')[0],originalDimensions=[i.get('width'),i.get('height')])
  else:
   rec.update(originalURL=row['manualURL'],previewURL=row['manualURL'],sourceDescription='天津市文化和旅游局文章明确配图：蓟州溶洞彩色钟乳石')
  def get(url,dest):
   if dest.is_file():return dest.read_bytes()
   for n in range(4):
    try:
     rr=s.get(url,timeout=75);rr.raise_for_status()
     if not rr.content:raise ValueError('Zero bytes')
     dest.parent.mkdir(parents=True,exist_ok=True)
     dest.with_suffix(dest.suffix+'.part').write_bytes(rr.content)
     os.replace(dest.with_suffix(dest.suffix+'.part'),dest)
     return rr.content
    except Exception:
     if n==3:raise
     time.sleep(n*2+1)
  original=ROOT/'photos/original'/(row['id']+('.png' if 'manualURL' in row else '.jpg'))
  raw=get(rec['originalURL'],original)
  with Image.open(io.BytesIO(raw)) as im:
   im.load();rec['originalDecoded']={'size':list(im.size),'format':im.format,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
   assert rec['originalDecoded']['size'][0]>=400 and rec['originalDecoded']['size'][1]>=400
  preview=ROOT/'photos/candidates'/(row['id']+'.jpg')
  raw2=get(rec['previewURL'],preview)
  with Image.open(io.BytesIO(raw2)) as im:
   im.load()
   if im.format!='JPEG':
    im.convert('RGB').save(preview,quality=90)
    raw2=preview.read_bytes()
   rec['previewDecoded']={'size':list(im.size),'format':im.format,'sha256':hashlib.sha256(raw2).hexdigest(),'bytes':len(raw2)}
  rec['metadataStatus']='source metadata read, visual check pending'
  print(row['id'],rec.get('page'),rec['originalDecoded']['size'],flush=True)
 except Exception as e:
  rec['error']=repr(e);print(row['id'],repr(e),flush=True)
 out.append(rec)
 (ROOT/'photos/library.json').write_text(json.dumps({'items':out},ensure_ascii=False,indent=2),encoding='utf-8')
print('downloaded',sum('originalDecoded' in x for x in out),'of',len(rows))
