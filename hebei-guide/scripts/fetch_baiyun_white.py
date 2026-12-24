import json,urllib.request,urllib.parse,io,hashlib
from pathlib import Path
from PIL import Image
root=Path("E:/3D地图/hebei-guide")
items=[{"id":"hebei_12","url":"http://www.chinanews.com/cr/2019/0107/1800905067.jpg","page":"http://news.china.com.cn/2019-01/07/content_74348838.htm","artist":"中国网／报道页署名待核","license":"未确认开放许可","desc":"河北白石山悬空玻璃栈道（候选）","note":"并非另行授权；画面须单独确认。"},{"id":"hebei_12_alt","url":"http://i3.sinaimg.cn/ty/outdoor/idx/2014/0915/U11[身份证18位_REDACTED]4245.jpg","page":"http://sports.sina.com.cn/outdoor/2014-09-15/123413679.shtml","artist":"新浪户外／报道页署名待核","license":"未确认开放许可","desc":"白石山玻璃栈道（候选）"}]
for r in items:
 try:
  with urllib.request.urlopen(urllib.request.Request(r["url"],headers={"User-Agent":"Mozilla/5.0"}),timeout=60) as s:b=s.read()
  im=Image.open(io.BytesIO(b)).convert("RGB");f=root/"photos/raw"/(r["id"]+".jpg");im.save(f,quality=90);print(r["id"],im.size,hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)
  (root/"photos/external-meta"/(r["id"]+".json")).write_text(json.dumps(r,ensure_ascii=False,indent=2),"utf8")
 except Exception as e:print(r["id"],repr(e))
for url in ["https://www.wikidata.org/wiki/Special:EntityData/Q135438558.json","https://zh.wikipedia.org/api/rest_v1/page/summary/白石山"]:
 try:
  b=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=50).read();(root/"research/baiyun-body.json").write_bytes(b);print("source",len(b),flush=True)
 except Exception as e:print(repr(e))
