# -*- coding: utf-8 -*-
from pathlib import Path
import re,html,json
p=Path(__file__).resolve().parents[1]/'research'/'photos'/'raw-html'/'beijing_15.html'
text=p.read_text(encoding='utf-8')
for word in ['P2093','licensetpl_short','fileinfotpl_aut']:
 for i in [m.start() for m in re.finditer(word,text)][:3]:
  print(word,text[max(200):i+750] if False else text[i:i+750])
