# -*- coding: utf-8 -*-
import json,re
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
s=json.loads((R/'candidates.json').read_text(encoding='utf-8'))
raw=json.loads((R/'missing-meta-raw.json').read_text(encoding='utf-8'))['query']['pages']
s['items']['yangguan']=[x for x in s['items']['yangguan'] if x['title']!='File:New Exhibition Building of the Gansu Provincial Museum.jpg']
s['items']['gansu_museum']=[x for x in s['items']['gansu_museum'] if x['title']!='File:Yangguan.jpg']
def create(page,id):
 ii=page['imageinfo'][0];em=ii['extmetadata'];v=lambda k:' '.join(re.sub('<[^>]*>',' ',em.get(k,{}).get('value','')).split())
 dest=R/'candidates'/id/(id+'.jpg')
 with Image.open(dest) as im:im.load()
 return {'page':ii['descriptionurl'],'title':page['title'],'width':ii.get('width'),'height':ii.get('height'),'artist':v('Artist'),'license':v('LicenseShortName') or '授权情况未确认','license_url':em.get('LicenseUrl',{}).get('value',''),'desc':v('ImageDescription'),'original':ii['url'],'local_candidate':str(dest.relative_to(R)).replace('\\','/')}
for page,id in [('yangguan',raw[1]),('gansu_museum',raw[0])]:
 # tuples intentionally normalized below by actual source
 pass
for id,page in [('yangguan',raw[1]),('gansu_museum',raw[0])]:
 s['items'][id]=[x for x in s['items'][id] if x['title']!=page['title']]
 s['items'][id].append(create(page,id))
(R/'candidates.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
