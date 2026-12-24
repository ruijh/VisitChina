import json,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R=os.path.join(ROOT,"research"); B=os.path.join(R,"vision_batches"); os.makedirs(B,exist_ok=True)
urls=json.load(open(os.path.join(R,"temp_urls.json"),encoding="utf-8")); doc=json.load(open(os.path.join(R,"place_photo_candidates.json"),encoding="utf-8"))
special={"dashiwei":"本图用于中国广西乐业天坑群（代表点大石围天坑，候选可能为同群穿洞天坑），请确认是否天坑/喀斯特坑口景观，并说明能否代表乐业天坑群","bama_panyang":"本图用于中国广西河池巴马盘阳河（候选可能为盘阳河下游赐福湖），请确认是否巴马河流/湖泊景观，并说明能代表盘阳河哪一段","beihai_silver":"本图用于广西北海银滩，请确认是否沙滩海景，并留意是否明显为其他海滩","huangyao":"本图用于广西贺州昭平黄姚古镇，请确认是否古镇老街/喀斯特山水建筑","tongling":"本图用于广西百色靖西通灵大峡谷，请确认是否峡谷瀑布/溶洞景观"}
items=[]
for s in doc["stations"]:
    for c in s["candidates"]:
        fn=os.path.basename(c["file"])
        if fn not in urls or s["id"]=="maoershan": continue
        base=special.get(s["id"],"本图用于中国广西%s%s，请确认画面是否真实呈现该景点典型景观"%(s["city"],s["name"]))
        prompt=base+"。请客观描述画面主体、可见地标或文字；判断是否相符，并指出同名异地、其他省份、花卉/人物/标牌等不符风险。80字内，结尾给出：相符/不确定/不符。"
        items.append({"file":fn,"id":s["id"],"name":s["name"],"url":urls[fn],"prompt":prompt})
batches=[items[i:i+8] for i in range(0,len(items),8)]; man=[]
for i,b in enumerate(batches,1):
    json.dump({"image_info":[{"url":x["url"],"prompt":x["prompt"]} for x in b]},open(os.path.join(B,"batch_%d.json"%i),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    man.append({"batch":i,"items":[{k:x[k] for k in ("file","id","name")} for x in b]})
json.dump(man,open(os.path.join(B,"manifest.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("items",len(items),"batches",len(batches),[len(b) for b in batches])
