# -*- coding: utf-8 -*-
from research_sources import get
from pathlib import Path
import json,urllib.parse
ROOT=Path(__file__).resolve().parents[1]
Q={
'shanxi_09':'雁门关 (忻州市)','shanxi_17':'绵山风景名胜区','shanxi_20':'南禅寺 (五台县)',
'shanxi_16':'太行山大峡谷八泉峡'}
res=[]
for sid,q in Q.items():
    d=json.loads(get('https://zh.wikipedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','prop':'extracts|coordinates|info','explaintext':1,'exintro':1,'colimit':1,'inprop':'url','titles':q,'format':'json','formatversion':2})))
    print(sid,q,json.dumps(d,ensure_ascii=False)[:3000]);res.append(d)
(ROOT/'research/entity_sources.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
