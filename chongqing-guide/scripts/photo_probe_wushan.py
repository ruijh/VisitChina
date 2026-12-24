import sys,json,time,requests
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[1]; UA={'User-Agent':'ChongqingTravelMap/1.0 (offline research photo check; contact: local-research@example.org)'}; API='https://commons.wikimedia.org/w/api.php'
def get(p):
  for a in range(4):
    try:
      r=requests.get(API,params={'action':'query','format':'json','formatversion':2,**p},headers=UA,timeout=30)
      if r.status_code==429: time.sleep(6+a*4); continue
      j=r.json()
      if 'error' in j: time.sleep(4+a*3); continue
      return j
    except Exception: time.sleep(3+a*3)
  return {}
II={'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':1600}
out={}; seen=set()
for pre in ['Xiaosanxia','小三峡','巫山','大宁河','Daning','Wushan']:
  j=get({'list':'allimages','aiprefix':pre,'ailimit':20,**II}); rows=[]
  for p in j.get('query',{}).get('allimages',[]):
    ii=(p.get('imageinfo') or [{}])[0]; rows.append((p['title'],ii.get('width'),ii.get('height'),ii.get('mime')))
  out['prefix:'+pre]=rows; print('PRE',pre,len(rows),[x[0][:45] for x in rows[:8]]); time.sleep(0.7)
for lat,lon,rad in [(31.115,109.905,12000),(31.17,109.95,15000),(31.07,109.88,5000)]:
  j=get({'generator':'geosearch','ggscoord':f'{lat}|{lon}','ggsradius':rad,'ggsnamespace':6,'ggslimit':30,**II})
  rows=[]; print('GEO',lat,lon,rad)
  for p in j.get('query',{}).get('pages',[]):
    if p['title'] in seen: continue
    seen.add(p['title']); ii=(p.get('imageinfo') or [{}])[0]
    rows.append((p['title'],ii.get('width'),ii.get('height')))
    print('  ',p['title'][:78],ii.get('width'),ii.get('height'))
  out['geo:%s,%s'%(lat,lon)]=rows; time.sleep(0.8)
(R/'research'/'photo-wushan-probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
