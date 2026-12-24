import json,urllib.request,urllib.parse,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for lang in ('en','zh'):
 for i in range(1,21):
  p=root/f'research/source-summary/hebei_{i:02d}.json'
  d=json.loads(p.read_text('utf8'));s=d['summaries'].get(lang,{})
  if not s.get('title'):continue
  url=f'https://{lang}.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&prop=coordinates|extracts&explaintext=1&exintro=1&titles='+urllib.parse.quote(s['title'])
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as r:o=json.load(r)
   d[lang+'_details_url']=url;d[lang+'_details']=o;p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8');print(i,lang,s['title'],o.get('query',{}).get('pages',[])[0].get('coordinates'),flush=True)
  except Exception as e:print(i,lang,repr(e),flush=True)
  time.sleep(.2)