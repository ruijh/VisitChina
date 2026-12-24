# -*- coding: utf-8 -*-
import os,json,runpy,shutil,hashlib
from PIL import Image,ImageDraw
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"));sm={s["id"]:s for s in d["stations"]}
sel={"dianchi":2,"xishan-longmen":2,"dali-ancient-city":2,"shilin":1,"three-pagodas":1,"erhai":1,"lijiang-ancient-city":2,"jade-dragon-snow-mountain":1,"tiger-leaping-gorge":1,"lugu-lake":1,"yuanyang-rice-terraces":2,"jianshui-ancient-city":2,"puzhehei":2,"tengchong-rehai":3,"xishuangbanna-tropical-botanical-garden":1,"fuxian-lake":1,"yuanmou-earth-forest":2}
replacement=json.load(open(os.path.join(ROOT,"research","photo-replacements.json"),encoding="utf-8"));rm={x["stationId"]:x["file"] for x in replacement}
os.makedirs(os.path.join(ROOT,"photos","final"),exist_ok=True);out=[]
for sid,n in sel.items():
    rows=json.load(open(os.path.join(ROOT,"photos","candidates",sid,"candidates.json"),encoding="utf-8"));rows=[x for x in rows if x.get("file") and os.path.isfile(os.path.join(ROOT,x["file"]))][:3];r=rows[n-1]
    assert r["stationId"]==sid and r.get("file") and min(r["width"],r["height"])>=400,(sid,r)
    dest=os.path.join(ROOT,"photos","final",sid+".jpg");shutil.copyfile(os.path.join(ROOT,r["file"]),dest)
    assert hashlib.sha256(open(dest,"rb").read()).hexdigest()==r["sha256"]
    out.append({"stationId":sid,"sourceCandidate":r["file"],"candidateIndex":n,"title":r["title"],"finalFile":"photos/final/"+sid+".jpg","status":"provisional-single-final-review-pending"})
for sid,source in rm.items():
    rows=json.load(open(os.path.join(ROOT,"photos","candidates",sid,"candidates.json"),encoding="utf-8")); r=next(x for x in rows if x.get("file")==source)
    shutil.copyfile(os.path.join(ROOT,source),os.path.join(ROOT,"photos","final",sid+".jpg"))
    out.append({"stationId":sid,"sourceCandidate":source,"title":r["title"],"finalFile":"photos/final/"+sid+".jpg","status":"provisional-title-evidence-and-review-pending"})
json.dump(out,open(os.path.join(ROOT,"research","photo-selection.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("provisional finals",len(out))
# Use already verified exact-title categories from the generic downloader after this preparation.