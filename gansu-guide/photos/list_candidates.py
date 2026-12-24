# -*- coding: utf-8 -*-
import json
from pathlib import Path
R=Path(__file__).resolve().parent
s=json.loads((R/'candidates.json').read_text(encoding='utf-8'))['items']
for id in s:
 print(id)
 for c in s[id]:
  if c.get('local_candidate') and (R/c['local_candidate']).is_file():
   print(c['title'],c['local_candidate'],c.get('camera_lat'),c.get('camera_lng'),c.get('desc','')[:100])
