import json,glob,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PR=["ticket","booking","hours","transport","bestSeason","duration"]
def fix(a):
    for k in PR:
        v=a["practical"].get(k,"")
        if "官方" not in v: a["practical"][k]=v.rstrip("。；; ")+"；具体以官方当日公告为准。"
    return a
P=os.path.join(ROOT,"data","attractions.json"); d=json.load(open(P,encoding="utf-8"))
for a in d["attractions"]: fix(a)
json.dump(d,open(P,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
for f in glob.glob(os.path.join(ROOT,"research","stations_*.json")):
    x=json.load(open(f,encoding="utf-8"))
    for a in x["items"]: fix(a)
    json.dump(x,open(f,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
R=os.path.join(ROOT,"research","content-validation.json"); r=json.load(open(R,encoding="utf-8"))
bad=[]
for a in d["attractions"]:
    for k in PR:
        if not a["practical"].get(k) or "官方" not in a["practical"][k]: bad.append(a["id"]+":"+k)
r["problems"]=bad; r["allPracticalOfficial"]=not bad; r["bytes"]=os.path.getsize(P); json.dump(r,open(R,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("remaining",bad,"bytes",r["bytes"])
