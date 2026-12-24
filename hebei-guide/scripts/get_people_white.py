import urllib.request,json,io,hashlib
from pathlib import Path
from PIL import Image
r=Path("E:/3D地图/hebei-guide")
u="http://he.people.com.cn/NMediaFile/2020/0601/LOCAL202006011116000413899241756.jpg"
b=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=70).read();im=Image.open(io.BytesIO(b)).convert("RGB");p=r/"photos/raw/hebei_12.jpg";im.save(p,quality=90);print("WHITE",im.size,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
meta={"id":"hebei_12","page":"http://he.people.com.cn/n2/2020/0603/c192235-34055558.html","source":"人民网河北频道白石山恢复开放报道","url":u,"artist":"来源页摄影作者待核","license":"未确认开放许可","visual_pending":True}
(r/"photos/external-meta/hebei_12.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),"utf8")