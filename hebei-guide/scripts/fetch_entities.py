import json,urllib.request,concurrent.futures
from pathlib import Path
root=Path(__file__).resolve().parents[1]
qs={"1":"Q1046818","2":"Q1689619","3":"Q55179020","5":"Q2665615","6":"Q17067038","8":"Q551446","9":"Q306978","10":"Q1683260","12":"Q48796987","15":"Q11062249","16":"Q10943928","17":"Q2598114","19":"Q6072648"}
def one(row):
 i,q=row;p=root/"research/entities"/("hebei_"+str(i).zfill(2)+".json");p.parent.mkdir(exist_ok=True)
 u="https://www.wikidata.org/wiki/Special:EntityData/"+q+".json"
 try:
  req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"})
  with urllib.request.urlopen(req,timeout=60) as r:d=json.load(r)
  e=d["entities"][q];c=e["claims"];v=lambda key:[s.get("mainsnak",{}).get("datavalue",{}).get("value") for s in c.get(key,[])]
  out={"id":"hebei_"+str(i).zfill(2),"qid":q,"url":u,"labels":e.get("labels"),"coords":v("P625"),"images":v("P18"),"commons":v("P373"),"osm":v("P402"),"official":v("P856"),"instance":v("P31")};p.write_text(json.dumps(out,ensure_ascii=False,indent=2),"utf8");return out
 except Exception as e:return {"i":i,"error":repr(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
 for d in ex.map(one,qs.items()):print(json.dumps(d,ensure_ascii=False),flush=True)
