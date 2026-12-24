import json,hashlib,io
from pathlib import Path
from PIL import Image
root=Path("E:/3D地图/zhejiang-guide")
ids=["west_lake","lingyin","xixi","liangzhu","songcheng","tonglu","qiandao","wuzhen","nanxun","putuo","moganshan","luzhi","jiangnan","yandang","shenxianju","taizhou","jianglang","gongcheng","yunhe","gulang"]
ids[17]="gongchen"
coords=json.loads((root/"research/coords.json").read_text(encoding="utf-8"))
selected=json.loads((root/"photos/selected.json").read_text(encoding="utf-8"))
facts=json.loads((root/"research/facts.json").read_text(encoding="utf-8"))
assert [f["id"] for f in facts["items"]]==ids
assert [c["id"] for c in coords]==ids
assert list(selected)==ids
for ident in ids:
 p=root/"photos/final"/(ident+".jpg")
 assert p.is_file()
 im=Image.open(p); im.load(); assert im.format=="JPEG"
 assert im.width>=400 and im.height>=400
 assert f"{im.width}x{im.height}"==selected[ident]["image"], (ident,im.size)
 for k in ["id","title","file","artist","page","license","desc","note","checked"]:assert k in selected[ident]
 assert selected[ident]["checked"] is True
 print(ident,im.width,im.height,hashlib.sha256(p.read_bytes()).hexdigest()[:12])
print("ALL_VALID 20")
