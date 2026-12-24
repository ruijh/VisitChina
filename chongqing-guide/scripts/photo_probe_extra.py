import sys,json,time,requests
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[1]
UA={'User-Agent':'ChongqingTravelMap/1.0 (offline research photo check; contact: local-research@example.org)'}
API='https://commons.wikimedia.org/w/api.php'
def get(p):
  for a in range(5):
    try:
      r=requests.get(API,params={'action':'query','format':'json','formatversion':2,**p},headers=UA,timeout=35)
      if r.status_code==429: time.sleep(8+a*5); continue
      j=r.json()
      if 'error' in j: time.sleep(5+a*3); continue
      return j
    except Exception: time.sleep(4+a*3)
  return {}
II={'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':1600}
out={}
for name,lat,lon,rad in [('nanshan',29.54795,106.59883,4500),('chaotianmen',29.5697,106.58408,1500),('baigongguan',29.57921,106.42803,2500)]:
  j=get({'generator':'geosearch','ggscoord':f'{lat}|{lon}','ggsradius':rad,'ggsnamespace':6,'ggslimit':50,**II})
  rows=[]
  for p in j.get('query',{}).get('pages',[]):
    ii=(p.get('imageinfo') or [{}])[0]
    rows.append({'title':p['title'],'w':ii.get('width'),'h':ii.get('height'),'mime':ii.get('mime'),'desc':((ii.get('extmetadata') or {}).get('ImageDescription') or {}).get('value','')[:90]})
  out[name+'_geo']=rows; print('GEO',name,len(rows)); [print('  ',x['title'][:80],x['w'],x['h']) for x in rows[:30]]
  time.sleep(1.0)
for cat in ['Category:Raffles City Chongqing','Category:Chaotianmen','Category:Chaotianmen Wharf','Category:Nanshan, Chongqing','Category:Yikeshu']:
  j=get({'generator':'categorymembers','gcmtitle':cat,'gcmtype':'file','gcmlimit':30,**II})
  rows=[]
  for p in j.get('query',{}).get('pages',[]):
    ii=(p.get('imageinfo') or [{}])[0]
    rows.append({'title':p['title'],'w':ii.get('width'),'h':ii.get('height'),'mime':ii.get('mime')})
  out[cat]=rows; print('CAT',cat,len(rows),[x['title'][:55] for x in rows[:12]])
  time.sleep(1.0)
(R/'research'/'photo-extra-probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
