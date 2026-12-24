import urllib.request,time
from pathlib import Path
root=Path(__file__).resolve().parents[1];p=root/'data/osm/china-latest.osm.pbf';p.parent.mkdir(parents=True,exist_ok=True)
url='https://download.geofabrik.de/asia/china-latest.osm.pbf'
req=urllib.request.Request(url,headers={'User-Agent':'hebei-guide/1.0'})
with urllib.request.urlopen(req,timeout=300) as r:
 print('HTTP',r.status,'length',r.headers.get('Content-Length'),flush=True)
 with p.open('wb') as f:
  while True:
   b=r.read(4*1024*1024)
   if not b:break
   f.write(b)
   print('downloaded',p.stat().st_size,flush=True)
print('DONE',p.stat().st_size,flush=True)
