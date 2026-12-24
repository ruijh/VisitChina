# 江西19站，坐标来源核实，照片来自本地选片
for layer in ("place","water","waterway","water_name","mountain_peak","park"):
    if not os.path.exists(os.path.join(GEO,"osm_"+layer+".json")):sys.exit("缺少江西原始图层:"+layer)
facts={x["id"]:x for x in load_json("research","facts.json")["items"]}
coords={x["id"]:x for x in load_json("research","coords.json")}
coords["xiannvhu"]=load_json("research","xiannvhu-coordinate.json")
cfg=load_json("data","attractions.json")
ATTRACTIONS,TIER_META,TOUR_ORDER=cfg["attractions"],cfg["tiers"],cfg["order"]
ids={a["id"] for a in ATTRACTIONS}
assert len(ATTRACTIONS)==EXPECTED_STATIONS==19==len(TOUR_ORDER)==len(ids)
assert ids==set(TOUR_ORDER)==set(facts)==set(coords)
json.dump([coords[i] for i in TOUR_ORDER],open(os.path.join(RESEARCH,"coords-verified.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
selected=load_json("photos","selected.json")
attractions=[]
for a in ATTRACTIONS:
    i=a["id"];f=facts[i];c=coords[i]
    if not prov.buffer(.003).contains(Point(a["lng"],a["lat"])):sys.exit("江西界外："+i)
    if len(f["highlights"]) < 3 or len(f["tips"]) < 3:sys.exit("缺失旅行要点："+i)
    ph=selected.get(i)
    if not ph or ph.get("checked") is not True or not ph.get("page") or not ph.get("artist") or not ph.get("license"):
        sys.exit("图片/视觉/来源/作者/授权缺项："+i)
    im=Image.open(os.path.join(PHOTOS,"final",os.path.basename(ph["file"]))).convert("RGB")
    if min(im.size)<400:sys.exit("图像像素过低："+i)
    if im.width/im.height>2.0:
        nw=int(im.height*16/10);left=max(0,(im.width-nw)//2);im=im.crop((left,0,left+nw,im.height))
        ph=dict(ph);ph["note"]=(ph.get("note","")+"；全景图居中裁切").strip("；")
    if max(im.size)>760:
        sc=760/max(im.size);im=im.resize((int(im.width*sc),int(im.height*sc)),Image.LANCZOS)
    im.save(os.path.join(BUILD,"photos",i+".jpg"),quality=76,optimize=True)
    photo={"file":"photos/"+i+".jpg","w":im.width,"h":im.height,"title":ph["title"],"artist":ph["artist"],"license":ph["license"],"licenseUrl":ph.get("licenseUrl",""),"page":ph["page"],"desc":ph.get("desc",""),"note":ph.get("note",""),"sourceType":ph.get("sourceType","")}
    practical={"ticket":f.get("ticket",""),"hours":f.get("hours",""),"transport":f.get("transport",""),"bestSeason":f.get("best_time",""),"duration":f.get("duration",""),"booking":f.get("booking","")}
    notes=c.get("coordStatus",c.get("notes",a.get("coordNotes","")))
    attractions.append({"id":i,"name":a["name"],"tier":a["tier"],"city":a["city"],"county":f.get("county",""),"lat":a["lat"],"lng":a["lng"],"coordSource":a["coordSource"],"coordNotes":notes,"coordAccuracy":notes,"coordCheck":c.get("coordCheck",""),"level":f.get("level",""),"summary":f.get("summary",""),"highlights":f["highlights"],"tips":f["tips"],"practical":practical,"sources":f.get("sources",[]),"dataNote":f.get("notes",""),"photo":photo})
print("江西19站完整合并，未使用外省景点资料")
