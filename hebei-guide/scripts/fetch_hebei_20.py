import json,urllib.request,hashlib
from pathlib import Path
from PIL import Image
r={"id":"hebei_20","url":"https://news.cgtn.com/news/2021-11-21/Live-Thaiwoo-Ski-Resort-in-north-China-s-Zhangjiakou-City-15mMpx0H8JO/img/e0fa09e1ce474cd59063c68c6b60be92/e0fa09e1ce474cd59063c68c6b60be92-750.png","page":"https://news.cgtn.com/news/2021-11-21/Live-Thaiwoo-Ski-Resort-in-north-China-s-Zhangjiakou-City-15mMpx0H8JO/index.html","artist":"CGTN / 来源页未列独立摄影作者","license":"未确认开放许可","note":"崇礼太舞滑雪小镇实拍；仅用PNG源转JPEG，无另行商用授权承诺。"}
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
