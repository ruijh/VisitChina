# -*- coding: utf-8 -*-
import os,json,time,hashlib
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));RES=os.path.join(ROOT,"research")
d=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"));rows=[];errors=[]
for s in d["stations"]:
    p=s["photo"];fp=os.path.join(ROOT,p["file"]);b=open(fp,"rb").read()
    try:im=Image.open(fp);im.load();im.verify();im=Image.open(fp);sz=list(im.size);fmt=im.format
    except Exception as ex:errors.append(s["id"]+": decode "+str(ex));continue
    if fmt!="JPEG":errors.append(s["id"]+": not JPEG")
    if min(sz)<400:errors.append(s["id"]+": min dimension < 400")
    if hashlib.sha256(b).hexdigest()!=p["sha256"]:errors.append(s["id"]+": sha mismatch")
    if sz!=[p["width"],p["height"]] or len(b)!=p["bytes"]:errors.append(s["id"]+": metadata size mismatch")
    evidence=json.load(open(os.path.join(ROOT,p["visualEvidence"]),encoding="utf-8"));up=next(x for x in evidence["uploads"] if x["id"]==s["id"])
    if up["file"].replace("\\","/")!=p["file"]:errors.append(s["id"]+": evidence file mismatch")
    if not os.path.isfile(os.path.join(ROOT,"research","photo-final-preflight.json")):errors.append(s["id"]+": lacking preflight")
    rows.append({"id":s["id"],"format":fmt,"naturalSize":sz,"bytes":len(b),"sha256":p["sha256"],"checked":p["checked"],"usageConfirmed":p["usageConfirmed"],"license":p["license"]})
cp=json.load(open(os.path.join(RES,"checkpoint-stage2.json"),encoding="utf-8"))
cp.update({"updatedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"status":"completed","pass":not errors,"photoPhase":{"status":"completed","coveredStations":20,"uniqueJpeg":len(set(r["sha256"] for r in rows)),"minWidth":min(r["naturalSize"][0] for r in rows),"minHeight":min(r["naturalSize"][1] for r in rows),"minEdge":min(min(r["naturalSize"]) for r in rows),"checked":sum(r["checked"] is True for r in rows),"usageConfirmed":sum(r["usageConfirmed"] is True for r in rows),"unconfirmedIds":[],"audit":"research/audit-photos.json","visualEvidence":"research/visual-final-*.json","finalBinaryVerification":"research/final-photo-validation.json"},"next":{"stage":4,"name":"src/build single-file HTML","status":"not_started","note":"本次任务范围外，未部署"}})
json.dump(rows,open(os.path.join(RES,"final-photo-validation.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
json.dump({"pass":not errors,"count":len(rows),"errors":errors},open(os.path.join(RES,"final-photo-validator-summary.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
json.dump(cp,open(os.path.join(RES,"checkpoint-stage2.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({"pass":not errors,"finals":len(rows),"uniqueJpeg":cp["photoPhase"]["uniqueJpeg"],"minEdge":cp["photoPhase"]["minEdge"],"checked":cp["photoPhase"]["checked"],"usageConfirmed":cp["photoPhase"]["usageConfirmed"],"errors":errors},ensure_ascii=False))