import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open(r"E:\3D地图\beijing-guide\research\vision\report-01-20.json",encoding="utf-8"))
for x in d["results"][16:]:
    print("====",x["id"],x["success"])
    print(x["description"])
