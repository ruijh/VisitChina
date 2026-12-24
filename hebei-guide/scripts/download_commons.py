import json,urllib.request,urllib.parse,hashlib,io,html,re
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1];rows=[]
for p in sorted((root/"research/image-meta").glob("*.json")):
 d=json.loads(p.read_text("utf8"));page=d["result"]["query"]["pages"][0];ii=page["imageinfo"][0];em=ii["extmetadata"];clean=lambda k:html.unescape(re.sub("<[^>]+>"," ",em.get(k,{}).get("value",""))).strip()
 file=ii["url"].split("/")[-1];base=urllib.parse.quote(urllib.parse.unquote(file));digest=hashlib.md5(file.encode()).hexdigest()
 if base.lower().endswith((".jpg",".jpeg")):u="https://upload.wikimedia.org/wikipedia/commons/thumb/"+digest[0]+"/"+digest[:2]+"/"+base+"/960px-"+base
 else:u=ii["thumburl"] or ii["url"]
 dest=root/"photos/raw"/(d["id"]+".jpg")
 try:
  if not dest.exists() or d["id"]=="hebei_11":
   req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0","Accept":"image/*"});b=urllib.request.urlopen(req,timeout=75).read()
   Image.open(io.BytesIO(b)).convert("RGB").save(dest,quality=90)
  im=Image.open(dest).convert("RGB")
  row={"id":d["id"],"file":d["id"]+".jpg","title":page["title"],"artist":clean("Artist"),"license":clean("LicenseShortName") or "未确认开放许可（Commons原页面未证实已验证开放许可）","license_url":clean("LicenseUrl"),"page":ii["descriptionurl"],"image_url":u,"desc":clean("ImageDescription"),"gps_lat":clean("GPSLatitude"),"gps_lng":clean("GPSLongitude"),"gps_desc":"相机GPS（如有）不等于景点本体代表点","sha256":hashlib.sha256(dest.read_bytes()).hexdigest(),"decoded_size":list(im.size),"bytes":dest.stat().st_size};rows.append(row);print(d["id"],row["license"],rows[-1]["decoded_size"],flush=True)
 except Exception as e:print("ERROR",d["id"],repr(e),flush=True)
(root/"photos/candidates.json").write_text(json.dumps({"items":rows},ensure_ascii=False,indent=2),"utf8")