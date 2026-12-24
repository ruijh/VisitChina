import urllib.request,urllib.parse,json,time
from pathlib import Path
root=Path(r'E:\3D地图\hebei-guide\research')
def getx(params):
 url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)
 req=urllib.request.Request(url,headers={'User-Agent':'HebeiAttractionReferenceMap/1.0 research offline prototype'})
 with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
out=[]
for i in range(1,8):
 t=f'Kongshan Baiyun Cave ({i:02d}).jpg';froot=root/'image-meta'/'kongshan';froot.mkdir(parents=True,exist_ok=True)
 meta=getx({'action':'query','format':'json','titles':'File:'+t,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':'1280'})
 (froot/f'{i:02d}.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
 page=next(iter(meta.get('query',{}).get('pages',{}).values()));ii=page.get('imageinfo',[{}])[0];u=ii.get('thumburl') or ii.get('url');m=ii.get('extmetadata',{})
 dest=root.parent/'photos'/'raw'/f'kongshan_{i:02d}.jpg';status=None
 if u:
  try:
   with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'HebeiAttractionReferenceMap/1.0'}),timeout=60) as rr,open(dest,'wb') as f:
    while True:
     b=rr.read(1048576)
     if not b:break
     f.write(b)
   status=dest.stat().st_size
  except Exception as e: status=str(e)
 out.append({'title':t,'url':u,'author':m.get('Artist',{}).get('value'),'license':m.get('LicenseShortName',{}).get('value'),'license_url':m.get('LicenseUrl',{}).get('value'),'path':str(dest) if isinstance(status,int) else None,'bytes':status});print(out[-1],flush=True);time.sleep(1)
(root/'kongshan-candidates.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
