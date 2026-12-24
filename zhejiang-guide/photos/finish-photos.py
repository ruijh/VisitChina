from pathlib import Path
from PIL import Image
root=Path("E:/3D地图/zhejiang-guide/photos")
for ident,src in [("moganshan","moganshan20"),("xixi","xixi-source")]:
 p=root/"review"/(src+".jpg")
 Image.open(p).convert("RGB").save(root/"final"/(ident+".jpg"),quality=90)
for p in sorted((root/"final").glob("*.jpg")):
 try:
  im=Image.open(p); im.load()
  print(p.name,im.size,im.format,p.stat().st_size)
 except Exception as e:print("ERROR",p,e)
