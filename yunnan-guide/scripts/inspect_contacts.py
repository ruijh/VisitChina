# -*- coding: utf-8 -*-
import os,sys,json,subprocess,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));RES=os.path.join(ROOT,"research")
DATA=json.load(open(os.path.join(ROOT,"data","attractions.json"),encoding="utf-8"));stations=DATA["stations"]
def call(args):
    exe=r"C:\Users\ruijh\.minimax\bin\hosts\prod-aa3ac854a1e69cdd\mcode-tools.cmd"
    p=subprocess.run([exe]+args[1:],cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=250)
    if p.returncode: raise RuntimeError(p.stderr or p.stdout)
    return json.loads(p.stdout[p.stdout.find("{"):])
start=int(sys.argv[1]);end=int(sys.argv[2]); subset=stations[start:end]; info=[]; uploads=[]
for s in subset:
    path=os.path.join(ROOT,"photos","candidates",s["id"],"contact-sheet.jpg")
    r=call(["mcode-tools","upload_temp_url",path]);url=r["temp_url"];uploads.append({"id":s["id"],"shaFile":path,"url":url})
    p='这是云南景点【%s（%s）】的候选对比图，横向标有CANDIDATE 1、2、3。请真正查看图片，逐一说明主体画面、是否像合成/插画/地图、是否有不适合作为该云南景点主图的问题（同名异地、文字牌、航拍失控等）；选一个最能清晰代表该地点且是真实外景照片的编号。若都不能确认地点或质量则返回0。末尾输出严格JSON：selected为编号，checks为各编号-description-usable三元组数组，再加reason。照片来自指定景点Commons分类，描述仅用于辅助，勿因提示而盲目确认。'%(s['name'],s['id'])
    info.append({"url":url,"mime_type":"image/jpeg","prompt":p})
    print("UPLOADED",s["id"],flush=True)
args={"image_info":info};ap=os.path.join(RES,"visual-args-%d-%d.json"%(start,end));json.dump(args,open(ap,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
result=call(["mcode-tools","connector","call","connector__matrix__describe_images","--args-file",ap])
out={"batch":[start,end],"retrievedAt":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"tool":"connector__matrix__describe_images","uploads":uploads,"result":result}
fp=os.path.join(RES,"visual-candidates-%d-%d.json"%(start,end));json.dump(out,open(fp,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(json.dumps({"evidence":fp,"result":result},ensure_ascii=False))