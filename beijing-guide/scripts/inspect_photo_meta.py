import re,json,html
from pathlib import Path
R=Path(__file__).resolve().parents[1]
p=R/'research'/'photos'/'raw-html'
rows=[]
for q in sorted(p.glob('*.html')):
 t=q.read_text(encoding='utf-8')
 def m(pattern):
  v=re.search(pattern,t,re.S)
  if not v:return None
  x=html.unescape(v.group(1));x=re.sub(r'<[^>]+>',' ',x);x=re.sub(r's+',' ',x)
  return x.strip()
 row={'id':q.stem,'categories':m(r'"wgCategories":([.*?]),'),'author_html':m(r'"P2093":[{"mainsnak":{"snaktype":"value".*?"datavalue":{"value":"(.*?)"'),'lic':m(r'licensetpl_short"[^>]*>(.*?)</span>'),'date':m(r'<td id="fileinfotpl_date"[^>]*>.*?</td>s*<td[^>]*>(.*?)</td>')}
 rows.append(row)
print(json.dumps(rows,ensure_ascii=False,indent=2)[:16000])
