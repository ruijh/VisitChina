import json,sys
sys.stdout.reconfigure(encoding="utf-8")
f=json.load(open(r"E:\3D地图\beijing-guide\research\facts.json",encoding="utf-8"))
print("top keys",list(f.keys()),"items",len(f["items"]))
for x in f["items"][14:]:
    print(json.dumps(x,ensure_ascii=False,indent=1))
