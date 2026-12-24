import subprocess,json
ids=["moganshan","luzhi","jiangnan","yandang","shenxianju","taizhou","jianglang","gongchen","yunhe","gulang"]
for ident in ids:
 r=subprocess.run(["mcode-tools","upload-temp-url","E:/3D地图/zhejiang-guide/photos/final/"+ident+".jpg"],capture_output=True,text=True,encoding="utf-8",errors="replace")
 try:
  d=json.loads(r.stdout[r.stdout.find("{"):])
  print(json.dumps({"id":ident,"temp":d.get("t_url"),"bytes":d.get("bytes")}))
 except Exception:print(json.dumps({"id":ident,"error":r.stdout[-300:]+r.stderr[-300:]}))
