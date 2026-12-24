import json,urllib.parse,requests
R=r'E:\3D地图\guangxi-guide\research\commons_more.json'
v=next(s for s in json.load(open(R,encoding='utf-8'))['stations'] if s['id']=='dashiwei')['candidates'][0]
H={'User-Agent':'GuangxiTravelMapResearch/1.0 (offline map)'}
tries=[v['downloadUrl'],v['originalUrl'],'https://commons.wikimedia.org/wiki/Special:FilePath/'+urllib.parse.quote(v['title'].replace('File:',''))+'?width=1200']
for i,t in enumerate(tries):
 u='https://images.weserv.nl/?url='+urllib.parse.quote(t.replace('https://',''),safe='')+'&w=1200&output=jpg'
 try:
  r=requests.get(u,headers=H,timeout=40); print(i,r.status_code,len(r.content),r.content[:4],r.text[:90] if len(r.content)<1000 else '')
 except Exception as e: print(i,'ERR',repr(e)[:70])
