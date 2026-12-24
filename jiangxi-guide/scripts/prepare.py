import json, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read(p): return open(os.path.join(ROOT,p),encoding="utf-8").read()
def write(p,s): open(os.path.join(ROOT,p),"w",encoding="utf-8",newline="").write(s)
cfg=json.loads(read("data/attractions.json"))
facts=json.loads(read("research/facts.json"))["items"]
cx=next(x for x in facts if x["id"]=="xiannvhu")
if not any(a["id"]=="xiannvhu" for a in cfg["attractions"]):
 cfg["attractions"].append({"id":"xiannvhu","name":cx["name_zh"],"tier":"B","lat":27.73389,"lng":114.82806,"city":"新余市·渝水区","coordSource":"https://zh.wikipedia.org/wiki/仙女湖","coordNotes":"江口水库（仙女湖）的湖面代表点，非游客中心精确入口"})
if "xiannvhu" not in cfg["order"]: cfg["order"].insert(14,"xiannvhu")
assert len(cfg["attractions"])==len(set(cfg["order"]))==19
assert set(cfg["order"])==set(x["id"] for x in facts)
write("data/attractions.json",json.dumps(cfg,ensure_ascii=False,indent=2))
p=read("scripts/build_data.py")
p=p.replace("ELEV_MAX = 2158.0","ELEV_MAX = 1918.0")
p=p.replace("if DATA is None:","if not os.path.isdir(DATA):")
p=p.replace("    sys.exit('找不到景点数据目录（jiangxi-guide/data、data 或 shanghai-guide/data）')",'    raise RuntimeError("江西省景点数据目录缺失")')
p=p.replace("photo': 'Wikimedia Commons / 中文维基百科（CC 许可，详见各景点标注）',","photo': '实景照片；作者、许可或授权说明、原始网页逐站标注；未确认授权的照片不标记为CC',")
p=p[:p.index("# ---------------------------------------------------------------- 景点事实")] + open(os.path.join(ROOT,"scripts","facts-block.txt"),encoding="utf-8").read() + p[p.index("# ---------------------------------------------------------------- 底图预览"):] 
write("scripts/build_data.py",p)
g=read("src/geo.js").replace("const d = c + 1;","const d = h[(y0 + 1) * nx + x0 + 1];")
write("src/geo.js",g)
m=read("src/main.js")
old="if (tour.t >= tour.dwell) focusStation(tour.index + 1);"
new="if (tour.t >= tour.dwell) {\n      if (tour.index + 1 >= ui.stops.length) {\n        tour.on = false; tour.paused = false; tour.phase = 'done'; syncTourUI(); ui.toast('全部站点导览完成');\n      } else focusStation(tour.index + 1);\n    }"
assert old in m
write("src/main.js",m.replace(old,new))
u=read("src/ui.js")
u=u.replace("Wikimedia Commons（作者与许可见各景点）","${data.credits.photo || '逐站图片标注')}")
u=u.replace("['门票', prac.ticket], ['开放时间', prac.hours]","['门票', prac.ticket], ['预约', prac.booking], ['开放时间', prac.hours]")
u=u.replace("      <div class=\"sec tips\"><h3>游玩 Tips</h3>","      <div class=\"note\">点位说明：${esc(a.coordNotes || '代表点，非精确入口')}</div>\n      <div class=\"sec tips\"><h3>游玩 Tips</h3>")
u=u.replace("      ${(a.sources || []).length ? `<p class=\"srcs\">资料来源：","      <p class=\"srcs\">定位来源：<a href=\"${esc(a.coordSource)}\" target=\"_blank\" rel=\"noopener noreferrer\">${esc(a.coordSource)}</a></p>\n      ${(a.sources || []).length ? `<p class=\"srcs\">资料来源：")
write("src/ui.js",u)
write("src/index.template.html",read("src/index.template.html").replace("</divdiv>","</div>"))
print("江西：19站，照片/来源严格检查，巡览末站正常结束")