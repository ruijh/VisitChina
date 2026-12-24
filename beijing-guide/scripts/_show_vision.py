import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\3D地图\beijing-guide\research\vision\tool-report-01-05.json"
t=open(p,encoding="utf-8-sig").read(); d=json.loads(t[t.find("{"):])
print(type(d).__name__, list(d.keys()) if isinstance(d,dict) else len(d))
rs = d.get("results") if isinstance(d,dict) else d
for i,x in enumerate(rs):
    print("==",i, x.get("success"), str(x.get("description") or x.get("error"))[:220].replace("\n"," "))
