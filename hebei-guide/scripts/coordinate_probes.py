import json,urllib.request,urllib.parse
from pathlib import Path
root=Path(__file__).resolve().parents[1]
titles=['Zhengding','Zhangshiyan','Yesanpo National Park','Baiyang Lake','Qiaolou Hall','Thaiwoo']
for t in titles:
 u='https://nominatim.openstreetmap.org/search?format=json&limit=10&polygon=0&accept-language=zh&q='+urllib.parse.quote(t+', Hebei')
 try:
  with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'HebeiOfflineTravelMap/1.0'}),timeout=70) as r:d=json.load(r)
  print(t,[(x.get('name'),x.get('lat'),x.get('lon'),x.get('type'),x.get('class'),x.get('osm_type'),x.get('osm_id'),x.get('display_name')) for x in d],flush=True)
 except Exception as e:print(t,repr(e),flush=True)
