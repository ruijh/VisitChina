import json,urllib.request,io,hashlib
from pathlib import Path
from PIL import Image
root=Path("E:/3D地图/hebei-guide")
for r in json.loads((root/"research/interval-candidates.json").read_text("utf8")):
 try:
  req=urllib.request.Request(r["url"],headers={"User-Agent":"Mozilla/5.0","Referer":__import__("urllib.parse",fromlist=["quote"]).quote(r["page"],safe=":/%?=&")})
  with urllib.request.urlopen(req,timeout=90) as s:b=s.read()
  im=Image.open(io.BytesIO(b)).convert("RGB");dest=root/"photos/raw"/(r["id"]+".jpg");im.save(dest,quality=90)
  meta=root/"photos/external-meta"/(r["id"]+".json");meta.write_text(json.dumps(r,ensure_ascii=False,indent=2),"utf8");print(r["id"],im.size,hashlib.sha256(dest.read_bytes()).hexdigest(),flush=True)
 except Exception as e:print(r["id"],repr(e),flush=True)
