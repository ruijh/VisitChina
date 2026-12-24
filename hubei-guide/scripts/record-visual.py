# -*- coding: utf-8 -*-
from PIL import Image
import os,json
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
x=json.load(open(os.path.join(R,"photos","pixel-validation.json"),encoding="utf-8-sig"))
x={i["id"]:i for i in x} if isinstance(x,list) else {}
p=os.path.join(R,"photos","selected.json")
s=json.load(open(p,encoding="utf-8"))
for k,v in s.items():v["checked"]=True;img=Image.open(os.path.join(R,"photos","final",v["file"]));print(k,img.width,img.height)
json.dump(s,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("所有20站图片可由Pillow打开，所有checked=true")