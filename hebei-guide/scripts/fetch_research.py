import json, os, sys, time, urllib.parse, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
UA='HebeiOfflineTravelMap/1.0 (educational offline map; per-site provenance)'
def api(host,params,retries=4):
 p=dict(params);p.setdefault('format','json');p.setdefault('formatversion','2')
 url='https://'+host+'/w/api.php?'+urllib.parse.urlencode(p)
 for attempt in range(retries):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':UA})
   with urllib.request.urlopen(req,timeout=60) as r:return json.load(r),url
  except Exception as e:
   print('RETRY',host,repr(e),flush=True);time.sleep(2+attempt*3)
 raise RuntimeError(url)
def clean(v):
 if not isinstance(v,str):return v
 from html import unescape
 import re
 return unescape(re.sub('<[^>]+>',' ',v)).strip()
def main():
 out=ROOT/'research'/'source-meta';out.mkdir(parents=True,exist_ok=True)
 sites=json.loads((ROOT/'research'/'site-queries.json').read_text(encoding='utf-8'))
 for s in sites:
  target=out/(s['id']+'.json')
  if target.exists():
   print('SKIP',s['id'],flush=True);continue
  print('SITE',s['id'],s['query'],flush=True)
  try:
   wd,du=api('www.wikidata.org',{'action':'wbsearchentities','search':s['query'],'language':'en','limit':8})
   candidates=wd.get('search',[]);q=candidates[0]['id'] if candidates else None
   entities={};eu=None
   if q:entities,eu=api('www.wikidata.org',{'action':'wbgetentities','ids':q,'languages':'en|zh','props':'labels|descriptions|claims|sitelinks'})
   commons,cu=api('commons.wikimedia.org',{'action':'query','generator':'search','gsrsearch':s['query'],'gsrnamespace':6,'gsrlimit':8,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':1400})
   photos=[]
   for p in sorted(commons.get('query',{}).get('pages',[]),key=lambda p:p.get('index',999)):
    ii=(p.get('imageinfo') or [{}])[0];em=ii.get('extmetadata',{})
    photos.append({'title':p.get('title'),'page':ii.get('descriptionurl'),'url':ii.get('thumburl') or ii.get('url'),'original':ii.get('url'),'categories':clean(em.get('Categories',{}).get('value')),'description':clean(em.get('ImageDescription',{}).get('value')),'artist':clean(em.get('Artist',{}).get('value')),'license':em.get('LicenseShortName',{}).get('value'),'license_url':em.get('LicenseUrl',{}).get('value'),'gps_lat':em.get('GPSLatitude',{}).get('value'),'gps_lng':em.get('GPSLongitude',{}).get('value'),'gps_datum':em.get('GPSMapDatum',{}).get('value')})
   data={**s,'wikidata_query_url':du,'wikidata_results':candidates,'wikidata_url':eu,'entity':entities,'commons_query_url':cu,'candidates':photos}
   target.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');print('OK',s['id'],len(photos),'photos',flush=True)
  except Exception as e:
   (out/(s['id']+'.error.json')).write_text(json.dumps({**s,'error':repr(e)},ensure_ascii=False,indent=2),encoding='utf-8');print('ERROR',s['id'],repr(e),flush=True)
  time.sleep(.5)
if __name__=='__main__':main()
