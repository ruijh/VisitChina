# -*- coding: utf-8 -*-
import json,re,html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for p in sorted((ROOT/'research'/'photos'/'raw-html').glob('*.html')):
 t=p.read_text(encoding='utf-8');target=ROOT/'research'/'photos'/(p.stem+'-metadata.json')
 if not target.exists():continue
 r=json.loads(target.read_text(encoding='utf-8'))
 m=re.search(r'"wgCategories":(\[[^]]*\]),',t)
 if m:r['wikiCategories']=json.loads(m.group(1))
 for f,v in [('artist_candidate',r'"P2093":\[\{"mainsnak":\{"snaktype":"value".*?"datavalue":\{"value":"(.*?)"') ,('license_candidate',r'<span class="licensetpl_short"[^>]*>([\s\S]*?)</span>')]:
  m=re.search(v,t)
  if m:r[f]=re.sub('<[^>]*>',' ',html.unescape(m.group(1))).strip()
 r['metadata_extracted_from_saved_html']=True
 target.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
 print(p.stem,r.get('artist_candidate'),r.get('license_candidate'),r.get('wikiCategories',[])[:3])
