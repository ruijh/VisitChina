# -*- coding: utf-8 -*-
"""Fetch plain-text summaries for the 20 sources already listed; retain per-URL evidence."""
import concurrent.futures,datetime,hashlib,json
from pathlib import Path
import requests
R=Path(__file__).resolve().parents[1]
items=json.loads((R/'research/facts.json').read_text(encoding='utf-8'))['items'];jobs={}
for f in items:
 for url in f['sources']:
  if any(s in url for s in ['wikipedia.org/wiki/','whly.tj.gov.cn','www.tjbwg.cn','www.mzhoudeng.com','www.nmmc.cc','www.jzrdfjq.cn','teda.gov.cn']):jobs[url]=1
s=requests.Session();s.headers['User-Agent']='TianjinOfflineGuide/1.0 (station fact verification)'
def one(url):
 out={'url':url,'retrievedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 try:
  r=s.get(url,timeout=45);out.update(httpStatus=r.status_code,bytes=len(r.content),sha256=hashlib.sha256(r.content).hexdigest());r.raise_for_status()
  if 'wikipedia.org' in url:
   title=url.rsplit('/wiki/',1)[1];api='https://'+url.split('/')[2]+'/w/api.php'
   a=s.get(api,params={'action':'query','prop':'extracts','exintro':'1','explaintext':'1','format':'json','formatversion':'2','titles':title},timeout=40);a.raise_for_status();d=a.json();text=d['query']['pages'][0].get('extract','');out.update(url=url,apiUrl=a.url,text=text,bytes=len(a.content),sha256=hashlib.sha256(a.content).hexdigest())
  else:out['text']=r.text
  out['retrieved']=bool(out.get('text'))
 except Exception as e:out.update(retrieved=False,error=repr(e))
 return out
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:ev=list(pool.map(one,jobs))
obj={'retrievedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'note':'Source evidence only; recurring opening and fares are displayed with recheck limitations. Wiki extracts are summaries under the linked page license, not asserted current guide guarantees.','responses':ev}
(R/'research/station-fact-evidence.json').write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')
for e in ev:print(e.get('retrieved'),e['url'],e.get('bytes'),e.get('error',''),len(e.get('text','')),flush=True)
print('SUCCESS',sum(e.get('retrieved',False) for e in ev),'/',len(ev))
