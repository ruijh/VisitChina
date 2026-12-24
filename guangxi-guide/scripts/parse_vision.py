import json,os,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B=os.path.join(ROOT,"research","vision_batches")
man=json.load(open(os.path.join(B,"manifest.json"),encoding="utf-8")); out=[]
for b in man:
    j=json.loads(open(os.path.join(B,"out_%d.txt"%b["batch"]),encoding="utf-8").read().strip())
    res=j.get("results",[])
    for it,rr in zip(b["items"],res):
        d=(rr.get("description") or "").replace("\n"," ").strip()
        v="相符" if d.endswith("相符") or "相符" in d[-6:] else ("不符" if "不符" in d[-6:] else "不确定")
        out.append({**it,"description":d,"verdict":v,"success":rr.get("success")})
json.dump({"generatedAt":__import__("time").strftime("%Y-%m-%dT%H:%M:%S%z"),"scope":"矩阵识图对 45 张候选 JPEG 的画面/地点符合度核验；仅代表视觉与元数据核验，不等于商业授权","items":out},open(os.path.join(ROOT,"research","visual_verification_raw.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
for x in out: print(x["file"],"|",x["verdict"],"|",x["description"][:110])
print("N",len(out),"OK",sum(1 for x in out if x["verdict"]=="相符"))
