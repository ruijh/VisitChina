import json,os,time,hashlib,io,urllib.parse,requests
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CAN=os.path.join(ROOT,"photos","candidates"); META=os.path.join(ROOT,"research","place_photo_candidates.json"); MORE=os.path.join(ROOT,"research","commons_more.json")
S=requests.Session(); S.headers.update({"User-Agent":"GuangxiTravelMapResearch/1.0 (offline map)"})
doc=json.load(open(META,encoding="utf-8")); d=next(s for s in doc["stations"] if s["id"]=="dashiwei"); cs=next(s for s in json.load(open(MORE,encoding="utf-8"))["stations"] if s["id"]=="dashiwei")["candidates"]; d["candidates"]=[]
for v in cs:
    if len(d["candidates"])>=2: break
    for base in (v["downloadUrl"],):
        src=base.replace("https://",""); u="https://images.weserv.nl/?url="+urllib.parse.quote(src,safe="")+"&w=1400&output=jpg"
        try:
            r=S.get(u,timeout=45); im=Image.open(io.BytesIO(r.content)); im.load()
            if r.status_code==200 and r.content[:2]==b"\xff\xd8" and im.format=="JPEG" and im.size[0]>=400:
                i=len(d["candidates"])+1; fn=os.path.join(CAN,"dashiwei_%d.jpg"%i); open(fn,"wb").write(r.content)
                rec={k:v[k] for k in v if k!="downloadUrl"}; rec.update({"file":os.path.relpath(fn,ROOT).replace("\\","/"),"bytes":len(r.content),"sha256":hashlib.sha256(r.content).hexdigest(),"width":im.size[0],"height":im.size[1],"downloadUrl":u,"downloadedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"via":"commons-thumb-via-weserv-proxy","visualNote":"乐业穿洞天坑（属乐业天坑群；大石围为天坑群代表点）"})
                d["candidates"].append(rec); print("OK",fn,im.size,flush=True); break
            print("BAD",r.status_code,len(r.content),flush=True)
        except Exception as e: print("ERR",repr(e)[:70],flush=True)
        time.sleep(2)
json.dump(doc,open(META,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("TOTAL",sum(len(x["candidates"]) for x in doc["stations"]),"EMPTY",[x["id"] for x in doc["stations"] if not x["candidates"]],flush=True)
