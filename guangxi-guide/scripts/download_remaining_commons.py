# -*- coding: utf-8 -*-
import json,os,time,hashlib,io,requests
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CAN=os.path.join(ROOT,"photos","candidates"); META=os.path.join(ROOT,"research","place_photo_candidates.json"); REM=os.path.join(ROOT,"research","commons_remaining.json")
S=requests.Session(); S.headers.update({"User-Agent":"GuangxiTravelMapResearch/1.0 (offline educational map; local research)"})
doc=json.load(open(META,encoding="utf-8")); by={s["id"]:s for s in doc["stations"]}; rem=json.load(open(REM,encoding="utf-8"))
for st in rem["stations"]:
    if not st.get("candidates"): continue
    d=by[st["id"]]; d["candidates"]=[]; d["searchError"]=None
    for i,v in enumerate(st["candidates"],1):
        raw=None; used=None
        for u in [v["downloadUrl"],v["originalUrl"]]:
            for att in range(2):
                try:
                    r=S.get(u,timeout=35)
                    if r.status_code==200 and r.content[:2]==b"\xff\xd8" and len(r.content)>15000:
                        im=Image.open(io.BytesIO(r.content)); im.load()
                        if im.format=="JPEG" and im.size[0]>=400: raw=r.content; used=u; break
                    print("DLBAD",st["id"],r.status_code,len(r.content),flush=True)
                except Exception as e: print("DLERR",st["id"],repr(e)[:60],flush=True)
                time.sleep(1)
            if raw: break
        if not raw: continue
        fn=os.path.join(CAN,"%s_%d.jpg"%(st["id"],i)); open(fn,"wb").write(raw); im=Image.open(fn)
        d["candidates"].append({**{k:v[k] for k in v if k!="downloadUrl"},"file":os.path.relpath(fn,ROOT).replace("\\","/"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"width":im.size[0],"height":im.size[1],"downloadUrl":used,"downloadedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"via":"commons-web-fetch"})
    json.dump(doc,open(META,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
    print("STATION",st["id"],"ok",len(d["candidates"]),flush=True)
print("TOTAL",sum(len(x["candidates"]) for x in doc["stations"]),"EMPTY",[x["id"] for x in doc["stations"] if not x["candidates"]],flush=True)
