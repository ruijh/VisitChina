# -*- coding: utf-8 -*-
import json,os,time,re,hashlib,html,io,urllib.parse,requests
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CAN=os.path.join(ROOT,"photos","candidates"); META=os.path.join(ROOT,"research","place_photo_candidates.json")
S=requests.Session(); S.headers.update({"User-Agent":"GuangxiTravelMapResearch/1.0 (offline educational map; local research)"})
ZH={"bajiaozhai":["八角寨","资源八角寨"],"huangyao":["黄姚古镇"],"beihai_silver":["北海银滩","银滩 (北海市)"],"sanniangwan":["三娘湾"],"detian":["德天瀑布"],"youyiguan":["友谊关"],"huashan":["花山岩画"],"tongling":["通灵大峡谷","靖西通灵大峡谷"],"dashiwei":["大石围天坑","乐业天坑群"],"bama_panyang":["盘阳河","巴马瑶族自治县"],"qingxiushan":["青秀山"]}
EN={"bajiaozhai":["Bajiaozhai"],"huangyao":["Huangyao"],"beihai_silver":["Beihai Silver Beach"],"sanniangwan":["Sanniang Bay"],"detian":["Detian Falls"],"youyiguan":["Friendship Pass"],"huashan":["Huashan Rock Art"],"tongling":["Tongling Grand Canyon"],"dashiwei":["Dashiwei Tiankeng"],"bama_panyang":["Panyang River"],"qingxiushan":["Qingxiu Mountain"]}
def strip(s):
    s=re.sub(r"<[^>]+>","",s or ""); return re.sub(r"\s+"," ",html.unescape(s)).strip()
def cm(title):
    for att in range(2):
        try:
            j=S.get("https://commons.wikimedia.org/w/api.php",params={"action":"query","format":"json","titles":title,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600},timeout=12).json()
            pg=(list(j.get("query",{}).get("pages",{}).values()) or [{}])[0]
            if "imageinfo" in pg: return pg,pg["imageinfo"][0]
        except Exception as e: print("METAERR",title[:30],repr(e)[:50],flush=True)
        time.sleep(2)
    return None,None
doc=json.load(open(META,encoding="utf-8")); by={s["id"]:s for s in doc["stations"]}
for sid in ZH:
    st=by[sid]
    if st.get("candidates"): continue
    st["candidates"]=[]; done=0
    urls=[]
    for lang,titles in [("zh",ZH[sid]),("en",EN[sid])]:
        for t in titles:
            try:
                j=S.get("https://%s.wikipedia.org/api/rest_v1/page/summary/%s"%(lang,urllib.parse.quote(t)),timeout=12).json()
                src=(j.get("originalimage") or j.get("thumbnail") or {}).get("source"); pg=j.get("content_urls",{}).get("desktop",{}).get("page") or "https://%s.wikipedia.org/wiki/%s"%(lang,urllib.parse.quote(t))
                if src and src not in [u[0] for u in urls]: urls.append((src,pg,"%s:%s"%(lang,j.get("title",t))))
            except Exception as e: print("RESTERR",sid,t,repr(e)[:50],flush=True)
            time.sleep(0.4)
    for src,wpage,label in urls:
        if done>=2: break
        u=src
        if "/wikipedia/commons/" in u:
            tail=u.split("/thumb/")[1].split("/")[2] if "/thumb/" in u else u.split("/wikipedia/commons/")[1].split("/")[2]
            fnm=urllib.parse.unquote(tail); pg,ii=cm("File:"+fnm)
            if ii and ii.get("thumburl"): u=ii["thumburl"]
        else: pg,ii=None,None
        raw=None
        for att in range(2):
            try:
                dr=S.get(u,timeout=25)
                if dr.status_code==200 and dr.content[:2]==b"\xff\xd8" and len(dr.content)>15000:
                    im=Image.open(io.BytesIO(dr.content)); im.load(); raw=dr.content; break
                print("DLBAD",sid,dr.status_code,len(dr.content),flush=True)
            except Exception as e: print("DLERR",sid,repr(e)[:50],flush=True)
            time.sleep(1.5)
        if not raw: continue
        done+=1; fn=os.path.join(CAN,"%s_%d.jpg"%(sid,done)); open(fn,"wb").write(raw); im=Image.open(fn); em=(ii or {}).get("extmetadata") or {}; g=lambda k: strip((em.get(k) or {}).get("value",""))
        st["candidates"].append({"file":os.path.relpath(fn,ROOT).replace("\\","/"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"width":im.size[0],"height":im.size[1],"title":(pg or {}).get("title") or label,"page":(ii or {}).get("descriptionurl") or wpage,"originalUrl":(ii or {}).get("url") or src,"downloadUrl":u,"artist":g("Artist") or g("Credit") or "（元数据待补）","license":g("LicenseShortName") or "待核验","licenseUrl":g("LicenseUrl"),"credit":g("Credit")[:200],"description":g("ImageDescription")[:300],"downloadedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"via":"wiki-rest-summary"})
        time.sleep(0.5)
    st["searchError"]="REST fallback used; urls=%d"%len(urls); json.dump(doc,open(META,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
    print("STATION",sid,"urls",len(urls),"ok",len(st["candidates"]),flush=True)
print("TOTAL",sum(len(x["candidates"]) for x in doc["stations"]),"EMPTY",[x["id"] for x in doc["stations"] if not x["candidates"]],"LOW",[x["id"] for x in doc["stations"] if 0<len(x["candidates"])<3],flush=True)
