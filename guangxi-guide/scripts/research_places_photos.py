# -*- coding: utf-8 -*-
import json, os, time, re, hashlib, html, io
import requests
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAN = os.path.join(ROOT, "photos", "candidates"); os.makedirs(CAN, exist_ok=True)
RES = os.path.join(ROOT, "research"); os.makedirs(RES, exist_ok=True)
UA = {"User-Agent": "GuangxiTravelMapResearch/1.0 (offline educational travel map; contact: local)"}
# id, 中文名, 地市, Wikimedia Commons 搜索词, 备用(纬度,经度), 代表点类型
ST = [
 ("guilin_lijiang","桂林漓江","桂林市","漓江 桂林",(25.2660,110.2990),"河流/风景河段（大范围线性景区代表点，非景区大门）"),
 ("yulong_river","阳朔遇龙河","桂林市","遇龙河 阳朔",(24.7670,110.4350),"河流/田园景区（大范围景区代表点，非竹筏码头）"),
 ("xingping","兴坪古镇","桂林市","兴坪 阳朔",(24.9367,110.5240),"古镇聚落（镇区代表点）"),
 ("longji","龙脊梯田","桂林市","龙脊梯田 龙胜",(25.7986,110.1244),"梯田文化景观（大范围景区代表点）"),
 ("maoershan","猫儿山","桂林市","猫儿山 广西",(25.8664,110.4127),"山峰（OSM 山峰点，主峰）"),
 ("bajiaozhai","八角寨","桂林市","八角寨 资源",(26.2700,110.7830),"丹霞山峰/景区（大范围景区代表点）"),
 ("huangyao","黄姚古镇","贺州市","黄姚古镇",(24.2467,111.1975),"古镇聚落（镇区代表点）"),
 ("wuzhou_qilou","梧州骑楼城","梧州市","梧州 骑楼",(23.4750,111.3080),"历史文化街区（街区代表点，非单一建筑）"),
 ("chengyang","程阳八寨","柳州市","程阳风雨桥 三江",(25.8830,109.6420),"侗寨/风雨桥（景区代表点，含多个寨子）"),
 ("longtan","柳州龙潭公园","柳州市","龙潭公园 柳州",(24.2900,109.4100),"城市喀斯特公园（公园代表点）"),
 ("beihai_silver","北海银滩","北海市","北海银滩",(21.4080,109.1360),"海滨沙滩（岸线代表点，非单一入口）"),
 ("weizhou","涠洲岛","北海市","涠洲岛 火山",(21.0350,109.1220),"火山岛（岛屿代表点，大范围景区）"),
 ("sanniangwan","三娘湾","钦州市","三娘湾 钦州",(21.6350,108.7850),"海湾景区（海湾代表点，非码头）"),
 ("detian","德天瀑布","崇左市","德天瀑布",(22.8565,106.7225),"瀑布（瀑布核心景观代表点）"),
 ("youyiguan","友谊关","崇左市","友谊关 凭祥",(21.9738,106.7100),"关隘/历史建筑（关楼代表点）"),
 ("huashan","花山岩画","崇左市","花山岩画 宁明",(22.2425,107.0120),"岩画遗址（崖壁核心区代表点，非游客中心）"),
 ("tongling","通灵大峡谷","百色市","通灵大峡谷 靖西",(23.0280,106.5650),"峡谷/瀑布（峡谷景区代表点）"),
 ("dashiwei","乐业大石围天坑","百色市","大石围天坑 乐业",(24.9030,106.4870),"天坑（坑口核心景观代表点，非入口）"),
 ("bama_panyang","巴马盘阳河","河池市","巴马 盘阳河",(24.1900,107.2230),"河流/长寿文化区（河段代表点，非单一景区门）"),
 ("qingxiushan","南宁青秀山","南宁市","青秀山 南宁",(22.7850,108.3980),"城市山地公园（公园代表点）")
]
def strip(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()
out = []
for idx, (sid, name, city, query, fb, kind) in enumerate(ST):
    rec = {"id": sid, "name": name, "city": city, "query": query, "fallback": {"lat": fb[0], "lng": fb[1]}, "objectKind": kind, "nominatim": [], "candidates": []}
    try:
        r = requests.get("https://nominatim.openstreetmap.org/search", params={"q": query, "format": "jsonv2", "limit": 5, "countrycodes": "cn", "viewbox": "104.3,26.5,112.2,20.8", "bounded": 1, "accept-language": "zh-CN"}, headers=UA, timeout=30)
        if r.status_code == 200:
            for x in r.json():
                lat, lon = float(x["lat"]), float(x["lon"])
                if 20.8 <= lat <= 26.5 and 104.3 <= lon <= 112.2:
                    rec["nominatim"].append({"lat": lat, "lng": lon, "display": x.get("display_name"), "class": x.get("class"), "type": x.get("type"), "osm": x.get("osm_type"), "osm_id": x.get("osm_id")})
    except Exception as e:
        rec["nominatim_error"] = repr(e)[:120]
    time.sleep(1.15)
    params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrsearch": query + " filetype:bitmap", "gsrlimit": 8, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600}
    data = None
    for att in range(5):
        try:
            rr = requests.get("https://commons.wikimedia.org/w/api.php", params=params, headers=UA, timeout=40)
            if rr.status_code == 200 and rr.text.lstrip().startswith("{"):
                data = rr.json(); break
            print("COMMONS_HTTP", sid, rr.status_code, flush=True)
        except Exception as e:
            print("COMMONS_ERR", sid, repr(e)[:80], flush=True)
        time.sleep(2 + att * 2)
    pages = (data or {}).get("query", {}).get("pages", {})
    rows = sorted(pages.values(), key=lambda p: p.get("index", 99))
    cidx = 0
    for p in rows:
        if cidx >= 3: break
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") != "image/jpeg" or (ii.get("width") or 0) < 800: continue
        url = ii.get("thumburl") or ii.get("url")
        raw = None
        for att in range(4):
            try:
                dr = requests.get(url, headers=UA, timeout=45)
                if dr.status_code == 200 and dr.content[:2] == b"\xff\xd8":
                    im = Image.open(io.BytesIO(dr.content)); im.load()
                    if im.format == "JPEG" and im.size[0] >= 400: raw = dr.content; break
                print("DL_BAD", sid, dr.status_code, len(dr.content), flush=True)
            except Exception as e:
                print("DL_ERR", sid, repr(e)[:70], flush=True)
            time.sleep(1.5 + att * 1.5)
        if raw is None: continue
        cidx += 1
        fn = os.path.join(CAN, "%s_%d.jpg" % (sid, cidx))
        open(fn, "wb").write(raw)
        im = Image.open(fn); em = ii.get("extmetadata") or {}
        g = lambda k: strip((em.get(k) or {}).get("value", ""))
        rec["candidates"].append({"file": os.path.relpath(fn, ROOT).replace("\\", "/"), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "width": im.size[0], "height": im.size[1], "title": p.get("title"), "page": ii.get("descriptionurl"), "originalUrl": ii.get("url"), "downloadUrl": url, "artist": g("Artist") or g("Credit"), "license": g("LicenseShortName"), "licenseUrl": g("LicenseUrl"), "credit": g("Credit")[:200], "description": g("ImageDescription")[:300], "downloadedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
        time.sleep(0.6)
    out.append(rec)
    print("STATION", idx + 1, sid, "nominatim", len(rec["nominatim"]), "candidates", len(rec["candidates"]), flush=True)
    json.dump({"generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "stations": out}, open(os.path.join(RES, "place_photo_candidates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("DONE", sum(len(x["candidates"]) for x in out), "candidates", flush=True)
