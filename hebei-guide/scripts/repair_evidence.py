from pathlib import Path
import json,urllib.request
from PIL import Image
root=Path(r'E:\3D地图\hebei-guide');p=root/'research'/'kongshan-candidates.json'
if p.exists() and p.stat().st_size>0: p.unlink()
for name in ['hebei_19','hebei_20']:
 p=root/'research'/'image-meta'/f'{name}.json'
 if p.exists() and p.stat().st_size>0:
  d=json.loads(p.read_text(encoding='utf-8'));page=next(iter(d.get('query',{}).get('pages',{}).values()),{});ii=page.get('imageinfo',[{}])[0];print(name,ii,flush=True)
url='http://www.he.xinhuanet.com/20160825/3228995_p3.jpg'
d=root/'photos'/'raw'/'hebei_18_government.jpg'
try:
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=45) as r,open(d,'wb') as f:f.write(r.read())
 with Image.open(d) as im:
  print('洞里实景',im.size,im.format,flush=True)
  im.convert('RGB').thumbnail((1200,900));im.convert('RGB').save(root/'photos'/'final'/'hebei_18.jpg','JPEG',quality=86)
except Exception as e:print(e,flush=True)
