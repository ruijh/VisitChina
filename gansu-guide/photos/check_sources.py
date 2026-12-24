# -*- coding: utf-8 -*-
import json
from pathlib import Path
R=Path(__file__).resolve().parent
p=json.loads((R/'selected_paths.json').read_text(encoding='utf-8'))
print(p)
for f in ['commons-meta-raw.json','missing-meta-raw.json']:
 print(f)
 j=json.loads((R/f).read_text(encoding='utf-8'))['query']['pages']
 for x in j:print(x['title'],x['imageinfo'][0]['descriptionurl'])
