# -*- coding: utf-8 -*-
import json,os,time,hashlib,io,requests
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CAN=os.path.join(ROOT,"photos","candidates"); META=os.path.join(ROOT,"research","place_photo_candidates.json"); MORE=os.path.join(ROOT,"research","commons_more.json")
S=requests.Session(); S.headers.update({"User-Agent":"GuangxiTravelMapResearch/1.0 (offline educational map; local research)"})
doc=json.load(open(META,encoding="utf-8")); more=json.load(open(MORE,encoding="utf-8")); by={s["id"]:s for s in doc["stations"]}
NEW={"xiangbishan":("象鼻山","桂林市",(25.2670,110.2950),"喀斯特孤峰/城市地标（象鼻山景区核心景观）"),"jingjiang":("靖江王城","桂林市",(25.2830,110.2980),"明代藩王府遗址/城垣建筑（王城景区代表点）")}
NOTES={"dashiwei":"乐业穿洞天坑（属乐业天坑群；大石围为天坑群代表点）","bama_panyang":"赐福湖（盘阳河下游河段）","tongling":"通灵大峡谷瀑布"}
removed=[s for s in doc["stations"] if s["id"] in ("bajiaozhai","sanniangwan")]
json.dump({"note":"无可用 Commons JPEG 候选，替换为象鼻山、靖江王城","eliminated":removed},open(os.path.join(ROOT,"research","photo_eliminated_stations.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
doc["stations"]=[s for s in doc["stations"] if s["id"] not in ("bajiaozhai","sanniangwan")]
by={s["id"]:s for s in doc["stations"]}
for st in more["stations"]:
    if not st.get("candidates"): continue
    sid=st["id"]
    if sid not in by:
        nm,city,fb,kind=NEW[sid]; d={"id":sid,"name":nm,"city":city,"query":nm,"fallback":{"lat":fb[0],"lng":fb[1]},"objectKind":kind,"nominatim":[],"candidates":[],"searchQuery":nm+" filetype:bitmap","searchError":None}; doc["stations"].append(d); by[sid]=d
    d=by[sid]; d["candidates"]=[]; d["searchError"]=None
    if sid=="dashiwei": d["name"]="乐业天坑群"
    for i,v in enumerate(st["candidates"],1):
        raw=None; used=None
        for u in [v["downloadUrl"],v["originalUrl"]]:
            for att in range(2):
                try:
                    r=S.get(u,timeout=35)
                    if r.status_code==200 and r.content[:2]==b"\xff\xd8" and len(r.content)>15000:
                        im=Image.open(io.BytesIO(r.content)); im.load()
                        if im.format=="JPEG" and im.size[0]>=400: raw=r.content; used=u; break
                    print("DLBAD",sid,r.status_code,len(r.content),flush=True)
                except Exception as e: print("DLERR",sid,repr(e)[:60],flush=True)
                time.sleep(1)
            if raw: break
        if not raw: continue
        fn=os.path.join(CAN,"%s_%d.jpg"%(sid,i)); open(fn,"wb").write(raw); im=Image.open(fn)
        rec={k:v[k] for k in v if k!="downloadUrl"}; rec.update({"file":os.path.relpath(fn,ROOT).replace("\\","/"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"width":im.size[0],"height":im.size[1],"downloadUrl":used,"downloadedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"via":"commons-web-fetch"})
        if sid in NOTES: rec["visualNote"]=NOTES[sid]
        d["candidates"].append(rec)
    json.dump(doc,open(META,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
    print("STATION",sid,"ok",len(d["candidates"]),flush=True)
print("TOTAL",sum(len(x["candidates"]) for x in doc["stations"]),"STATIONS",len(doc["stations"]),"EMPTY",[x["id"] for x in doc["stations"] if not x["candidates"]],"LOW",[x["id"] for x in doc["stations"] if 0<len(x["candidates"])<3],flush=True)
