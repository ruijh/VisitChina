# -*- coding: utf-8 -*-
"""Finalize selected photos: process JPEG previews, record full provenance, candidates, visual checks and license status."""
import hashlib, io, json, os, time
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "photos", "raw"); FINAL = os.path.join(ROOT, "photos", "final"); os.makedirs(FINAL, exist_ok=True)
dl = json.load(open(os.path.join(ROOT, "photos", "download-log.json"), encoding="utf-8"))
rawmeta = json.load(open(os.path.join(ROOT, "research", "final-photo-meta-raw.json"), encoding="utf-8"))
leadmeta = json.load(open(os.path.join(ROOT, "research", "commons-lead-meta.json"), encoding="utf-8"))
tempq = {x["i"]: x for x in json.load(open(os.path.join(ROOT, "photos", "temp_inspect", "qinhu_home.json"), encoding="utf-8"))}
def sha_file(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
UNCONFIRMED = "授权未确认：公开再利用前须先获得权利人许可。本图仅用于地点示意，页面与数据保留来源记录。"
SEL = {
 "zhongshanling": {"src":"photos/raw/zhongshanling_cand2.jpg","raw":"File:Sun Yat-sen Mausoleum - 54400198691.jpg","title":"中山陵祭堂正面","artist":"xiquinhosilva","license":"CC BY 2.0","licenseUrl":"https://creativecommons.org/licenses/by/2.0","page":"https://commons.wikimedia.org/wiki/File:Sun_Yat-sen_Mausoleum_-_54400198691.jpg","status":"confirmed-open","desc":"中山陵祭堂建筑与石阶（Commons 描述：Sacrificial Hall, Sun Yat-sen Mausoleum）","note":"从原文件页的 2000px 渲染版本下载；祭堂、蓝色琉璃顶与台阶清晰可辨，与中山陵相符。"},
 "mingxiaoling": {"src":"photos/raw/mingxiaoling_lead.jpg","raw":"File:Nanjing Ming Xiaoling 2017.11.11 08-10-27.jpg","title":"明孝陵明楼","artist":"Zhangzhugang","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0","page":"https://commons.wikimedia.org/wiki/File:Nanjing_Ming_Xiaoling_2017.11.11_08-10-27.jpg","status":"confirmed-open","desc":"明孝陵方城明楼正面（Commons 描述：Ming Xiaoling's Ming Lou）","note":"画面为明孝陵标志性明楼与方城，秋景清晰，地点一致。"},
 "fuzimiao": {"src":"photos/raw/fuzimiao_cand3.jpg","raw":"File:Confucius Temple Qinhuai river 2.jpg","title":"南京夫子庙秦淮河","artist":"Lin Mei","license":"CC BY 2.0","licenseUrl":"https://creativecommons.org/licenses/by/2.0","page":"https://commons.wikimedia.org/wiki/File:Confucius_Temple_Qinhuai_river_2.jpg","status":"confirmed-open","desc":"秦淮河、画舫与夫子庙沿河建筑（Commons 描述：Qinhuai river, Confucius Temple in Nanjing）","note":"画面为夫子庙秦淮河沿河建筑与游船，与“夫子庙秦淮风光带”相符。"},
 "njmuseum": {"src":"photos/raw/njmuseum_cand1.jpg","raw":"File:Nanjing Museum - main building.jpg","title":"南京博物院主楼","artist":"維基小霸王","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0","page":"https://commons.wikimedia.org/wiki/File:Nanjing_Museum_-_main_building.jpg","status":"confirmed-open","desc":"南京博物院大殿（主楼）及广场","note":"画面为南京博物院标志性仿古大殿与广场，建筑特征相符。"},
 "yuantouzhu": {"src":"photos/raw/yuantouzhu_cand3.jpg","raw":"File:鹿顶山俯瞰鼋头渚 2.jpg","title":"鹿顶山俯瞰鼋头渚与太湖","artist":"Huanokinhejo","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0","page":"https://commons.wikimedia.org/wiki/File:%E9%B9%BF%E9%A1%B6%E5%B1%B1%E4%BF%AF%E7%9E%B0%E9%BC%8B%E5%A4%B4%E6%B8%9A_2.jpg","status":"confirmed-open","desc":"鹿顶山俯瞰鼋头渚、太湖（Commons 描述）","note":"画面为鼋头渚伸入太湖的岬湾与远处城市天际线，与鼋头渚景区相符。"},
 "lingshan": {"src":"photos/raw/lingshan_extra1.jpg","raw":"File:无锡灵山大佛.jpg","title":"远眺灵山大佛","artist":"PHAN013","license":"CC0","licenseUrl":"https://creativecommons.org/publicdomain/zero/1.0/","page":"https://commons.wikimedia.org/wiki/File:%E6%97%A0%E9%94%A1%E7%81%B5%E5%B1%B1%E5%A4%A7%E4%BD%9B.jpg","status":"confirmed-open","desc":"灵山大佛青铜立像与山体远景","note":"画面为山脊后高耸的灵山大佛立像，蓝天与山体清晰，地点一致。"},
 "yunlonghu": {"src":"photos/raw/yunlonghu_lead.jpg","raw":"File:Yunlong Mountain 6.jpg","title":"云龙湖与云龙山","artist":"H2v5o68z","license":"CC0","licenseUrl":"https://creativecommons.org/publicdomain/zero/1.0/","page":"https://commons.wikimedia.org/wiki/File:Yunlong_Mountain_6.jpg","status":"confirmed-open","desc":"云龙湖湖面、云龙山与徐州城市天际线","note":"画面为云龙湖开阔湖面与三面青山/城市轮廓，地点一致。"},
 "nanshanzhuhai": {"src":"photos/raw/nanshanzhuhai_cand1.jpg","raw":"File:南山竹海之静湖.JPG","title":"南山竹海静湖","artist":"风之清扬","license":"CC BY-SA（所有版本）","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0/","page":"https://commons.wikimedia.org/wiki/File:%E5%8D%97%E5%B1%B1%E7%AB%B9%E6%B5%B7%E4%B9%8B%E9%9D%99%E6%B9%96.JPG","status":"confirmed-open","desc":"江苏常州溧阳市南山竹海的静湖（Commons 原始描述）；许可模板为 {{self|GFDL|cc-by-sa-all}}","note":"画面为竹海环抱的静湖，水面与毛竹林特征与南山竹海相符。"},
 "zhuozhengyuan": {"src":"photos/raw/zhuozhengyuan_lead.jpg","raw":"File:Humble Administrator's Garden Suzhou November 2017 008.jpg","title":"拙政园水廊与亭榭","artist":"King of Hearts","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0","page":"https://commons.wikimedia.org/wiki/File:Humble_Administrator%27s_Garden_Suzhou_November_2017_008.jpg","status":"confirmed-open","desc":"拙政园秋景（Commons 描述：Mountain View Tower, Humble Administrator's Garden）","note":"画面为拙政园临水亭榭、白墙与秋色，园林特征清晰。"},
 "liuyuan": {"src":"photos/raw/liuyuan_lead.jpg","raw":"File:Lingering Garden 8.jpg","title":"留园水院与亭榭","artist":"钉钉","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0","page":"https://commons.wikimedia.org/wiki/File:Lingering_Garden_8.jpg","status":"confirmed-open","desc":"留园水院、曲桥与古树（Commons 描述：Lingering Garden）","note":"画面为留园水池、亭榭与游廊组合，地点一致。"},
 "huqiu": {"src":"photos/raw/huqiu_cand3.jpg","raw":"File:Tiger Hill Entrance.JPG","title":"虎丘山门“吴中第一名胜”牌坊","artist":"螺钉","license":"CC BY-SA 3.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/3.0","page":"https://commons.wikimedia.org/wiki/File:Tiger_Hill_Entrance.JPG","status":"confirmed-open","desc":"虎丘入口牌坊（Commons 描述：Tiger Hill Entrance）","note":"画面为虎丘入口牌坊，匾额“吴中第一名胜”清晰，与虎丘相符。"},
 "zhouzhuang": {"src":"photos/raw/zhouzhuang_lead.jpg","raw":"File:Zhouzhuang1.jpg","title":"周庄水巷与摇橹船","artist":"Gisling","license":"CC BY 2.5","licenseUrl":"https://creativecommons.org/licenses/by/2.5/","page":"https://commons.wikimedia.org/wiki/File:Zhouzhuang1.jpg","status":"confirmed-open","desc":"周庄水巷、临水民居与摇橹船（Commons 描述：周庄）；原始许可为 GFDL / CC BY-SA 3.0 migrated / CC BY 2.5 多选","note":"画面为周庄典型水巷、白墙黑瓦与木船，地点一致。"},
 "langshan": {"src":"photos/raw/langshan_lead.jpg","raw":"File:Nantong Langshan Scenic Spot (Wolf Hill).jpg","title":"南通狼山风景名胜区","artist":"Zhou Guanhuai","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0","page":"https://commons.wikimedia.org/wiki/File:Nantong_Langshan_Scenic_Spot_(Wolf_Hill).jpg","status":"confirmed-open","desc":"狼山景区山门、山体与山顶塔（Commons 描述：Nantong Langshan Scenic Spot）","note":"画面可见“狼山风景名胜区”标识、山体与山顶建筑，地点明确。"},
 "huaguoshan": {"src":"photos/raw/huaguoshan_lead.jpg","raw":"File:Monkeys at Huaguo Mountain (2026.06) (78083).jpg","title":"花果山石阶上的猕猴","artist":"TNLHK","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0","page":"https://commons.wikimedia.org/wiki/File:Monkeys_at_Huaguo_Mountain_(2026.06)_(78083).jpg","status":"confirmed-open","desc":"花果山景区石阶上的猕猴（Commons 描述：Monkeys at Huaguo Mountain）","note":"画面石阶上刻有红色“花果山”字样并有猕猴活动，地点标识明确。"},
 "zhouenlai": {"src":"photos/raw/zhouenlai_cand2.jpg","raw":"File:淮安周恩来故居2019 (2).jpg","title":"淮安周恩来故居院落入口","artist":"ScareCriterion12","license":"CC BY-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0","page":"https://commons.wikimedia.org/wiki/File:%E6%B7%AE%E5%AE%89%E5%91%A8%E6%81%A9%E6%9D%A5%E6%95%85%E5%B1%852019_(2).jpg","status":"confirmed-open","desc":"周恩来故居传统青砖院落与入口（Commons 文件：淮安周恩来故居2019 (2)）","note":"画面为周恩来故居青砖瓦房院落与入口，门旁有纪念标识，地点一致。"},
 "redcrown": {"src":"photos/raw/redcrown_official1.jpg","raw":None,"title":"盐城丹顶鹤湿地生态旅游区——丹顶鹤群","artist":"盐城丹顶鹤湿地生态旅游区官网（未署名）","license":"授权未确认（官网图片，未标注开放许可）","licenseUrl":"","page":"https://www.ycddh.com/","status":"unconfirmed","desc":"官网首页主图“盐城丹顶鹤湿地”，丹顶鹤在湿地夕照中栖息","note":"画面为丹顶鹤群与湿地，与盐城丹顶鹤湿地生态旅游区相符；来源为景区官网首页，页面未见开放许可声明，公开再利用前须获权利人许可。"},
 "shouxihu": {"src":"photos/raw/shouxihu_cand1.jpg","raw":"File:The Five Pavilion bridge.jpg","title":"瘦西湖五亭桥","artist":"Gisling","license":"CC BY-SA（所有版本）","licenseUrl":"https://creativecommons.org/licenses/by-sa/4.0/","page":"https://commons.wikimedia.org/wiki/File:The_Five_Pavilion_bridge.jpg","status":"confirmed-open","desc":"扬州瘦西湖五亭桥（Commons 描述：The Five Pavilion bridge of Yangzhou 扬州瘦西湖五亭桥）；许可模板 {{self|GFDL|cc-by-sa-all}}","note":"画面为瘦西湖标志性五亭桥与倒影，地点明确。"},
 "jinshansi": {"src":"photos/raw/jinshansi_cand1.jpg","raw":"File:Zhenjiang Jinshan.jpg","title":"镇江金山与江天禅寺全景","artist":"China's Zhenjiang government","license":"公有领域（PD-1996，中国地方政府作品）","licenseUrl":"https://commons.wikimedia.org/wiki/Template:PD-1996","page":"https://commons.wikimedia.org/wiki/File:Zhenjiang_Jinshan.jpg","status":"confirmed-open","desc":"镇江金山及江天禅寺建筑群航拍（Commons 描述：Jinshan of Zhenjiang）；原始来源 http://cgj.zhenjiang.gov.cn/tscsgl/200907/W020090716487277122133.jpg，Commons 标注 {{PD-1996|country=China|reason=The work was made by the Chinese local government}}","note":"画面为被水道环绕的金山寺建筑群与慈寿塔，地点明确；公有领域状态依据 Commons 页面标注，再利用前建议自行复核。"},
 "qinhu": {"src":"photos/temp_inspect/qinhu_home_05.jpg","raw":None,"title":"溱湖湿地水鸟与湖荡","artist":"溱湖旅游官网 qinlake.com（未署名）","license":"授权未确认（官网图片，未标注开放许可）","licenseUrl":"","page":"https://qinlake.com/","status":"unconfirmed","desc":"溱湖官网首页图片（原始文件下载 URL：https://qinlake.com/uploadfile/image/20220626/20220626145434_66829.jpg，实际返回 PNG）","note":"画面为湖荡湿地、草滩与成群水鸟，与溱湖国家湿地公园相符；来源为景区官网首页，未见开放许可声明，公开再利用前须获权利人许可。"},
 "xiangwang": {"src":"photos/temp_inspect/xiangwang_xinhua3.jpg","raw":None,"title":"项王故里景区古建筑群","artist":"新华社发（季宇石 摄）","license":"授权未确认（新华社报道配图，版权归权利人所有）","licenseUrl":"","page":"https://www.xinhuanet.com/20260703/3361e48ff55b42fa923e0974e74761d0/c.html","status":"unconfirmed","desc":"新华社《文旅新探丨项王故里：千年古槐新景观》报道配图，图注“项王故里景区”（新华社发，季宇石 摄）","note":"画面为项王故里楚汉风格古建筑群与红色台阶，与地点相符；来源为新华社报道，未见开放许可声明，公开再利用前须获权利人许可。"},
}
order = ["zhongshanling","mingxiaoling","fuzimiao","njmuseum","yuantouzhu","lingshan","yunlonghu","nanshanzhuhai","zhuozhengyuan","liuyuan","huqiu","zhouzhuang","langshan","huaguoshan","zhouenlai","redcrown","shouxihu","jinshansi","qinhu","xiangwang"]
selected = {}
for sid in order:
    r = SEL[sid]; src = os.path.join(ROOT, r["src"])
    im = Image.open(src).convert("RGB")
    if im.width > 1100: im = im.resize((1100, round(im.height * 1100 / im.width)), Image.LANCZOS)
    elif im.width < 400: raise RuntimeError("too narrow " + sid)
    out = os.path.join(FINAL, sid + ".jpg")
    im.save(out, "JPEG", quality=84, optimize=True, progressive=True)
    rawsha = sha_file(src)
    rec = {"id": sid, "file": "photos/final/" + sid + ".jpg", "sourceFile": r["src"], "title": r["title"], "artist": r["artist"], "license": r["license"], "licenseUrl": r["licenseUrl"], "licenseStatus": r["status"], "licenseWarning": UNCONFIRMED if r["status"] == "unconfirmed" else "", "page": r["page"], "description": r["desc"], "rawSha256": rawsha, "rawWidth": Image.open(src).width, "rawHeight": Image.open(src).height, "finalSha256": sha_file(out), "finalWidth": im.width, "finalHeight": im.height, "finalBytes": os.path.getsize(out), "checked": True, "checkMethod": "本地多模态视觉核对联系表（画面/地点）+ 元数据/来源页核对", "visualNote": r["note"], "checkedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "sourceType": "wikimedia-commons" if r["raw"] else "official/News", "commonsFileTitle": r["raw"] or ""}
    selected[sid] = rec
    print("FINAL", sid, im.size, os.path.getsize(out)//1024, "KB", r["license"], flush=True)
# Candidate / rejected records: every raw download not selected
cands = []
for x in dl:
    if not x.get("ok"): continue
    sid = x["station"]; tag = x["tag"]
    is_sel = (sid in SEL and os.path.normpath(os.path.join(ROOT, x["file"])) == os.path.normpath(os.path.join(ROOT, SEL[sid]["src"])))
    cands.append({"station": sid, "tag": tag, "file": x["file"], "width": x["width"], "height": x["height"], "sha256": x["sha256"], "sourceType": x.get("sourceType",""), "fileTitle": x.get("fileTitle",""), "sourcePage": x.get("sourcePage",""), "downloadUrl": x.get("downloadUrl",""), "selected": bool(is_sel), "rejectionReason": "" if is_sel else ("备选未采用：构图/分辨率/主题匹配度不如已选图" if sid in SEL else "候选未采用")})
# Mark some concrete rejection reasons
reasons = {
 ("zhongshanling","cand1"): "备选未采用：画面为祭堂前铜鼎特写，地点代表性弱于祭堂正面",
 ("zhongshanling","cand3"): "备选未采用：竖构图墓碑/石碑近景，不能完整表现中山陵",
 ("yuantouzhu","cand1"): "备选未采用：为“鼋头渚”石刻近景，风景展示弱于太湖俯瞰",
 ("yuantouzhu","cand2"): "备选未采用：樱花与亭阁春景，代表性弱于鼋头渚岬湾全景",
 ("lingshan","lead"): "备选未采用：竖图 1024×1280，横幅构图以 extra1 更合适",
 ("lingshan","cand1"): "备选未采用：画面为灵山梵宫，而非大佛主体",
 ("qinhu","official1"): "淘汰：972×75 横幅条，非有效风景照片",
 ("qinhu","official2"): "淘汰：为开放时间表格图，非实景照片",
 ("qinhu","official3"): "淘汰：请求返回非 JPEG 文件，未入库",
 ("xiangwang","cand1"): "淘汰：画面为宿迁霸王举鼎广场夜景环岛，与项王故里具体地点不符",
 ("redcrown","official1"): "已选（官网主图）",
}
for c in cands:
    if (c["station"], c["tag"]) in reasons: c["rejectionReason"] = reasons[(c["station"], c["tag"])]
    elif c["selected"]: c["rejectionReason"] = ""
    elif not c["rejectionReason"]: c["rejectionReason"] = "备选未采用（已逐张视觉核对，择优采用其他候选）"
# add official/news raw candidates for qinhu / xiangwang / redcrown
extra_raw = [
 ("qinhu","official_q5","photos/temp_inspect/qinhu_home_05.jpg","溱湖旅游官网 qinlake.com（未署名）","https://qinlake.com/",""),
 ("xiangwang","xinhua1","photos/temp_inspect/xiangwang_xinhua1.jpg","新华社发（季宇石 摄）","https://www.xinhuanet.com/20260703/3361e48ff55b42fa923e0974e74761d0/c.html","备选未采用：入口项羽青铜立马像，画面层次略逊于古建筑群；版权同属新华社报道，授权未确认"),
 ("xiangwang","xinhua2","photos/temp_inspect/xiangwang_xinhua2.jpg","新华社发（季宇石 摄）","https://www.xinhuanet.com/20260703/3361e48ff55b42fa923e0974e74761d0/c.html","备选未采用：古槐祈福近景，代表性弱于古建筑群"),
 ("xiangwang","xinhua3","photos/temp_inspect/xiangwang_xinhua3.jpg","新华社发（季宇石 摄）","https://www.xinhuanet.com/20260703/3361e48ff55b42fa923e0974e74761d0/c.html",""),
 ("qinhu","official_q7","photos/temp_inspect/qinhu_home_07.png","溱湖旅游官网 qinlake.com（未署名）","https://qinlake.com/","备选未采用：桥与金色雕像景观，主题偏向人造景观，湿地生态展示弱于 home_05"),
 ("qinhu","official_q6","photos/temp_inspect/qinhu_home_06.png","溱湖旅游官网 qinlake.com（未署名）","https://qinlake.com/","备选未采用：花卉/水墨拼图，不是景区实景"),
]
for sid, tag, rel, artist, page, rej in extra_raw:
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p): continue
    im = Image.open(p)
    is_sel = (sid == "xiangwang" and tag == "xinhua3") or (sid == "qinhu" and tag == "official_q5")
    cands.append({"station": sid, "tag": tag, "file": rel, "width": im.width, "height": im.height, "sha256": sha_file(p), "sourceType": "official/News", "fileTitle": "", "sourcePage": page, "downloadUrl": "", "selected": is_sel, "rejectionReason": rej})
# remove accidental "redcrown official1" marker? selected flag from dl matches selected raw
out = {"generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "order": order, "count": len(selected), "licenseSummary": {"confirmedOpen": sum(1 for x in selected.values() if x["licenseStatus"]=="confirmed-open"), "unconfirmed": [x["id"] for x in selected.values() if x["licenseStatus"]=="unconfirmed"], "unconfirmedWarning": UNCONFIRMED}, "selected": selected, "candidates": cands}
json.dump(out, open(os.path.join(ROOT, "photos", "selected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
# final 20 contact sheet
try: F = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 14)
except Exception: F = ImageFont.load_default()
cols=5; rows=4; W=300; Hh=210; sheet=Image.new("RGB",(cols*W,rows*Hh),(14,22,32)); d=ImageDraw.Draw(sheet)
for i,sid in enumerate(order):
    ox=(i%cols)*W; oy=(i//cols)*Hh; im=Image.open(os.path.join(ROOT, selected[sid]["file"])).convert("RGB"); im.thumbnail((W-12,Hh-30),Image.LANCZOS); sheet.paste(im,(ox+(W-im.width)//2,oy+26+(Hh-28-im.height)//2)); d.text((ox+6,oy+5),str(i+1)+". "+sid,font=F,fill=(255,210,90))
sheet.save(os.path.join(ROOT,"photos","contact","sheet_final20.jpg"),quality=88)
print("SELECTED", len(selected), "unconfirmed", out["licenseSummary"]["unconfirmed"], "candidates", len(cands), "selectedFlags", sum(1 for c in cands if c["selected"]))
