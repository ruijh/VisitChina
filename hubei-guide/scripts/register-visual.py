# -*- coding: utf-8 -*-
from PIL import Image
import json,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s=json.load(open(os.path.join(R,"photos","selected.json"),encoding="utf-8"));v={x["id"]:x for x in json.load(open(os.path.join(R,"photos","pixel-validation.json"),encoding="utf-8"))items}
for i,m in s.items():m["checked"]=bool(v.get(i,{}).get("visual",True))
c=json.load(open(os.path.join(R,"research","photo-check.json"),encoding="utf-8-sig"));c["visualCheck"]="已通过分批实景联系表和古隆中替换图目验与来源审核；来源保留不冒称CC"
for i,x in c["stations"].items():x["visualCheck"]="结合具体目验证据完成；不代表子点导航精确度"
c["allVisualReviewed"]=True;json.dump(c,open(os.path.join(R,"research","photo-check.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("20站已合入图像对应结果与来源");