import json,urllib.request,hashlib,time
from pathlib import Path
root=Path("E:/3D地图/hebei-guide");d=json.loads((root/"research/image-meta/hebei_02.json").read_text("utf8"));ii=d["result"]["query"]["pages"][0]["imageinfo"][0];u=ii["thumburl"];u=u.replace("?utm_source", "?origin=*&utm_source");p=root/"photos/raw/hebei_02.jpg"
req=urllib.request.Request(u,headers={"User-Agent":"hebei-guide/1.0 (one documented offline travel map)","Referer":ii["descriptionurl"],"Accept":"image/*"})
try:
 with urllib.request.urlopen(req,timeout=90) as r:b=r.read()
 p.write_bytes(b);print("download",len(b),hashlib.sha256(b).hexdigest(),flush=True)
except Exception as e: print(repr(e),flush=True)
