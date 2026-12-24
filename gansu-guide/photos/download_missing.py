# -*- coding: utf-8 -*-
import json,subprocess,re,time
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
raw=json.loads((R/'missing-meta-raw.json').read_text(encoding='utf-8'))['query']['pages']
s=json.loads((R/'candidates.json').read_text(encoding='utf-8'))
ids=['yangguan','gansu_museum','labrang']
for id,p in zip(ids,raw):
 ii=p['imageinfo'][0];em=ii['extmetadata'];v=lambda k:' '.join(re.sub('<[^>]*>',' ',em.get(k,{}).get('value','')).split())
 dest=R/'candidates'/id/(id+'.jpg')
 dest.parent.mkdir(parents=True,exist_ok=True)
 if not dest.exists():
  for n in range(3):
   try:
    import urllib.request
    u=ii.get('thumburl') or ii['url']
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'gansu-guide-photo-research/1.0'}),timeout=60) as f:dest.write_bytes(f.read())
    break
   except Exception as e:
    print(id,'RETRY',n,str(e),flush=True);time.sleep(4+n*3)
 if dest.exists():
  with Image.open(dest) as im:im.load();print(id,im.size,flush=True)
  c={'page':ii['descriptionurl'],'title':p['title'],'width':ii['width'],'height':ii['height'],'artist':v('Artist'),'license':v('LicenseShortName') or '授权情况未确认','license_url':em.get('LicenseUrl',{}).get('value',''),'desc':v('ImageDescription'),'original':ii['url'],'url':ii.get('thumburl') or ii['url'],'camera_lat':em.get('GPSLatitude',{}).get('value'),'camera_lng':em.get('GPSLongitude',{}).get('value'),'local_candidate':str(dest.relative_to(R)).replace('\\','/')}
  arr=s['items'][id]=[x for x in s['items'][id] if x['title']!=p['title']]
  arr.append(c)
  (R/'candidates.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
