# -*- coding: utf-8 -*-
"""Download photo candidates from Wikimedia Commons via commons thumb.php and official sites; record hashes/dims incrementally."""
import hashlib, io, json, os, time, urllib.parse, requests
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "photos", "raw"); os.makedirs(RAW, exist_ok=True)
LOG = os.path.join(ROOT, "photos", "download-log.json")
H = {"User-Agent": "JiangsuTravelMapResearch/1.0 (offline travel map build)"}
# (stationId, tag, commons File name without 'File:', requested width) or official URL via dict
ITEMS = [
 ("zhongshanling","cand1","Sun Yat-sen Mausoleum 2016.7.16-1.jpg",2000),
 ("zhongshanling","cand2","Sun Yat-sen Mausoleum - 54400198691.jpg",2000),
 ("zhongshanling","cand3","Zhongshanling2110.JPG",1600),
 ("mingxiaoling","lead","Nanjing Ming Xiaoling 2017.11.11 08-10-27.jpg",2000),
 ("mingxiaoling","cand1","Stone Elephant Road - camels - P1060452.JPG",1600),
 ("mingxiaoling","cand2","明孝陵-明楼3.jpg",1600),
 ("fuzimiao","lead","LingXingMen of Nanjing Confucian Temple.jpg",1920),
 ("fuzimiao","cand1","Night View of Nanjing Fuzimiao.jpg",1600),
 ("fuzimiao","cand2","Qinhuai River Night.jpg",1600),
 ("fuzimiao","cand3","Confucius Temple Qinhuai river 2.jpg",1600),
 ("njmuseum","lead","Banner of Nanjing Museum, 2015-06-20.jpg",2000),
 ("njmuseum","cand1","Nanjing Museum - main building.jpg",1600),
 ("njmuseum","cand2","Nanjing Museum2.jpg",1600),
 ("yuantouzhu","cand1","鼋头渚.jpg",1800),
 ("yuantouzhu","cand2","鹿顶迎晖 太湖鼋头渚.jpg",2000),
 ("yuantouzhu","cand3","鹿顶山俯瞰鼋头渚 2.jpg",2000),
 ("lingshan","lead","LinShanDaFo.jpg",1024),
 ("lingshan","cand1","Lingshan Brahma Palace.jpg",1600),
 ("lingshan","cand2","Fangongwuxi.jpg",1600),
 ("lingshan","cand3","LingShanDaFo Hand.jpg",1200),
 ("yunlonghu","lead","Yunlong Mountain 6.jpg",2000),
 ("yunlonghu","cand1","小南湖山水 - panoramio.jpg",1600),
 ("nanshanzhuhai","lead","南山竹海景区大门 (20250518).jpg",2000),
 ("nanshanzhuhai","cand1","南山竹海之静湖.JPG",1600),
 ("nanshanzhuhai","cand2","溧阳南山竹海的缆车 20180625.jpg",1600),
 ("zhuozhengyuan","lead","Humble Administrator's Garden Suzhou November 2017 008.jpg",2000),
 ("zhuozhengyuan","cand1","The Humble Administrator's Garden, Suzhou, China (37825378061).jpg",2000),
 ("zhuozhengyuan","cand2","Xiangzhou of Zhuozhengyuan Suzhou 4th Aug 2006.jpg",1600),
 ("liuyuan","lead","Lingering Garden 8.jpg",2000),
 ("liuyuan","cand1","Lingering Garden - Cloud-Capped Peak 20220904.jpg",1600),
 ("liuyuan","cand2","Keting Lingering Garden.jpg",1600),
 ("huqiu","lead","Pagoda Yunyan Ta.jpg",1357),
 ("huqiu","cand1","Tiger Hill Suzhou 2004 07 25.jpg",1600),
 ("huqiu","cand2","Yunyansi Pagoda 2.jpg",1600),
 ("huqiu","cand3","Tiger Hill Entrance.JPG",1600),
 ("zhouzhuang","lead","Zhouzhuang1.jpg",2000),
 ("zhouzhuang","cand1","周庄沈厅.JPG",1600),
 ("zhouzhuang","cand2","周庄全福讲寺.JPG",1600),
 ("langshan","lead","Nantong Langshan Scenic Spot (Wolf Hill).jpg",2000),
 ("langshan","cand1","Buddhist temple on Wolf Hill.JPG",1600),
 ("huaguoshan","lead","Monkeys at Huaguo Mountain (2026.06) (78083).jpg",2000),
 ("zhouenlai","lead","Zhou Enlai1.jpg",1585),
 ("zhouenlai","cand1","淮安周恩来故居2019 (1).jpg",1600),
 ("zhouenlai","cand2","淮安周恩来故居2019 (2).jpg",1600),
 ("shouxihu","lead","Five Pavilion Bridge and White Pagoda 2017.jpg",2000),
 ("shouxihu","cand1","The Five Pavilion bridge.jpg",1600),
 ("shouxihu","cand2","Twenty four bridge.JPG",1600),
 ("jinshansi","lead","20240806 Jinshan Si.jpg",2000),
 ("jinshansi","cand1","Zhenjiang Jinshan.jpg",1600),
 ("jinshansi","cand2","20240806 Cishou Ta.jpg",1600),
 ("xiangwang","cand1","宿迁霸王举鼎广场夜景 - panoramio.jpg",1600),
]
# official-site items
OFFICIAL = [
 ("redcrown","official1","https://www.ycddh.com/AppUpload/Image/0126322acf604c8a85172c3b9075114b.jpg","https://www.ycddh.com/","盐城丹顶鹤湿地生态旅游区官网首页主图（站内图片）"),
 ("qinhu","official1","https://qinlake.com/uploadfile/image/20220623/20220623111709_85888.jpg","https://qinlake.com/","溱湖旅游官网首页轮播图（站内图片）"),
 ("qinhu","official2","https://qinlake.com/uploadfile/image/20220710/20220710194550_66475.jpg","https://qinlake.com/","溱湖旅游官网首页图片（站内图片）"),
 ("qinhu","official3","https://qinlake.com/uploadfile/image/20220626/20220626145434_66829.jpg","https://qinlake.com/","溱湖旅游官网首页图片（站内图片）"),
]
log = json.load(open(LOG, encoding="utf-8")) if os.path.exists(LOG) else []
def save_log(): json.dump(log, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def store(sid, tag, body, meta):
    rec = dict(meta); rec.update({"station": sid, "tag": tag, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "downloadedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
    try:
        im = Image.open(io.BytesIO(body)); im.load()
        if im.format != "JPEG" or im.width < 400: raise ValueError("not JPEG or width<400")
        rec.update({"ok": True, "format": im.format, "width": im.width, "height": im.height})
        fn = os.path.join(RAW, sid + "_" + tag + ".jpg"); open(fn, "wb").write(body); rec["file"] = os.path.relpath(fn, ROOT).replace("\\", "/")
    except Exception as e:
        rec.update({"ok": False, "error": str(e)}); print("INVALID", sid, tag, e, flush=True)
    log.append(rec); save_log(); return rec
def get_commons(sid, tag, fname, width):
    if any(r.get("station") == sid and r.get("tag") == tag and r.get("ok") for r in log): return
    url = "https://commons.wikimedia.org/w/thumb.php?f=" + urllib.parse.quote(fname) + "&w=" + str(width)
    for attempt in range(5):
        try:
            r = requests.get(url, headers=H, timeout=40)
            if r.status_code == 200 and r.content[:2] == b"\xff\xd8":
                rec = store(sid, tag, r.content, {"sourceType": "wikimedia-commons", "fileTitle": "File:" + fname, "sourcePage": "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(fname.replace(" ", "_")), "downloadUrl": url, "requestedWidth": width, "attempt": attempt + 1})
                print("OK", sid, tag, rec.get("width"), "x", rec.get("height"), rec.get("bytes"), flush=True); return
            print("BAD", sid, tag, r.status_code, len(r.content), "retry", r.headers.get("retry-after"), flush=True)
            time.sleep(min(int(r.headers.get("retry-after") or 8) + 2, 35))
        except Exception as e:
            print("ERR", sid, tag, repr(e)[:80], flush=True); time.sleep(2 + attempt * 2)
    log.append({"station": sid, "tag": tag, "ok": False, "error": "download failed after retries", "fileTitle": "File:" + fname, "downloadUrl": url}); save_log()
def get_official(sid, tag, url, page, note):
    if any(r.get("station") == sid and r.get("tag") == tag and r.get("ok") for r in log): return
    for attempt in range(4):
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}, timeout=40)
            if r.status_code == 200 and len(r.content) > 10000:
                rec = store(sid, tag, r.content, {"sourceType": "official-site", "sourcePage": page, "downloadUrl": url, "sourceNote": note, "attempt": attempt + 1})
                print("OK", sid, tag, rec.get("width"), "x", rec.get("height"), rec.get("bytes"), flush=True); return
            print("BAD official", sid, tag, r.status_code, len(r.content), flush=True)
        except Exception as e: print("ERR official", sid, tag, repr(e)[:80], flush=True)
        time.sleep(2 + attempt * 2)
    log.append({"station": sid, "tag": tag, "ok": False, "error": "official download failed", "downloadUrl": url}); save_log()
print("start commons", len(ITEMS), "official", len(OFFICIAL), flush=True)
for i, (sid, tag, fname, w) in enumerate(ITEMS):
    get_commons(sid, tag, fname, w); time.sleep(0.9)
for row in OFFICIAL:
    get_official(*row); time.sleep(0.6)
print("DONE ok", sum(1 for r in log if r.get("ok")), "failed", sum(1 for r in log if not r.get("ok")), flush=True)
