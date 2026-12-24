# -*- coding: utf-8 -*-
import json,re,html
from pathlib import Path
R=Path(__file__).resolve().parents[1]
out=[]
for p in sorted((R/'research'/'photos'/'raw-html').glob('*.html')):
 t=p.read_text(encoding='utf-8')
 cats=[]
 m=re.search(r'"wgCategories":([.*?(?:]})',sanitize if False else p.name)
 def text_for(pattern):
  m=re.search(pattern,t,re.S)
  if not m:return ''
  z=re.sub('<[^>]+>','',html.unescape(m.group(1)))
  return re.sub(r's+',' ',z).strip()
 m=re.search('"wgCategories":(\[.*?\]),',t)
 if m:
  try:cats=json.loads(m.group(1))
  except:pass
 pattern=r'"P2093":[.*?datavalue":{"value":"([^"]+)"'
 artist=text_for(pattern)
 lic=text_for(r'<span class="licensetpl_short"[^>]*>(.*?)</span>')
 desc=text_for(r'<td id="fileinfotpl_desc"[^>]*>.*?</td>s*<td[^>]*>(.*?)</td>')
 code=text_for('"wgCurRevisionId":([0-9]+)')
 out.append({'id':p.stem,'artist':artist,'license':lic,'categories':cats[:20],'desc':desc,'revision':code})
 print(p.stem,artist,lic,cats[:3],flush=True)
(R/'research'/'photo-metadata-extracted.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
