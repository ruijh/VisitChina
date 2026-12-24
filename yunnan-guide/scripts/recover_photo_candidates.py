# -*- coding: utf-8 -*-
import os,json,shutil,urllib.request,urllib.parse,re,html,hashlib,time
from PIL import Image,ImageDraw
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));UA="YunnanGuideResearch/1.0 (local verifiable photo research; attribution retained)"
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":UA}),timeout=65).read()
def api(p): return json.loads(get("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(dict(action="query",format="json",formatversion="2",**p))).decode())
def txt(m,k): return html.unescape(re.sub("<[^>]+>"," ",(m.get(k) or {}).get("value",""))).strip()
# Restore overwritten panoramic file using source-page re-query, never infer location from bytes.
title="File:松赞林寺 - 全景图 - 2025-05-07.jpg"
j=api({"titles":title,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600})
page=j["query"]["pages"][0];ii=page["imageinfo"][0];m=ii["extmetadata"];u=ii["thumburl"]
b=get(u); name="Songzanlin_panorama_"+hashlib.sha256(title.encode()).hexdigest()[:8]+".jpg"; folder=os.path.join(ROOT,"photos","candidates","songzanlin-monastery");fp=os.path.join(folder,name)
tmp=fp+".tmp";open(tmp,"wb").write(b);im=Image.open(tmp);im.load();w,h=im.size;os.replace(tmp,fp)
rec={"title":title,"stationId":"songzanlin-monastery","query":"restored exact Commons file; sorting collision fixed","sourcePage":ii["descriptionurl"],"originalUrl":ii["url"],"url":u,"mime":ii["mime"],"author":txt(m,"Artist"),"license":txt(m,"LicenseShortName"),"licenseUrl":txt(m,"LicenseUrl"),"credit":txt(m,"Credit"),"description":txt(m,"ImageDescription"),"categories":txt(m,"Categories"),"licenseEvidence":{k:(m.get(k) or {}).get("value") for k in ("Artist","LicenseShortName","LicenseUrl","UsageTerms","Attribution","Copyrighted","Restrictions") if k in m},"file":os.path.relpath(fp,ROOT).replace("\\","/"),"bytes":len(b),"width":w,"height":h,"sha256":hashlib.sha256(b).hexdigest(),"retrievedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"note":"恢复因中文安全文件名重复而覆盖的全景候选；原视觉结果不沿用"}
rows=json.load(open(os.path.join(folder,"candidates.json"),encoding="utf-8"));rows=[x for x in rows if x["title"]!=title];rows.insert(0,rec)
rows=[x for x in rows if x.get("file") and os.path.isfile(os.path.join(ROOT,x["file"]))][:3];json.dump(rows,open(os.path.join(folder,"candidates.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
canvas=Image.new("RGB",(480*len(rows),355),(245,245,242));d=ImageDraw.Draw(canvas)
for n,x in enumerate(rows):
    im=Image.open(os.path.join(ROOT,x["file"])).convert("RGB");im.thumbnail((470,315));canvas.paste(im,(480*n+(480-im.width)//2,30+(315-im.height)//2));d.text((480*n+10,8),"CANDIDATE %d"%(n+1),fill="black")
canvas.save(os.path.join(folder,"contact-sheet.jpg"),quality=91)
print(json.dumps({"restored":rec["file"],"width":w,"height":h,"license":rec["license"],"page":rec["sourcePage"]},ensure_ascii=False))
# Replace two unsafe provisional picks with explicit-place alternatives.
changes={"shuhe-ancient-town":("File:丽江束河古镇.JPG",1),"meili-snow-mountain":("File:Kawagebo 卡瓦格博, Meili Snow Mountains 梅里雪山, Yunnan, 2009.jpg",None)}
out=[]
for sid,(title,_) in changes.items():
    rows=json.load(open(os.path.join(ROOT,"photos","candidates",sid,"candidates.json"),encoding="utf-8"));r=next(x for x in rows if x["title"]==title)
    if not r.get("file") or not os.path.isfile(os.path.join(ROOT,r["file"])):raise RuntimeError("missing replacement file: "+sid)
    out.append({"stationId":sid,"title":title,"file":r["file"],"sha256":r["sha256"],"license":r["license"]})
json.dump(out,open(os.path.join(ROOT,"research","photo-replacements.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps(out,ensure_ascii=False))