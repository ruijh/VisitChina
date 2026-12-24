import json,urllib.request,hashlib
from pathlib import Path
from PIL import Image
r={"id":"hebei_12","url":"https://govt.chinadaily.com.cn/images/201905/24/5ce75af4498e079efefd7a05.jpeg","page":"https://govt.chinadaily.com.cn/s/201812/19/WS5ce75af4498e079e68021920/baishi-whitestone-mountain-baoding.html","artist":"China Daily / 来源页未列独立摄影作者","license":"未确认开放许可","note":"河北保定白石山实景；版权归属见原页，无另行商用授权承诺。"}
root=Path(__file__).resolve().parents[1];d=root/"photos/raw"/(r["id"]+".jpg");d.parent.mkdir(parents=True,exist_ok=True)
req=urllib.request.Request(r["url"],headers={"User-Agent":"Mozilla/5.0","Referer":r["page"]})
with urllib.request.urlopen(req,timeout=50) as s: b=s.read()
(d.parent/(r["id"]+".src")).write_bytes(b)
try:
 import io,base64
 im=Image.open(io.BytesIO(b)).convert("RGB");im.save(d,quality=90)
 print(r["id"],"JPEG",im.size,hashlib.sha256(d.read_bytes()).hexdigest(),"origin",len(b))
except Exception as e:print(r["id"],"decode fail",repr(e))
d=root/"photos/external-meta";d.mkdir(exist_ok=True)
(d/(r["id"]+".json")).write_text(json.dumps(r,ensure_ascii=False,indent=2),"utf8")
