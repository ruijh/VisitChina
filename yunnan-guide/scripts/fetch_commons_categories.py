# -*- coding: utf-8 -*-
import os,json,time,hashlib,urllib.request,urllib.parse,re,html
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA="YunnanGuideResearch/1.0 (local verifiable photo research; attribution retained)"
Q=[("dianchi","Dian Lake"),("dali-ancient-city","Dali Ancient City"),("xishan-longmen","Longmen (Kunming)"),("songzanlin-monastery","Ganden Sumtseling Monastery complex"),("erhai","Erhai Lake"),("jade-dragon-snow-mountain","Jade Dragon Snow Mountain"),("lugu-lake","Lugu Lake"),("meili-snow-mountain","Khawa Karpo"),("yuanyang-rice-terraces","Hani Terraces"),("jianshui-ancient-city","Chaoyang Gate (Jianshui)"),("puzhehei","Lake Puzhehei"),("tengchong-rehai","Rehai, Tengchong"),("xishuangbanna-tropical-botanical-garden","Xishuangbanna Tropical Botanical Garden"),("fuxian-lake","Fuxian Lake"),("yuanmou-earth-forest","Yuanmou Earth Forest")]
def get(u):
    req=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"*/*"})
    for n in range(2):
        try:return urllib.request.urlopen(req,timeout=45).read()
        except Exception as e:
            if n:raise
            time.sleep(12)
def api(cat):
    p={"action":"query","format":"json","formatversion":"2","generator":"categorymembers","gcmtitle":"Category:"+cat,"gcmtype":"file","gcmlimit":8,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600}
    url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(p)
    data=json.loads(get(url).decode("utf-8"))
    if data.get("continue") and sid not in ("songzanlin-monastery",):
        p.update(data["continue"]);data=json.loads(get("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(p)).decode("utf-8"))
    return data
def txt(m,k):
    v=(m.get(k) or {}).get("value","")
    return html.unescape(re.sub("<[^>]+>"," ",v)).strip() if isinstance(v,str) else ""
def download(u,proxy):
    try:return get(u),"direct",None
    except Exception as e:return get(proxy),"weserv",str(e)
SUM=[]
for sid,cat in Q:
    folder=os.path.join(ROOT,"photos","candidates",sid);os.makedirs(folder,exist_ok=True); ep=os.path.join(folder,"candidates.json")
    old=json.load(open(ep,encoding="utf-8")) if os.path.isfile(ep) else []; bytitle={x["title"]:x for x in old}
    if sum("file" in x for x in old)>=1 and sid not in ("songzanlin-monastery",):continue
    try:
        data=api(cat)
        if "error" in data:raise RuntimeError(data["error"])
        pages=data.get("query",{}).get("pages",[])
        for page in pages:
            ii=(page.get("imageinfo") or [{}])[0];m=ii.get("extmetadata") or {};title=page["title"]
            if ii.get("mime")!="image/jpeg":continue
            u=ii.get("thumburl") or ii.get("url"); original=u.split("?")[0] if u else ""
            if title.startswith("File:松赞林寺 -"):continue
            rec=bytitle.get(title) or {"title":title};rec.update({"stationId":sid,"query":"incategory:"+cat,"sourcePage":ii.get("descriptionurl"),"originalUrl":ii.get("url"),"url":u,"mime":ii.get("mime"),"author":txt(m,"Artist"),"license":txt(m,"LicenseShortName"),"licenseUrl":txt(m,"LicenseUrl"),"credit":txt(m,"Credit"),"description":txt(m,"ImageDescription"),"categories":txt(m,"Categories"),"licenseEvidence":{k:(m.get(k) or {}).get("value") for k in ("Artist","LicenseShortName","LicenseUrl","UsageTerms","Attribution","Copyrighted","Restrictions") if k in m},"retrievedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z")})
            name=re.sub(r"[^A-Za-z0-9_.-]+","_",title[5:]);name=os.path.splitext(name)[0]+".jpg";fp=os.path.join(folder,name)
            proxy="https://images.weserv.nl/?"+urllib.parse.urlencode({"url":original,"w":1600,"output":"jpg"})
            try:
                b,via,oe=download(u,proxy)
                if b[:2]!=b"\xff\xd8":raise ValueError("not JPEG")
                tmp=fp+".tmp";open(tmp,"wb").write(b);im=Image.open(tmp);im.load();w,h=im.size
                if min(w,h)<400:raise ValueError("dimension below 400: %sx%s"%(w,h))
                os.replace(tmp,fp);rec.update({"file":os.path.relpath(fp,ROOT).replace("\\","/"),"width":w,"height":h,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"proxyUrl":proxy if via=="weserv" else None,"downloadVia":via,"originalDownloadError":oe,"downloadError":None})
                bytitle[title]=rec
                if sum("file" in x for x in bytitle.values())>=3:break
            except Exception as e:rec.update({"downloadError":str(e),"proxyUrl":proxy});bytitle[title]=rec
        json.dump(list(bytitle.values()),open(ep,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
        SUM.append({"id":sid,"category":cat,"candidates":len(bytitle),"jpeg":sum("file" in x for x in bytitle.values()),"apiError":data.get("error")})
    except Exception as e:SUM.append({"id":sid,"category":cat,"fatalError":str(e)})
    print(json.dumps(SUM[-1],ensure_ascii=False),flush=True);time.sleep(4)
fp=os.path.join(ROOT,"research","photo-category-download.json");json.dump(SUM,open(fp,"w",encoding="utf-8"),ensure_ascii=False,indent=1)