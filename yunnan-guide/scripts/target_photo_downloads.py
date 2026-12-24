# -*- coding: utf-8 -*-
import os,json,re,html,urllib.request,urllib.parse,hashlib,time
from PIL import Image,ImageDraw
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));UA="YunnanGuideResearch/1.0 (local verifiable photo research; attribution retained)"
def get(u):return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":UA}),timeout=65).read()
def api(p):return json.loads(get("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(dict(action="query",format="json",formatversion="2",**p))).decode())
def txt(m,k):return html.unescape(re.sub("<[^>]+>"," ",(m.get(k) or {}).get("value",""))).strip()
def save(sid,category=None,titles=None):
    folder=os.path.join(ROOT,"photos","candidates",sid);os.makedirs(folder,exist_ok=True)
    if category:p={"generator":"categorymembers","gcmtitle":"Category:"+category,"gcmtype":"file","gcmlimit":5,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600}
    else:p={"titles":"|".join(titles),"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600}
    raw=api(p);rows=[]
    for page in raw.get("query",{}).get("pages",[]):
        if "missing" in page:continue
        ii=page.get("imageinfo",[{}])[0];m=ii.get("extmetadata") or {};title=page["title"]
        if ii.get("mime")!="image/jpeg":continue
        u=ii.get("thumburl") or ii.get("url");source=ii.get("descriptionurl")
        try:b=get(u)
        except Exception as e:
            u="https://images.weserv.nl/?"+urllib.parse.urlencode({"url":ii["url"].split("?")[0],"w":1600,"output":"jpg"});b=get(u)
        name=hashlib.sha1(title.encode()).hexdigest()[:10]+".jpg";fp=os.path.join(folder,name)
        tmp=fp+".tmp";open(tmp,"wb").write(b);im=Image.open(tmp);im.load();w,h=im.size
        if min(w,h)<400:continue
        os.replace(tmp,fp)
        rows.append({"title":title,"stationId":sid,"query":"incategory:"+category if category else "exact titles","sourcePage":source,"originalUrl":ii["url"],"url":u,"mime":ii["mime"],"author":txt(m,"Artist"),"license":txt(m,"LicenseShortName"),"licenseUrl":txt(m,"LicenseUrl"),"credit":txt(m,"Credit"),"description":txt(m,"ImageDescription"),"categories":txt(m,"Categories"),"licenseEvidence":{k:(m.get(k) or {}).get("value") for k in ("Artist","LicenseShortName","LicenseUrl","UsageTerms","Attribution","Copyrighted","Restrictions") if k in m},"file":os.path.relpath(fp,ROOT).replace("\\","/"),"bytes":len(b),"width":w,"height":h,"sha256":hashlib.sha256(b).hexdigest(),"retrievedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z")})
        if len(rows)>=3:break
    if not rows:return {"id":sid,"error":"no candidates","raw":raw}
    json.dump(rows,open(os.path.join(folder,"candidates.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    canvas=Image.new("RGB",(480*len(rows),355),(245,245,242));d=ImageDraw.Draw(canvas)
    for n,x in enumerate(rows):
        im=Image.open(os.path.join(ROOT,x["file"])).convert("RGB");im.thumbnail((470,315));canvas.paste(im,(480*n+(480-im.width)//2,30+(315-im.height)//2));d.text((480*n+10,8),"CANDIDATE %d"%(n+1),fill="black")
    canvas.save(os.path.join(folder,"contact-sheet.jpg"),quality=91)
    return {"id":sid,"category":category,"rows":len(rows),"titles":[x["title"] for x in rows],"licenses":[x["license"] for x in rows]}
# remove collision from Songzanlin safely, then targeted replacements.
out=[]
out.append(save("xishan-longmen",None,["File:2026.04.08.123318 View Tunnel Entrance Longmen Kunming Yunnan China.jpg","File:2026.04.08.122930 Stairs View Longmen Kunming Yunnan China.jpg","File:2026.04.08.122206 Roof View Longmen Kunming Yunnan China.jpg"]))
out.append(save("dali-ancient-city","South City Gate of Dali Old Town"))
out.append(save("dianchi",None,["File:20260222 Kunming Dianchi Lake, looking at the West Mountain from the East Bank.jpg","File:20260222 Kunming Dianchi Lake 05.jpg"]))
fp=os.path.join(ROOT,"research","photo-targeted-downloads.json");json.dump(out,open(fp,"w",encoding="utf-8"),ensure_ascii=False,indent=1);print(json.dumps(out,ensure_ascii=False,indent=1))