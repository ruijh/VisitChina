import json,urllib.request,urllib.parse,io,hashlib,html,re
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1];old=json.loads((root/"research/interval-candidates.json").read_text("utf8"))
for r in json.loads((root/"research/next-sites.json").read_text("utf8")):
 try:
  u="https://upload.wikimedia.org/wikipedia/commons/"+r["url"] if r["sourceType"]=="commons" else r["url"]
  req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0","Accept":"image/*","Referer":urllib.parse.quote(r["page"],safe=":/%?=&")})
  with urllib.request.urlopen(req,timeout=60) as s:b=s.read()
  im=Image.open(io.BytesIO(b)).convert("RGB");f=root/"photos/raw"/(r["id"]+".jpg");im.save(f,quality=90)
  p=root/"photos/external-meta"/(r["id"]+".json");p.write_text(json.dumps({**r,"image_url":u,"decoded_size":list(im.size),"sha256":hashlib.sha256(f.read_bytes()).hexdigest()},ensure_ascii=False,indent=2),"utf8");print(r["id"],im.size,flush=True)
 except Exception as e:print(r["id"],repr(e),flush=True)
