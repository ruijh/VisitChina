# -*- coding: utf-8 -*-
import os,json,hashlib
from PIL import Image,ImageDraw,ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for folder in sorted((p for p in os.scandir(os.path.join(ROOT,"photos","candidates")) if p.is_dir()),key=lambda p:p.name):
    fp=os.path.join(folder.path,"candidates.json")
    if not os.path.isfile(fp):continue
    data=json.load(open(fp,encoding="utf-8")); rows=[x for x in data if x.get("file") and os.path.isfile(os.path.join(ROOT,x["file"]))]
    if not rows:continue
    preferred=[x for x in rows if x.get("query","").startswith("incategory:") and x.get("query")!="incategory:Ganden Sumtseling Monastery"]
    if preferred: rows=preferred
    rows=rows[:3]; canvas=Image.new("RGB",(480*len(rows),355),(245,245,242));d=ImageDraw.Draw(canvas)
    for j,row in enumerate(rows):
        im=Image.open(os.path.join(ROOT,row["file"])).convert("RGB"); im.thumbnail((470,315)); canvas.paste(im,(480*j+(480-im.width)//2,30+(315-im.height)//2))
        d.text((480*j+10,8),"CANDIDATE %d"%(j+1),fill="black")
        d.text((480*j+10,350),"SHA %s | %s"%(row["sha256"][:8],row.get("license","unknown")),fill="black",anchor="ls")
    canvas.save(os.path.join(folder.path,"contact-sheet.jpg"),quality=91)
print("contacts generated")
d=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"))
rows=[x for f in os.scandir(os.path.join(ROOT,"photos","candidates")) if f.is_dir() for x in (json.load(open(os.path.join(f.path,"candidates.json"),encoding="utf-8")) if os.path.isfile(os.path.join(f.path,"candidates.json")) else []) if x.get("file")]
p=os.path.join(ROOT,"research","progress.json");pr=json.load(open(p,encoding="utf-8"));pr["stages"]["3"].update({"candidates":len(rows),"stationsWithCandidates":len(set(x["stationId"] for x in rows)),"finalPhotos":0,"visuallyChecked":0,"usageConfirmed":0,"selection":"contact sheets ready; no automatic pass"});json.dump(pr,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({"candidates":len(rows),"stations":len(set(x["stationId"] for x in rows)),"forbiddenLicenses":list(set(x.get("license") for x in rows if "fair" in x.get("license","").lower()))},ensure_ascii=False))