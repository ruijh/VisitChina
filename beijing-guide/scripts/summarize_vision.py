import json,sys,re
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R=Path(r"E:\3D地图\beijing-guide")
files=[("01-05",range(1,6)),("06-10",range(6,11)),("11-15",range(11,16)),("16-20",range(16,21))]
out={"tool":"mcode-tools connector__matrix__describe_images","source":"local photos/final/*.jpg uploaded via upload_temp_url","results":[]}
for label,rng in files:
    t=(R/"research"/"vision"/f"tool-report-{label}.json").read_text(encoding="utf-8-sig")
    d=json.loads(t[t.find("{"):])
    for i,idx in enumerate(rng):
        x=d["results"][i]
        item={"id":f"beijing_{idx:02d}","success":bool(x.get("success")),"description":x.get("description") or "","error":x.get("error") or ""}
        out["results"].append(item)
        desc=item["description"].replace("\n"," ")
        print("====",item["id"],"OK" if item["success"] else "FAIL", "len",len(desc))
        print(desc[:180])
        print("...",desc[-220:])
(R/"research"/"vision"/"report-01-20.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("SUCCESS",sum(1 for x in out["results"] if x["success"]),"of",len(out["results"]))
