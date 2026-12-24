# -*- coding: utf-8 -*-
import os,sys,json,subprocess,time
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));RES=os.path.join(ROOT,"research")
exe=r"C:\Users\ruijh\.minimax\bin\hosts\prod-aa3ac854a1e69cdd\mcode-tools.cmd"
def run(args):
    p=subprocess.run([exe]+args,cwd=ROOT,capture_output=True,text=True,encoding="utf-8",timeout=260)
    if p.returncode:raise RuntimeError(p.stderr or p.stdout)
    return json.loads(p.stdout[p.stdout.find("{"):])
d=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"));stations=d["stations"][int(sys.argv[1]):int(sys.argv[2])]
info=[];up=[]
for s in stations:
    fp=os.path.join(ROOT,"photos","final",s["id"]+".jpg")
    if not os.path.isfile(fp):print("MISSING",s["id"],flush=True);continue
    im=Image.open(fp);im.load();print("DECODE",s["id"],im.size,os.path.getsize(fp),flush=True)
    assert min(im.size)>=400
    r=run(["upload_temp_url",fp]);u=r["temp_url"]
    up.append({"id":s["id"],"file":"photos/final/"+s["id"]+".jpg","tempUrl":u,"decodedSize":list(im.size)})
    p="真实查看这张JPEG（不是看图名）并简述可观察画面。目标站点为云南【%s（%s）】。合理运用景观知识及画面可见要素判断：1.是否真实摄影、无明显生成图/绘画/截图/导览牌替代主景；2.是否显示与地点相符的自然或建筑要素；3.是否发现可识别的同名异地或省外主体（无法从外观判断处如实说明）。给定条件：photos/final文件必须与对应Commons分类/题名的下载文件按SHA匹配，元数据另行审查。请以审慎为主，返回JSON字段visibleScene、locationFit(true/false/uncertain)、realPhoto(true/false)、rejectionReason、captionChinese（20-45字中立客观画面说明，不编造）。"%(s["name"],s["id"])
    info.append({"url":u,"mime_type":"image/jpeg","prompt":p})
ap=os.path.join(RES,"visual-final-args-%s-%s.json"%(sys.argv[1],sys.argv[2]));json.dump({"image_info":info},open(ap,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
r=run(["connector","call","connector__matrix__describe_images","--args-file",ap])
out={"tool":"connector__matrix__describe_images","retrievedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"batch":[sys.argv[1],sys.argv[2]],"uploads":up,"result":r}
fp=os.path.join(RES,"visual-final-%s-%s.json"%(sys.argv[1],sys.argv[2]));json.dump(out,open(fp,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({"evidence":fp,"result":r},ensure_ascii=False))