import subprocess,json,os
from PIL import Image
ids=["west_lake","lingyin","xixi","liangzhu","songcheng","tonglu","qiandao","wuzhen","nanxun","putuo","moganshan","luzhi","jiangnan","yandang","shenxianju","taizhou","jianglang","gongchen","yunhe","gulang"]
for ident in ids:
 im=Image.open("E:/3D地图/zhejiang-guide/photos/final/"+ident+".jpg")
 r=subprocess.run(["mcode-tools.cmd","upload-temp-url","E:/3D地图/zhejiang-guide/photos/final/"+ident+".jpg"],capture_output=True,text=True,encoding="utf-8",errors="replace")
 try:
  d=json.loads(r.stdout[r.stdout.find("{"):])
  print(json.dumps({"id":ident,"temp":d.get("temp_url"),"bytes":d.get("bytes"),"size":[im.width,im.height]}),flush=True)
 except Exception:print(json.dumps({"id":ident,"error":r.stdout[-300:]+r.stderr[-300:]}))
