# -*- coding: utf-8 -*-
import json
from pathlib import Path
f=Path(__file__).resolve().parents[1]/'photos'/'photo-plan.json'
a=json.loads(f.read_text(encoding='utf-8'))
for x in a:
 if x['id']=='beijing_09':x['name']='2014.08.17.155256 Prince Gong’s Mansion Beijing.jpg'
 if x['id']=='beijing_18':x['name']='Beijing man and Shandingdong man statues in the Zhoukoudian Site Museum.jpg'
f.write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf-8')
