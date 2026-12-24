import urllib.request,json
from pathlib import Path
from PIL import Image
root=Path(r'E:\3D地图\hebei-guide');url='https://www.lincheng.gov.cn/content/14060';out={}
try:
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as r:
  b=r.read();print(r.status,r.geturl(),len(b),flush=True);txt=b.decode('utf-8','ignore')
 (root/'research'/'lincheng-baiyun.html').write_text(txt,encoding='utf-8');t=txt.split('<script',1)[0]
 print(t[:5000],flush=True)
except Exception as e:print(str(e),flush=True)
