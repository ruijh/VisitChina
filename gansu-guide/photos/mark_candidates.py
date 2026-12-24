# -*- coding: utf-8 -*-
import json
from pathlib import Path
R=Path(__file__).resolve().parent
d=json.loads((R/'candidates.json').read_text(encoding='utf-8'))
for id,cards in d['items'].items():
 for c in cards:
  bad=id=='yangguan' and any(s in c['title'] for s in ['Yang Cheng Tong','Mang Yang','Ram City'])
  if bad:c['rejectedReason']='搜索词歧义，与敦煌阳关无关；不作为站点图片。'
  elif c.get('local_candidate'):
   c['verifiedVisualEvidence']=True
(R/'candidates.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
