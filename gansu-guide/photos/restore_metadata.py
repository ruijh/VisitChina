import json
from pathlib import Path
R=Path(__file__).resolve().parent
data=json.loads((R/"candidates.json").read_text(encoding="utf-8"))["items"]
data["labrang"]=[x for x in data["labrang"] if x["title"]=="File:Labrang01.jpg"]
card=data["labrang"][0]
card["artist"]="Christopher M. Cline（源页照片说明）"
card["license"]="CC BY 2.5"
card["visualCheck"]="山坡俯瞰河谷、密集寺院僧舍及红色殿堂，支持拉卜楞寺整体聚落环境。"
(R/"candidates.json").write_text(json.dumps({"items":data},ensure_ascii=False,indent=2),encoding="utf-8")
j=json.loads((R/"view_19.json").read_text(encoding="utf-8"))["results"]
v=json.loads(j)["results"][0]
v["id"]="labrang"
(R/"vision-labrang.json").write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding="utf-8")