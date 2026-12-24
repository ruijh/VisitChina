import urllib.request,hashlib,html,re,io
from pathlib import Path
from PIL import Image
root=Path("E:/3D地图/hebei-guide")
u="https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6a/Jinshangling2.jpg/1280px-Jinshangling2.jpg"
b=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0","Accept":"image/*"}),timeout=80).read();im=Image.open(io.BytesIO(b)).convert("RGB");f=root/"photos/raw/hebei_02.jpg";im.save(f,quality=90)
print(im.size,hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)
