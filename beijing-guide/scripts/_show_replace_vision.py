import json,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R=Path(r"E:\3D地图\beijing-guide")
t=(R/"research"/"vision"/"tool-report-replace.json").read_text(encoding="utf-8-sig"); d=json.loads(t[t.find("{"):])
for i,x in enumerate(d["results"]):
    print("====",i,x.get("success")); print((x.get("description") or x.get("error")))
