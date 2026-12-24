import json,time,concurrent.futures,urllib.parse,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HEAD={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/145.0'}
sites=json.loads((ROOT/'data/attractions.json').read_text('utf8'))['attractions']
titles={2:'Jinshanling',3:'Laolongtou',4:'Beidaihe District',5:'Baiyang Lake',6:'Xibaipo',7:'Longxing Temple',8:'Anji Bridge',9:'Eastern Qing tombs',10:'Western Qing tombs',11:'Yesanpo',12:'Baishi Mountain',13:'Zhangshiyan',14:'Cangyan Mountain',15:'Guangfu Ancient City',16:'Wahuang Palace',17:'Xiangtangshan Caves',18:'Kongshan Baiyun Cave',19:'Iron Lion of Cangzhou',20:'Thaiwoo Ski Resort'}
def fetch(s):
 i=int(s['id'][-2:]);title=titles.get(i,s['name']);out=ROOT/'research/source-summary'/(s['id']+'.json');out.parent.mkdir(parents=True,exist_ok=True)
 if out.exists():return out.read_text()
 found={}
 for lang in ['en','zh']:
  tt=title if lang=='en' else s['name'].replace('崇礼太舞滑雪小镇','太舞').replace('苍岩山桥楼殿','苍岩山').replace('山海关老龙头','老龙头').replace('北戴河鸽子窝公园','北戴河')
  u='https://'+lang+'.wikipedia.org/api/rest_v1/page/summary/'+urllib.parse.quote(tt)
  try:
   with urllib.request.urlopen(urllib.request.Request(u,headers=HEAD),timeout=45) as r:
    d=json.load(r);found[lang]=d;print(s['id'],lang,d.get('title'),d.get('coordinates'),flush=True)
  except Exception as e:print(s['id'],lang,repr(e),flush=True)
 q='https://www.wikidata.org/wiki/Special:EntityData/'+found.get('en',{}).get('wikibase_item','')+'.json'
 if q.endswith('/.json'):q=None
 doc={'id':s['id'],'requested_title':title,'lang_urls':{l:'https://'+l+'.wikipedia.org/api/rest_v1/page/summary/'+urllib.parse.quote(title if l=='en' else s['name']) for l in found},'summaries':found,'wikidata_url':q,'page_url':found.get('en',{}).get('content_urls',{}).get('desktop',{}).get('page') or found.get('zh',{}).get('content_urls',{}).get('desktop',{}).get('page')}
 out.write_text(json.dumps(doc,ensure_ascii=False,indent=2),'utf8');return s['id']
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:print(list(ex.map(fetch,sites)),flush=True)
