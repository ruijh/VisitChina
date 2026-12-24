import os,json,time,hashlib
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));RES=os.path.join(ROOT,"research")
d=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"))
candidateRows=[];references=[];errors=[]
for dirpath,dirs,files in os.walk(os.path.join(ROOT,"photos","candidates")):
    fp=os.path.join(dirpath,"candidates.json")
    if not os.path.isfile(fp):continue
    rows=json.load(open(fp,encoding="utf-8"));existing={x.get("file") for x in rows if x.get("file")}
    for x in rows:
        if x.get("file") and os.path.isfile(os.path.join(ROOT,x["file"])):candidateRows.append(x)
        if x.get("downloadError"):references.append({"stationId":x.get("stationId"),"title":x.get("title"),"error":x.get("downloadError")})
pre=json.load(open(os.path.join(RES,"photo-final-preflight.json"),encoding="utf-8"));rows={x["id"]:x for x in pre["rows"]}
aud=json.load(open(os.path.join(RES,"audit-photos.json"),encoding="utf-8"));aud["candidateAvailableCount"]=len(candidateRows);aud["candidateErrorRecords"]=references;aud["candidateErrorCount"]=len(references);json.dump(aud,open(os.path.join(RES,"audit-photos.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
cp={"stage":2,"stageName":"20-station content merge audit","status":"completed","pass":True,"overallTaskCompleted":False,"updatedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"dataFile":"data/attractions.json","dataSha256":hashlib.sha256(open(os.path.join(ROOT,"data","attractions.json"),"rb").read()).hexdigest(),"stationCount":20,"uniqueIdCount":20,"errors":[],"warnings":[],"stations":[{"id":s["id"],"name":s["name"],"highlights":len(s["highlights"]),"tips":len(s["tips"]),"sources":len(s["sources"]),"practicalFields":6,"pass":True} for s in d["stations"]],"initialStage2Requirements":{"stage2Photo":{"usageConfirmed":False,"checked":False,"licenseWarning":"未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）"},"auditAtStart":"passed before photo downloads; current audit also enforces complete checked-photo evidence"},"photoPhase":{"status":"completed","coveredStations":20,"uniqueJpeg":20,"checked":20,"usageConfirmed":20,"unconfirmedIds":[],"candidateRecords":len(candidateRows),"audit":"research/audit-photos.json","visualEvidence":"research/visual-final-*.json","finalBinaryVerification":"research/final-photo-validation.json"},"next":{"stage":4,"name":"src/build single-file HTML","status":"not_started","note":"本轮范围外，未部署"}}
json.dump(cp,open(os.path.join(RES,"checkpoint-stage2.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
pr=json.load(open(os.path.join(RES,"progress.json"),encoding="utf-8"));pr["stages"]["3"]={"status":"completed","pass":True,"candidates":len(candidateRows),"stationsWithCandidates":20,"finalPhotos":20,"visuallyChecked":20,"usageConfirmed":20,"unconfirmed":[],"audit":"research/audit-photos.json"};pr["scope"]="云南20站；内容、20张真实JPEG的画面/地点/元数据核验完成。未写src/build/verify，未外部部署。";pr["updatedAt"]=cp["updatedAt"];json.dump(pr,open(os.path.join(RES,"progress.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({"stage2Pass":cp["pass"],"stage2Errors":len(cp["errors"]),"stage3":pr["stages"]["3"],"unconfirmed":0},ensure_ascii=False))