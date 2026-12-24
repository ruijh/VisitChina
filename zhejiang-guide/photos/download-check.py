import requests,json,os,io
from PIL import Image
urls=json.load(open("E:/3D地图/zhejiang-guide/photos/source-data.json",encoding="utf-8"))
out={}
os.makedirs("E:/3D地图/zhejiang-guide/photos/final",exist_ok=True)
for ident,u in urls.items():
 try:
  r=requests.get(u,timeout=35,headers={"User-Agent":"ZhejiangGuide-PhotoResearch/1.0"})
  r.raise_for_status()
  im=Image.open(io.BytesIO(r.content)).convert("RGB")
  w,h=im.size
  if w<400 or h<400: raise ValueError("too small: %sx%s"%(w,h))
  im.save("E:/3D地图/zhejiang-guide/photos/final/"+ident+".jpg","JPEG",quality=90)
  out[ident]={"ok":True,"sourceSize":[w,h],"bytes":len(r.content)}
 except Exception as e: out[ident]={"ok":False,"error":str(e)}
print(json.dumps(out,ensure_ascii=False))
