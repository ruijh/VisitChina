import json,urllib.request,hashlib
from pathlib import Path
from PIL import Image
r={"id":"hebei_13","url":"https://govt.chinadaily.com.cn/images/202207/19/62d643e8498ea27454ae23f1.jpeg","page":"https://govt.chinadaily.com.cn/s/202207/19/WS62d643e8498eaf9279dddd/zhangshiyan-scenic-area-known-for-its-magnificent-landforms-with-red-rocks.html","artist":"China Daily / 来源页未列独立摄影作者","license":"未确认开放许可","note":"中国日报河北政府频道嶂石岩实景；版权归属见原页，无另行商用授权承诺。"}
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
