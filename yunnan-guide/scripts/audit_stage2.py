# -*- coding: utf-8 -*-
import os,json,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES=os.path.join(ROOT,"research")
D=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"))
S=D.get("stations",[]); errors=[]; warnings=[]; per=[]
WARN="未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）"
def err(i,c): errors.append({"id":i,"code":c})
def warn(i,c): warnings.append({"id":i,"code":c})
ids=[s.get("id") for s in S]
if len(S)!=20: err("dataset","stationCount != 20")
if len(set(ids))!=len(ids): err("dataset","duplicate station ids")
if D.get("stationCount")!=len(S): err("dataset","stationCount metadata mismatch")
P=("ticket","booking","hours","transport","bestSeason","duration")
for s in S:
    i=s.get("id"); before=len(errors)
    if not isinstance(i,str) or not i: err(i,"missing id")
    if len(s.get("highlights",[]))<5: err(i,"fewer than 5 highlights")
    if len(s.get("tips",[]))<3: err(i,"fewer than 3 tips")
    pr=s.get("practical") or {}
    for k in P:
        if not str(pr.get(k,"")).strip(): err(i,"practical missing "+k)
    for k in ("ticket","booking","hours"):
        v=pr.get(k,"")
        if "以官方" not in v or "参考" not in v: err(i,k+" lacks reference/official notice")
    if not str(s.get("objectKind","")).strip(): err(i,"missing objectKind")
    if s.get("exactEntrance") is not False: err(i,"exactEntrance must be false")
    if "检票口" not in s.get("entranceNote","") and "入口以现场为准" not in s.get("entranceNote",""): warn(i,"entrance note may be incomplete")
    sources=s.get("sources",[])
    if not sources: err(i,"no sources")
    for n,src in enumerate(sources):
        u=src.get("url","") if isinstance(src,dict) else ""
        if not (u.startswith("http://") or u.startswith("https://")): err(i,"invalid source URL #%d"%n)
    for k in ("coordSource","coordSourceUrl","coordSourcePage","coordRawResponseFile"):
        if not s.get(k): err(i,"missing "+k)
    for k in ("coordSourceUrl","coordSourcePage"):
        u=s.get(k,"")
        if not (u.startswith("http://") or u.startswith("https://")): err(i,"invalid "+k)
    if not isinstance(s.get("lat"),(int,float)) or not isinstance(s.get("lon"),(int,float)): err(i,"invalid coordinates")
    rp=s.get("coordRawResponseFile")
    if rp and not os.path.isfile(os.path.join(ROOT,rp)): err(i,"coordinate raw response missing")
    ph=s.get("photo") or {}
    if ph.get("usageConfirmed") not in (True,False): err(i,"photo usageConfirmed must be boolean")
    if ph.get("usageConfirmed") is True and ph.get("checked") is not True:err(i,"usage confirmed without checked evidence")
    if ph.get("checked") is True:
        if ph.get("usageConfirmed") is not True: err(i,"checked photo without confirmed licence")
        if ph.get("licenseWarning") is not None: err(i,"checked photo should not carry unconfirmed warning")
        if "checked不等于分发授权" not in ph.get("checkedScope","") and "不等于分发授权" not in ph.get("checkedScope",""):err(i,"checked scope must not imply distribution authorization")
        for k in ("file","url","author","license","licenseUrl","sourcePage","sha256","caption","visualEvidence"):
            if not ph.get(k):err(i,"checked photo missing "+k)
        for k in ("width","height","bytes"):
            if not isinstance(ph.get(k),int) or ph.get(k)<=0:err(i,"checked photo missing "+k)
        fp=os.path.join(ROOT,ph.get("file", "")) if ph.get("file") else ""
        ev=os.path.join(ROOT,ph.get("visualEvidence", "")) if ph.get("visualEvidence") else ""
        if not fp or not os.path.isfile(fp):err(i,"checked final photo missing")
        if not ev or not os.path.isfile(ev):err(i,"visual evidence missing")
    elif ph.get("checked") is False:
        if ph.get("licenseWarning")!=WARN: err(i,"photo license warning mismatch")
    else:err(i,"photo checked must be boolean")
    per.append({"id":i,"name":s.get("name"),"highlights":len(s.get("highlights",[])),"tips":len(s.get("tips",[])),"sources":len(sources),"practicalFields":sum(bool(str(pr.get(k,"")).strip()) for k in P),"pass":len(errors)==before})
now=time.strftime("%Y-%m-%dT%H:%M:%S%z")
cp={"stage":2,"stageName":"20-station content merge audit","status":"completed" if not errors else "failed","pass":not errors,"overallTaskCompleted":False,"updatedAt":now,"dataFile":"data/attractions.json","stationCount":len(S),"uniqueIdCount":len(set(ids)),"requirements":{"minimumHighlights":5,"minimumTips":3,"practicalFields":list(P),"dynamicNotice":"参考/以官方…为准","stage2Photo":{"usageConfirmed":False,"checked":False,"licenseWarning":WARN}},"errors":errors,"warnings":warnings,"stations":per,"next":{"stage":3,"name":"real JPEG candidates, final photos, visual and licence checks","status":"in_progress"}}
json.dump(cp,open(os.path.join(RES,"checkpoint-stage2.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
progress={"project":"yunnan-guide","updatedAt":now,"overallTaskCompleted":False,"stages":{"1":{"status":"completed","checkpoint":"research/checkpoint-stage1.json"},"2":{"status":cp["status"],"pass":cp["pass"],"checkpoint":"research/checkpoint-stage2.json","stationCount":len(S),"errors":len(errors),"warnings":len(warnings)},"3":{"status":"in_progress","candidates":0,"finalPhotos":0,"visuallyChecked":0,"usageConfirmed":0}},"scope":"云南20站；阶段2内容审计完成，继续真实照片；不写src/build/verify"}
fp=os.path.join(RES,"progress.json")
existed=os.path.isfile(fp)
old=json.load(open(fp,encoding="utf-8")) if existed else {}
if existed and isinstance(old,dict):progress=old
progress["updatedAt"]=now
progress["stages"]=progress.get("stages",{})
progress["stages"]["2"]={"status":cp["status"],"pass":cp["pass"],"checkpoint":"research/checkpoint-stage2.json","stationCount":len(S),"errors":len(errors),"warnings":len(warnings)}
if isinstance(old.get("stages",{}).get("1"),dict):progress["stages"]["1"]=old["stages"]["1"]
if isinstance(old.get("stages",{}).get("3"),dict):progress["stages"]["3"]=old["stages"]["3"]
progress["stages"]["2"].update({"checkpoint":"research/checkpoint-stage2.json","pass":cp["pass"],"status":cp["status"],"errors":len(errors),"warnings":len(warnings)})
json.dump(progress,open(fp,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({"pass":cp["pass"],"stations":len(S),"uniqueIds":len(set(ids)),"errors":errors,"warnings":warnings,"files":["research/checkpoint-stage2.json","research/progress.json"]},ensure_ascii=False))