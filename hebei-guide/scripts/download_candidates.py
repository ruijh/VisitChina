import json,urllib.request,concurrent.futures,hashlib,re,html
from pathlib import Path
root=Path(__file__).resolve().parents[1]
rows=[]
def one(p):
 d=json.loads(p.read_text("utf8"));pages=d["result"].get("query",{}).get("pages",[])
 if not pages:return {"id":d["id"],"error":"imageinfo-empty"}
 pg=pages[0];ii=pg.get("imageinfo",[{}])[0];em=ii.get("extmetadata",{});clean=lambda k:html.unescape(re.sub("<[^>]+>"," ",em.get(k,{}).get("value",""))).strip()
 base=urllib.parse.quote(urllib.parse.unquote(ii["url"]).split("/")[-1]).replace("%28","(").replace("%29",")").replace("%2C",",")
 md5=hashlib.md5(ii["url"].split("/")[-1].encode()).hexdigest()
 url="https://upload.wikimedia.org/wikipedia/commons/thumb/"+md5[0]+"/"+md5[:2]+"/"+base+"/1024px-"+base;f=root/"photos/raw"/(d["id"]+".jpg");f.parent.mkdir(parents=True,exist_ok=True)
 row={"id":d["id"],"title":pg["title"],"file":d["id"]+".jpg","page":ii.get("descriptionurl"),"image_url":url,"original_url":ii.get("url"),"artist":clean("Artist"),"license":clean("LicenseShortName"),"license_url":clean("LicenseUrl"),"desc":clean("ImageDescription"),"categories":clean("Categories"),"gps_lat":clean("GPSLatitude"),"gps_lng":clean("GPSLongitude"),"gps_datum":clean("GPSMapDatum"),"copyrighted":clean("Copyrighted")}
 if not f.exists():
  req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/145.0 Safari/537.36","Accept":"image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8","Referer":"https://commons.wikimedia.org/"})
  with urllib.request.urlopen(req,timeout=100) as r:b=r.read();f.write_bytes(b)
 row["sha256"]=hashlib.sha256(f.read_bytes()).hexdigest();row["bytes"]=f.stat().st_size;return row
with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
 for r in ex.map(one,sorted((root/"research/image-meta").glob("*.json"))):print(json.dumps(r,ensure_ascii=False),flush=True);rows.append(r)
(root/"photos/candidates.json").write_text(json.dumps({"items":rows},ensure_ascii=False,indent=2),"utf8")
