import json,os,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R=os.path.join(ROOT,"research"); P=os.path.join(ROOT,"data","attractions.json")
ORDER=["guilin_lijiang","xiangbishan","jingjiang","yulong_river","xingping","longji","huangyao","wuzhou_qilou","zhenwuge","longtan","chengyang","beihai_silver","weizhou","youyiguan","huashan","detian","tongling","dashiwei","bama_panyang","qingxiushan"]
by={}
for i in range(1,5):
    for x in json.load(open(os.path.join(R,"stations_%d.json"%i),encoding="utf-8"))["items"]: by[x["id"]]=x
sel=json.load(open(os.path.join(ROOT,"photos","selected.json"),encoding="utf-8"))["selected"]
tiers={"S":{"label":"世界级/必游","desc":"世界级山水与地貌奇观","color":"#ffc24b"},"A":{"label":"核心精华","desc":"广西代表性核心景区","color":"#ff7a59"},"B":{"label":"特色人文","desc":"古城古建与特色体验","color":"#4dd6c1"}}
items=[]; probs=[]
PR=["ticket","booking","hours","transport","bestSeason","duration"]
for i,sid in enumerate(ORDER):
    a=dict(by[sid]); p=sel[sid]
    a["photo"]={"file":p["file"],"w":p["width"],"h":p["height"],"title":p["title"],"artist":p["artist"],"license":p["license"],"licenseUrl":p["licenseUrl"],"licenseStatus":p["licenseStatus"],"usageConfirmed":p["usageConfirmed"],"licenseWarning":p["licenseWarning"],"page":p["page"],"originalUrl":p["originalUrl"],"via":p["via"],"checked":p["checked"],"checkedScope":p["checkedScope"],"visualVerdict":p["visual"]["verdict"],"visualDescription":p["visual"]["description"],"finalSha256":p["sha256"]}
    if "visualNote" in p: a["photo"]["visualNote"]=p["visualNote"]
    if a["tier"] not in tiers: probs.append(sid+":tier")
    if len(a["highlights"])<5: probs.append(sid+":highlights")
    if len(a["tips"])<3: probs.append(sid+":tips")
    for k in PR:
        if not a["practical"].get(k) or "官方" not in a["practical"][k]: probs.append(sid+":practical."+k)
    if not a["sources"] or not all(u.startswith("http") for u in a["sources"]): probs.append(sid+":sources")
    if not a["coordSource"].startswith("http"): probs.append(sid+":coordSource")
    if not (20.8<=a["lat"]<=26.5 and 104.3<=a["lng"]<=112.2): probs.append(sid+":coord-out")
    if p["width"]<400: probs.append(sid+":photo-width")
    if p["licenseStatus"]=="unconfirmed" and (p["checked"] or p["usageConfirmed"] or not p["licenseWarning"]): probs.append(sid+":unconfirmed-flags")
    if p["licenseStatus"]=="confirmed-open" and not (p["checked"] and p["usageConfirmed"]): probs.append(sid+":confirmed-flags")
    if not os.path.exists(os.path.join(ROOT,a["photo"]["file"])): probs.append(sid+":photo-file")
    items.append(a)
out={"generatedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"province":"广西壮族自治区","order":ORDER,"tiers":tiers,"attractions":items}
os.makedirs(os.path.dirname(P),exist_ok=True); json.dump(out,open(P,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
rep={"generatedAt":out["generatedAt"],"count":len(items),"orderCount":len(ORDER),"problems":probs,"allHighlight5":all(len(x["highlights"])>=5 for x in items),"allTips3":all(len(x["tips"])>=3 for x in items),"allPractical6":all(all(x["practical"].get(k) for k in PR) for x in items),"unconfirmed":[x["id"] for x in items if x["photo"]["licenseStatus"]=="unconfirmed"],"checkedCount":sum(1 for x in items if x["photo"]["checked"]),"tierCounts":{k:sum(1 for x in items if x["tier"]==k) for k in tiers},"bytes":os.path.getsize(P)}
json.dump(rep,open(os.path.join(R,"content-validation.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(json.dumps(rep,ensure_ascii=False))
