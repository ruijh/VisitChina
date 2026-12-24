# -*- coding: utf-8 -*-
import json, os, time, re, hashlib, html, io, requests
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CAN=os.path.join(ROOT,"photos","candidates"); os.makedirs(CAN,exist_ok=True)
META=os.path.join(ROOT,"research","place_photo_candidates.json")
UA={"User-Agent":"GuangxiTravelMapResearch/1.0 (offline educational map; local research)"}
Q={"guilin_lijiang":"漓江","yulong_river":"遇龙河","xingping":"兴坪","longji":"龙脊梯田","maoershan":"猫儿山","bajiaozhai":"八角寨","huangyao":"黄姚古镇","wuzhou_qilou":"梧州骑楼","chengyang":"程阳风雨桥","longtan":"柳州龙潭公园","beihai_silver":"北海银滩","weizhou":"涠洲岛","sanniangwan":"三娘湾","detian":"德天瀑布","youyiguan":"友谊关","huashan":"花山岩画","tongling":"通灵大峡谷","dashiwei":"大石围天坑","bama_panyang":"巴马盘阳河","qingxiushan":"青秀山"}
def strip(s):
    s=re.sub(r"<[^>]+>","",s or ""); return re.sub(r"\s+"," ",html.unescape(s)).strip()
doc=json.load(open(META,encoding="utf-8")); S=requests.Session(); S.headers.update(UA)
for st in doc["stations"]:
    sid=st["id"]; st["candidates"]=[]; st["searchQuery"]=Q[sid]+" filetype:bitmap"; st["searchError"]=None
    params={"action":"query","format":"json","generator":"search","gsrnamespace":6,"gsrsearch":st["searchQuery"],"gsrlimit":10,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600}
    data=None
    for att in range(6):
        try:
            rr=S.get("https://commons.wikimedia.org/w/api.php",params=params,timeout=25)
            j=rr.json()
            if rr.status_code==200 and "query" in j: data=j; break
            st["searchError"]="http %s %s"%(rr.status_code,str(j.get("error",j))[:100])
        except Exception as e: st["searchError"]=repr(e)[:120]
        time.sleep(2+att*2)
    pages=sorted(((data or {}).get("query",{}).get("pages",{}) or {}).values(),key=lambda p:p.get("index",99)); cidx=0
    for p in pages:
        if cidx>=3: break
        ii=(p.get("imageinfo") or [{}])[0]
        if ii.get("mime")!="image/jpeg" or (ii.get("width") or 0)<800: continue
        url=ii.get("thumburl") or ii.get("url"); raw=None
        for att in range(4):
            try:
                dr=S.get(url,timeout=35)
                if dr.status_code==200 and dr.content[:2]==b"\xff\xd8" and len(dr.content)>20000:
                    im=Image.open(io.BytesIO(dr.content)); im.load()
                    if im.format=="JPEG" and im.size[0]>=400: raw=dr.content; break
                print("DLBAD",sid,dr.status_code,len(dr.content),flush=True)
            except Exception as e: print("DLERR",sid,repr(e)[:70],flush=True)
            time.sleep(2+att*2)
        if raw is None: continue
        cidx+=1; fn=os.path.join(CAN,"%s_%d.jpg"%(sid,cidx)); open(fn,"wb").write(raw); im=Image.open(fn); em=ii.get("extmetadata") or {}
        g=lambda k: strip((em.get(k) or {}).get("value",""))
        st["candidates"].append({"file":os.path.relpath(fn,ROOT).replace("\\","/"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"width":im.size[0],"height":im.size[1],"title":p.get("title"),"page":ii.get("descriptionurl"),"originalUrl":ii.get("url"),"downloadUrl":url,"artist":g("Artist") or g("Credit"),"license":g("LicenseShortName"),"licenseUrl":g("LicenseUrl"),"credit":g("Credit")[:200],"description":g("ImageDescription")[:300],"downloadedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z")})
        time.sleep(0.7)
    json.dump(doc,open(META,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
    print("STATION",sid,Q[sid],"pages",len(pages),"ok",len(st["candidates"]),"err",st["searchError"],flush=True)
print("TOTAL",sum(len(x["candidates"]) for x in doc["stations"]),"FAILED",[x["id"] for x in doc["stations"] if not x["candidates"]],flush=True)
