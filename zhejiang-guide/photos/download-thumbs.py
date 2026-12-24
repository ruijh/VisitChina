import requests,json,io
from PIL import Image
urls=json.load(open("E:/3D地图/zhejiang-guide/photos/thumb-data.json",encoding="utf-8"))
for ident,u in urls.items():
 try:
  r=requests.get(u,timeout=40,headers={"User-Agent":"ZhejiangGuide-PhotoResearch/1.0"})
  r.raise_for_status()
  im=Image.open(io.BytesIO(r.content)).convert("RGB")
  print(ident,im.size,len(r.content))
  if im.width<400 or im.height<400: raise ValueError("too_small")
  im.save("E:/3D地图/zhejiang-guide/photos/final/"+ident+".jpg",quality=90)
 except Exception as e: print(ident,"FAILED",repr(e))
