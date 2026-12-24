# -*- coding: utf-8 -*-
import json,os,time,hashlib,io,urllib.parse,requests
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CAN=os.path.join(ROOT,"photos","candidates"); META=os.path.join(ROOT,"research","place_photo_candidates.json"); MORE=os.path.join(ROOT,"research","commons_more.json")
S=requests.Session(); S.headers.update({"User-Agent":"Mozilla/5.0 GuangxiTravelMapResearch/1.0 (offline educational map; local research)"})
doc=json.load(open(META,encoding="utf-8")); by={s["id"]:s for s in doc["stations"]}; more={s["id"]:s for s in json.load(open(MORE,encoding="utf-8"))["stations"]}
time.sleep(25)
for sid in ("tongling","dashiwei"):
    d=by[sid]; cs=more.get(sid,{}).get("candidates",[]); d["candidates"]=[]
    for v in cs:
        if len(d["candidates"])>=2: break
        fnm=v["title"].replace("File:",""); u="https://commons.wikimedia.org/wiki/Special:FilePath/"+urllib.parse.quote(fnm)+"?width=1400"
        raw=None; used=None
        for att in range(4):
            try:
                r=S.get(u,timeout=40,allow_redirects=True)
                if r.status_code==200 and r.content[:2]==b"\xff\xd8" and len(r.content)>15000:
                    im=Image.open(io.BytesIO(r.content)); im.load()
                    if im.format=="JPEG" and im.size[0]>=400: raw=r.content; used=r.url; break
                print("BAD",sid,att,r.status_code,r.headers.get("retry-after"),len(r.content),flush=True)
            except Exception as e: print("ERR",sid,att,repr(e)[:60],flush=True)
            time.sleep(30 if att==0 else 40)
        if not raw: continue
        i=len(d["candidates"])+1; fn=os.path.join(CAN,"%s_%d.jpg"%(sid,i)); open(fn,"wb").write(raw); im=Image.open(fn)
        rec={k:v[k] for k in v if k!="downloadUrl"}; rec.update({"file":os.path.relpath(fn,ROOT).replace("\\","/"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"width":im.size[0],"height":im.size[1],"downloadUrl":used,"downloadedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"via":"commons-special-filepath"})
        if sid=="dashiwei": rec["visualNote"]="乐业穿洞天坑（属乐业天坑群；大石围为天坑群代表点）"
        if sid=="tongling": rec["visualNote"]="通灵大峡谷瀑布"
        d["candidates"].append(rec); time.sleep(6)
    json.dump(doc,open(META,"w",encoding="utf-8"),ensure_ascii=False,indent=2); print("STATION",sid,"ok",len(d["candidates"]),flush=True)
print("TOTAL",sum(len(x["candidates"]) for x in doc["stations"]),"EMPTY",[x["id"] for x in doc["stations"] if not x["candidates"]],flush=True)
