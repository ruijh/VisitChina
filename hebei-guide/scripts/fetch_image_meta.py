import json,urllib.request,urllib.parse,concurrent.futures
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def one(p):
 d=json.loads(p.read_text("utf8"));im=(d.get("images") or [None])[0]
 if not im:return d["id"],"no-file"
 url="https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&titles="+urllib.parse.quote("File:"+im)+"&prop=imageinfo&iiprop=url%7Cextmetadata&iiurlwidth=1400"
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
  with urllib.request.urlopen(req,timeout=60) as r:raw=r.read()
  doc={"id":d["id"],"file":im,"url":url,"result":json.loads(raw)};p=root/"research/image-meta"/(d["id"]+".json");p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(doc,ensure_ascii=False,indent=2),"utf8");return d["id"],"saved",len(raw)
 except Exception as e:return d["id"],repr(e)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 for r in ex.map(one,sorted((root/"research/entities").glob("*.json"))):print(r,flush=True)
