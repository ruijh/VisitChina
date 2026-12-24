import json,time,urllib.parse,urllib.request,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
UA='Mozilla/5.0 (compatible; HebeiOfflineTravelMap/1.0)'
def get(url):
 for a in range(4):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=50) as r:return json.load(r)
  except Exception as e:
   print('retry',url,repr(e),flush=True);time.sleep(15+a*15)
 raise RuntimeError(url)
def api(params):
 p={**params,'format':'json','formatversion':'2'}
 return get('https://zh.wikipedia.org/w/api.php?'+urllib.parse.urlencode(p))
sites=json.loads((ROOT/'data/attractions.json').read_text(encoding='utf8'))['attractions']
for i,s in enumerate(sites):
 p=ROOT/'research/source-zh'/f"{s['id']}.json";p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():continue
 print(s['id'],s['name'],flush=True)
 try:
  title=s['name'].replace('崇礼太舞滑雪小镇','太舞滑雪小镇').replace('苍岩山桥楼殿','苍岩山').replace('嶂石岩','嶂石岩风景区').replace('山海关老龙头','老龙头').replace('北戴河鸽子窝公园','北戴河')
  data=api({'action':'query','titles':title,'prop':'coordinates|pageimages|extracts|pageprops','colimit':'max','piprop':'original','exintro':1,'explaintext':1,'redirects':1})
  p.write_text(json.dumps({'id':s['id'],'title':title,'article_url':'https://zh.wikipedia.org/wiki/'+urllib.parse.quote(title),'response':data},ensure_ascii=False,indent=2),encoding='utf8')
  print('saved',p,flush=True)
 except Exception as e:print('ERROR',s['id'],repr(e),flush=True)
 time.sleep(8)
