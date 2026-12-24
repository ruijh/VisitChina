# -*- coding: utf-8 -*-
import os,json,subprocess,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
exe=r"C:\Users\ruijh\.minimax\bin\hosts\prod-aa3ac854a1e69cdd\mcode-tools.cmd"
def run(args):
    p=subprocess.run([exe]+args,cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=250)
    if p.returncode:raise RuntimeError(p.stderr or p.stdout)
    return json.loads(p.stdout[p.stdout.find("{"):])
d=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"));sm={s["id"]:s["name"] for s in d["stations"]}
info=[];uploads=[]
for sid in ("songzanlin-monastery",):
    fp=os.path.join(ROOT,"photos","candidates",sid,"contact-sheet.jpg");r=run(["upload_temp_url",fp]);url=r["temp_url"]
    uploads.append({"id":sid,"url":url,"file":os.path.relpath(fp,ROOT)})
    p="真实查看这张候选对比图，目标是云南【%s】。逐一描述CANDIDATE照片主体、能否作为该准确地点的自然/建筑实景主图；特别排除异域同名地点、餐饮特写、文字牌、绘画生成图。代表队站最好展示地点的宏观或标志要素。返回selected编号（可0），逐张description与usable，以及简短reason，末尾JSON。Commons元数据另外验证，不能只相信文字提示。"%sm[sid]
    info.append({"url":url,"mime_type":"image/jpeg","prompt":p})
ap=os.path.join(ROOT,"research","visual-review-replaced-args.json");json.dump({"image_info":info},open(ap,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
r=run(["connector","call","connector__matrix__describe_images","--args-file",ap])
out={"retrievedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"tool":"connector__matrix__describe_images","uploads":uploads,"result":r}
fp=os.path.join(ROOT,"research","visual-review-replaced.json");json.dump(out,open(fp,"w",encoding="utf-8"),ensure_ascii=False,indent=1);print(json.dumps(out,ensure_ascii=False))