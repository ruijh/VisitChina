# -*- coding: utf-8 -*-
import os,sys,json,time,hashlib,urllib.request,urllib.parse,re,html
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA="YunnanGuideResearch/1.0 (local verifiable photo research; Wikimedia attribution retained)"
Q=[("shilin","Stone Forest Yunnan"),("dianchi","Dianchi"),("xishan-longmen","Dragon Gate Xishan Kunming"),("dali-ancient-city","incategory:Dali_Ancient_City"),("three-pagodas","Three Pagodas Dali"),("erhai","Erhai"),("lijiang-ancient-city","Lijiang Old Town Yunnan"),("jade-dragon-snow-mountain","Jade Dragon Snow Mountain"),("shuhe-ancient-town","Shuhe"),("tiger-leaping-gorge","Tiger Leaping Gorge Yunnan"),("lugu-lake","Lugu Lake"),("songzanlin-monastery","Songzanlin"),("meili-snow-mountain","Meili Snow Mountain"),("yuanyang-rice-terraces","Yuanyang terraces"),("jianshui-ancient-city","Jianshui"),("puzhehei","Puzhehei"),("tengchong-rehai","Rehai Tengchong"),("xishuangbanna-tropical-botanical-garden","Xishuangbanna Tropical Botanical Garden"),("fuxian-lake","Fuxian Lake"),("yuanmou-earth-forest","Yuanmou") ]
def fetch(url):
    for n in range(4):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"*/*"})
            return urllib.request.urlopen(req,timeout=65).read()
        except Exception as e:
            if n==3: raise
            time.sleep((2**n)*4)
def api(params):
    p={"action":"query","format":"json","formatversion":"2"};p.update(params)
    return json.loads(fetch("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(p)).decode("utf-8"))
def text(meta,key):
    v=(meta.get(key) or {}).get("value")
    return html.unescape(re.sub("<[^>]+>"," ",v)).strip() if isinstance(v,str) else ""
def main():
    start=int(sys.argv[1]) if len(sys.argv)>1 else 0; end=int(sys.argv[2]) if len(sys.argv)>2 else len(Q)
    summary=[]
    for sid,term in Q[start:end]:
        folder=os.path.join(ROOT,"photos","candidates",sid);os.makedirs(folder,exist_ok=True)
        ep=os.path.join(folder,"candidates.json")
        old=json.load(open(ep,encoding="utf-8")) if os.path.isfile(ep) else []
        bytitle={x["title"]:x for x in old}
        try:
            j=api({"generator":"search","gsrsearch":term+" filetype:bitmap","gsrnamespace":6,"gsrlimit":3,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600})
            pages=j.get("query",{}).get("pages",[])
            for page in pages:
                ii=(page.get("imageinfo") or [{}])[0]; meta=ii.get("extmetadata") or {}; title=page["title"]
                u=ii.get("thumburl") or ii.get("url"); rec=bytitle.get(title) or {"title":title}
                rec.update({"stationId":sid,"query":term,"sourcePage":ii.get("descriptionurl"),"originalUrl":ii.get("url"),"url":u,"mime":ii.get("mime"),"author":text(meta,"Artist"),"license":text(meta,"LicenseShortName"),"licenseUrl":text(meta,"LicenseUrl"),"credit":text(meta,"Credit"),"description":text(meta,"ImageDescription"),"categories":text(meta,"Categories"),"licenseEvidence":{k:(meta.get(k) or {}).get("value") for k in ("Artist","LicenseShortName","LicenseUrl","UsageTerms","Attribution","Copyrighted","Restrictions") if k in meta},"retrievedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z")})
                if not u or not ii.get("descriptionurl"): rec["downloadError"]="missing URL"; bytitle[title]=rec;continue
                name=re.sub(r"[^A-Za-z0-9_.-]+","_",title[5:]); name=os.path.splitext(name)[0]+".jpg"; fp=os.path.join(folder,name)
                if rec.get("file") and os.path.isfile(os.path.join(ROOT,rec["file"])): bytitle[title]=rec;continue
                try:
                    try: b=fetch(u);rec["proxyUrl"]=None
                    except Exception as originalError:
                        rec["originalDownloadError"]=str(originalError)
                        original=u.split("?")[0]
                        rec["proxyUrl"]="https://images.weserv.nl/?"+urllib.parse.urlencode({"url":original,"w":1600,"output":"jpg"})
                        b=fetch(rec["proxyUrl"])
                    if b[:2]!=b"\xff\xd8": raise ValueError("not JPEG")
                    tmp=fp+".tmp";open(tmp,"wb").write(b);im=Image.open(tmp);im.load();w,h=im.size
                    if min(w,h)<400: raise ValueError("dimension below 400: %sx%s"%(w,h))
                    os.replace(tmp,fp)
                    rec.update({"file":os.path.relpath(fp,ROOT).replace("\\","/"),"bytes":len(b),"width":w,"height":h,"sha256":hashlib.sha256(b).hexdigest(),"downloadError":None})
                except Exception as e: rec["downloadError"]=str(e)
                bytitle[title]=rec
            rows=list(bytitle.values());json.dump(rows,open(ep,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
            ok=sum("file" in x for x in rows);summary.append({"id":sid,"query":term,"candidates":len(rows),"jpeg":ok,"errors":[x["downloadError"] for x in rows if x.get("downloadError")]})
        except Exception as e: summary.append({"id":sid,"query":term,"fatalError":str(e)})
        print(json.dumps(summary[-1],ensure_ascii=False),flush=True)
        time.sleep(1.2)
    rp=os.path.join(ROOT,"research","photo-download-summary.json")
    ex=json.load(open(rp,encoding="utf-8")) if os.path.isfile(rp) else []
    em={x["id"]:x for x in ex};em.update({x["id"]:x for x in summary})
    json.dump(list(em.values()),open(rp,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
if __name__=="__main__": main()