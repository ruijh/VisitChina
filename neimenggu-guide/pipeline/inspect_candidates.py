import json
from http_utils import ROOT
p=ROOT/'research/raw/commons-candidates.json'
d=json.loads(p.read_text(encoding='utf-8'))
for q in d['queries']:
 print('\n',q['id'],q['query'],'count',q.get('resultCount'),q.get('error',''))
 for x in q.get('items',[])[:12]:
  ii=x['imageinfo'];m=ii.get('extmetadata',{})
  print(x['index'],x['title'],'|',ii.get('url'),'|',ii.get('width'),ii.get('height'),'|',m.get('LicenseShortName',{}).get('value'),'|',(x.get('coordinates') or [{}])[0].get('lat'),(x.get('coordinates') or [{}])[0].get('lon'))
