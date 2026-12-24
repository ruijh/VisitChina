# -*- coding: utf-8 -*-
import json, os, time, re, hashlib, html, io, requests
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CAN=os.path.join(ROOT,"photos","candidates"); META=os.path.join(ROOT,"research","place_photo_candidates.json")
UA={"User-Agent":"GuangxiTravelMapResearch/1.0 (offline educational map; local research)"}; S=requests.Session(); S.headers.update(UA)
EN={"yulong_river":"Yulong River","longji":"Longji Rice Terraces","bajiaozhai":"Bajiaozhai","huangyao":"Huangyao","beihai_silver":"Beihai Silver Beach","sanniangwan":"Sanniang Bay","detian":"Detian Falls","youyiguan":"Friendship Pass","huashan":"Huashan Rock Art","tongling":"Tongling Grand Canyon","dashiwei":"Dashiwei Tiankeng","bama_panyang":"Panyang River","qingxiushan":"Qingxiu Mountain","wuzhou_qilou":"Qilou","maoershan":"Mao'ershan","xingping":"Xingping, Yangshuo","guilin_lijiang":"Li River","chengyang":"Chengyang Bridge","longtan":"Longtan Park","weizhou":"Weizhou Island"}
def strip(s):
    s=re.sub(r"<[^>]+>","",s or ""); return re.sub(r"\s+"," ",html.unescape(s)).strip()
def meta_for(title):
    p={"action":"query","format":"json","titles":title,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600}
    try:
        j=S.get("https://commons.wikimedia.org/w/api.php",params=p,timeout=12).json()
        pg=list(j.get("query",{}).get("pages",{}).values())
        if pg and "imageinfo" in pg[0]: return pg[0],pg[0]["imageinfo"][0]
    except Exception as e: print("METAERR",title[:30],repr(e)[:50],flush=True)
    return None,None
def add(doc,st,pg,ii):
    if not ii or ii.get("mime")!="image/jpeg" or (ii.get("width") or 0)<800: return 0
    url=ii.get("thumburl") or ii.get("url"); raw=None
    for att in range(2):
        try:
            dr=S.get(url,timeout=20)
            if dr.status_code==200 and dr.content[:2]==b"\xff\xd8" and len(dr.content)>20000:
                im=Image.open(io.BytesIO(dr.content)); im.load()
                if im.format=="JPEG" and im.size[0]>=400: raw=dr.content; break
            print("DLBAD",st["id"],dr.status_code,len(dr.content),flush=True)
        except Exception as e: print("DLERR",st["id"],repr(e)[:50],flush=True)
        time.sleep(1.5)
    if raw is None: return 0
    cidx=len(st["candidates"])+1; fn=os.path.join(CAN,"%s_%d.jpg"%(st["id"],cidx)); open(fn,"wb").write(raw); im=Image.open(fn); em=ii.get("extmetadata") or {}; g=lambda k: strip((em.get(k) or {}).get("value",""))
    st["candidates"].append({"file":os.path.relpath(fn,ROOT).replace("\\","/"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"width":im.size[0],"height":im.size[1],"title":pg.get("title"),"page":ii.get("descriptionurl"),"originalUrl":ii.get("url"),"downloadUrl":url,"artist":g("Artist") or g("Credit"),"license":g("LicenseShortName"),"licenseUrl":g("LicenseUrl"),"credit":g("Credit")[:200],"description":g("ImageDescription")[:300],"downloadedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"via":"commons-search" if st.get("_via")=="search" else "enwiki-lead"})
    return 1
doc=json.load(open(META,encoding="utf-8"))
for st in doc["stations"]:
    if st.get("candidates"): continue
    sid=st["id"]; q=st["searchQuery"]; err=None; pages=[]
    for att in range(2):
        try:
            j=S.get("https://commons.wikimedia.org/w/api.php",params={"action":"query","format":"json","generator":"search","gsrnamespace":6,"gsrsearch":q,"gsrlimit":8,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600},timeout=8).json()
            if "query" in j: pages=sorted(j["query"].get("pages",{}).values(),key=lambda p:p.get("index",99)); break
            err=str(j.get("error",j))[:90]
        except Exception as e: err=repr(e)[:80]
        time.sleep(1)
    st["_via"]="search"
    for pg in pages:
        if len(st["candidates"])>=3: break
        add(doc,st,pg,(pg.get("imageinfo") or [{}])[0]); time.sleep(0.3)
    if not st["candidates"]:
        st["_via"]="enwiki"; title=EN.get(sid,""); pi=None
        try:
            j=S.get("https://en.wikipedia.org/w/api.php",params={"action":"query","format":"json","titles":title,"prop":"pageimages","piprop":"original|name","redirects":1},headers=UA,timeout=10).json()
            pg0=(list(j.get("query",{}).get("pages",{}).values()) or [{}])[0]; pi=pg0.get("pageimage")
        except Exception as e: err=(err or "")+" enwiki:"+repr(e)[:50]
        if pi:
            pg,ii=meta_for("File:"+pi); add(doc,st,pg or {"title":"File:"+pi},ii)
            if not ii:
                try:
                    u=S.get("https://en.wikipedia.org/w/api.php",params={"action":"query","format":"json","titles":title,"prop":"pageimages","piprop":"original","redirects":1},headers=UA,timeout=10).json(); src=(list(u["query"]["pages"].values())[0].get("original") or {}).get("source")
                    if src: st["fallbackUrl"]=src
                except Exception: pass
        st["searchError"]=(err or "no results")+" | enwiki:"+str(title)
    else: st["searchError"]=None
    st.pop("_via",None); json.dump(doc,open(META,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
    print("STATION",sid,"ok",len(st["candidates"]),"err",st.get("searchError"),flush=True)
print("TOTAL",sum(len(x["candidates"]) for x in doc["stations"]),"FAILED",[x["id"] for x in doc["stations"] if not x["candidates"]],"LOW",[x["id"] for x in doc["stations"] if 0<len(x["candidates"])<3],flush=True)
