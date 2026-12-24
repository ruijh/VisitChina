import json,urllib.request,io,hashlib
from pathlib import Path
from PIL import Image
root=Path("E:/3D地图/hebei-guide");r=json.loads((root/"research/download-hebei_11.json").read_text("utf8"))
req=urllib.request.Request(r["url"].replace("6623da43af25f174574369100455192210","6623da43af25f1745743697100455192210"),headers={"User-Agent":"Mozilla/5.0","Referer":r["page"]})
with urllib.request.urlopen(req,timeout=80) as s:b=s.read()
d=root/"photos/raw"/(r["id"]+".jpg");im=Image.open(io.BytesIO(b)).convert("RGB");im.save(d,quality=90);print(r["id"],im.size,len(b),hashlib.sha256(d.read_bytes()).hexdigest(),flush=True)
(root/"photos/external-meta"/(r["id"]+".json")).write_text(json.dumps(r,ensure_ascii=False,indent=2),"utf8")