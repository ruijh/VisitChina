import json,os,time,hashlib,io,urllib.parse,requests
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CAN=os.path.join(ROOT,"photos","candidates"); META=os.path.join(ROOT,"research","place_photo_candidates.json")
doc=json.load(open(META,encoding="utf-8")); rem=[s for s in doc["stations"] if s["id"]=="maoershan"]
json.dump({"note":"猫儿山 Commons 候选实为牛至属花卉（同名异物），无真实广西猫儿山开放图，替换为容县真武阁","eliminated":rem},open(os.path.join(ROOT,"research","photo_eliminated_maoershan.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
doc["stations"]=[s for s in doc["stations"] if s["id"]!="maoershan"]
m=json.load(open(os.path.join(ROOT,"research","zhenwuge_meta.json"),encoding="utf-8"))
S=requests.Session(); S.headers.update({"User-Agent":"GuangxiTravelMapResearch/1.0 (offline map)"})
src=m["downloadUrl"].replace("https://",""); u="https://images.weserv.nl/?url="+urllib.parse.quote(src,safe="")+"&w=1600&output=jpg"
raw=None
for att in range(3):
    r=S.get(u,timeout=45)
    if r.status_code==200 and r.content[:2]==b"\xff\xd8":
        im=Image.open(io.BytesIO(r.content)); im.load(); raw=r.content; break
    print("BAD",r.status_code,r.text[:80],flush=True); time.sleep(3)
if not raw: raise SystemExit("download failed")
fn=os.path.join(CAN,"zhenwuge_1.jpg"); open(fn,"wb").write(raw); im=Image.open(fn)
rec={**m,"file":"photos/candidates/zhenwuge_1.jpg","bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"width":im.size[0],"height":im.size[1],"downloadUrl":u,"downloadedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"via":"commons-thumb-via-weserv-proxy"}
doc["stations"].append({"id":"zhenwuge","name":"容县真武阁","city":"玉林市","query":"容县真武阁","fallback":{"lat":23.1319,"lng":110.5579},"objectKind":"明代木构楼阁/古建筑（真武阁本体代表点）","nominatim":[],"candidates":[rec],"searchQuery":"容县真武阁","searchError":None})
json.dump(doc,open(META,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("OK",im.size,len(doc["stations"]),sum(len(s["candidates"]) for s in doc["stations"]))
