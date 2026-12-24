# -*- coding: utf-8 -*-
import json,re
from pathlib import Path
R=Path(__file__).resolve().parent;k=Path('E:/3D地图/gansu-guide/photos')
raw=json.loads((k/'missing-meta-raw.json').read_text(encoding='utf-8'))['query']['pages']
s=json.loads((R/'candidates.json').read_text(encoding='utf-8'))
for id,p,path in [('yangguan',raw[1],'yangguan.jpg'),('gansu_museum',raw[0],'gansu_museum.jpg')]:
 ii=p['imageinfo'][0];em=ii['extmetadata'];v=lambda key:' '.join(re.sub('<[^>]*>',' ',em.get(key,{}).get('value','')).split())
 full='candidates/'+id+'/'+path
 item=next((x for x in s['items'][id] if x['title']==p['title']),{})
 s['items'][id]=[x for x in s['items'][id] if x['title']!=p['title']]
 item.update({'page':ii['descriptionurl'],'title':p['title'],'width':ii.get('width'),'height':ii.get('height'),'artist':v('Artist'),'license':v('LicenseShortName') or '授权情况未确认','license_url':em.get('LicenseUrl',{}).get('value',''),'desc':v('ImageDescription'),'original':ii['url'],'local_candidate':full})
 s['items'][id].append(item)
(R/'candidates.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
