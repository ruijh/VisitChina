# -*- coding: utf-8 -*-
import os,json,re,hashlib,time,urllib.request
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));WARN="未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）"
DATA=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"));ST=DATA["stations"]
def parse(txt):
    try:return json.loads(re.search(r"\{[\s\S]*\}",txt).group())
    except:return {"locationFit":"uncertain","unparsed":True}
visual={};files=[]
for n in (0,5,10,15):
    a=n;b=n+5;fp=os.path.join(ROOT,"research","visual-final-%d-%d.json"%(a,b));j=json.load(open(fp,encoding="utf-8"));files.append("research/"+os.path.basename(fp))
    for up,res in zip(j["uploads"],j["result"]["results"]):visual[up["id"]]={"response":res.get("description",""),"result":parse(res.get("description","")),"success":res.get("success") is True,"evidence":"research/visual-final-%d-%d.json"%(a,b)}
selection=json.load(open(os.path.join(ROOT,"research","photo-selection.json"),encoding="utf-8"));sel={x["stationId"]:x for x in selection}
sel["songzanlin-pan"]={"sourceCandidate":"songzanlin temple complex candidate"}
rows=[];errors=[]
for s in ST:
    sid=s["id"];fp=os.path.join(ROOT,"photos","final",sid+".jpg");b=open(fp,"rb").read();h=hashlib.sha256(b).hexdigest();im=Image.open(fp);im.load();w,hh=im.size
    candidates=json.load(open(os.path.join(ROOT,"photos","candidates",sid,"candidates.json"),encoding="utf-8"));r=next((x for x in candidates if x.get("sha256")==h),None)
    if not r: errors.append(sid+": no SHA-matching candidate")
    elif r["stationId"]!=sid:errors.append(sid+": candidate station mismatch")
    v=visual.get(sid) or {};o=v.get("result",{}); license=r.get("license","") if r else "";url=r.get("licenseUrl","") if r else ""
    good=v.get("success") and o.get("locationFit") is True and o.get("realPhoto") is True and o.get("captionChinese")
    openLicense=(license.startswith("CC BY") or license=="CC0") and url.startswith("http") and bool(r.get("author"))
    status="pending-licence-page-validation" if good and openLicense else " rejected"
    rows.append({"id":sid,"file":"photos/final/"+sid+".jpg" if good else None,"width":w,"height":hh,"bytes":len(b),"sha256":h,"candidateFile":r.get("file") if r else None,"title":r.get("title") if r else None,"url":r.get("url") if r else None,"sourcePage":r.get("sourcePage") if r else None,"author":r.get("author") if r else None,"license":license,"licenseUrl":url,"licenseEvidence":r.get("licenseEvidence") if r else None,"visualResult":o,"visualEvidence":v.get("evidence"),"status":status,"usageConfirmed":False,"checked":False,"checkedScope":None})
    if not good:errors.append(sid+": visual not pass")
    if not openLicense:errors.append(sid+": open licence metadata not pass")
out={"audit":"final-sha-candidate-visual-metadata-binding","updatedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"visualEvidence":files,"errors":errors,"pass":not errors and len(rows)==20,"rows":rows}
json.dump(out,open(os.path.join(ROOT,"research","photo-final-preflight.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({"pass":out["pass"],"errors":errors,"sites":len(rows),"visuals":len(visual),"licenses":list(sorted(set(x["license"] for x in rows)))},ensure_ascii=False))