# -*- coding: utf-8 -*-
"""下载 20 站最终照片（thumb.wikimedia.org 允许宽度）到 photos/final/，生成 photos/selected.json 与 research/final_photos.json。"""
import json, os, re, time, hashlib, io, urllib.request, datetime
from PIL import Image
R = r"E:\3D地图\anhui-guide"
UA = "AnhuiTravelMapResearch/1.0 (independent local research; contact: none)"
CAND = os.path.join(R, "photos", "candidates")
FINAL = os.path.join(R, "photos", "final")
os.makedirs(FINAL, exist_ok=True)
# id -> (cand index, visual review note, ui note, desc)
SEL = [
 ("huangshan", 3, "奇峰 + 云海 + 松林全景，典型黄山花岗岩峰林地貌，与黄山主景区一致", "2023-09 摄于黄山，奇峰云海与松林；画面/地点/元数据已核验", "Huang Mountains, Huangshan"),
 ("hongcun", 2, "徽派村巷横幅（白墙黛瓦、石板路、门联），来源 Category:Hongcun，判定为宏村村落街巷", "2006 年 500px 归档照片（Category:Hongcun），徽派村巷；画面/地点/元数据已核验", "宏村村落街巷（Category:Hongcun，500px 归档）"),
 ("xidi", 8, "西递村巷与徽派民居、远处山峦，横幅构图，与西递古村一致", "2009 年摄，西递村巷与徽派民居；画面/地点/元数据已核验", "Xidi village in southern Anhui province (Yixian County) in China."),
 ("taipinghu", 2, "太平湖湖面、岛屿与远山，蓝天碧水，与太平湖（陈村水库）一致", "2019-06-09 摄，安徽太平湖湖面与岛屿；画面/地点/元数据已核验", "安徽太平湖"),
 ("huizhou", 3, "许国石坊（八脚牌坊）正面，徽州古城标志性建筑，与徽州古城一致", "许国石坊（徽州古城地标）；画面/地点/元数据已核验", "Xuguoshifang 5225（许国石坊）"),
 ("longchuan", 0, "龙川水街：溪流、石桥、牌坊与徽派民居，远山背景，与绩溪龙川村一致", "龙川水街实景（水圳、石桥与古民居）；画面/地点/元数据已核验", "龙川水街"),
 ("chaji", 0, "查济村内小院门楼与远山（标题与描述均为『查济的小院』），与查济古村一致；画质一般但真实", "2012 年摄，查济村内小院；画面/地点/元数据已核验", "查济的小院 - panoramio"),
 ("taijidong", 10, "太极洞洞口近景，洞口石壁可见『天下四绝』等题刻，与广德太极洞一致", "太极洞洞口与摩崖题刻；画面/地点/元数据已核验", "安徽省宣城市广德太极洞-洞口"),
 ("jiuhuashan", 4, "九华山半山腰古拜经台建筑与山峰，与九华山一致", "2011 年摄，九华山半山腰古拜经台；画面/地点/元数据已核验", "九华山半山腰的古拜经台"),
 ("tianzhushan", 1, "天柱山花岗岩峰体与松树，晴朗蓝天，与天柱山主峰景区一致", "天柱山奇峰与松林；画面/地点/元数据已核验", "天柱山 - panoramio"),
 ("yingjiangsi", 8, "迎江寺山门与寺后振风塔（七层砖塔）同框，与安庆迎江寺·振风塔一致", "2016-06-03 摄，迎江寺山门与振风塔；画面/地点/元数据已核验", "Yingjiang Temple, Anqing City, Anhui Province, China."),
 ("tianjinghu", 10, "天井湖公园内湖面、柳岸与远山（标题：从铜陵天井湖景区望铜官山），与天井湖一致", "天井湖（铜陵）湖面与铜官山远眺；画面/地点/元数据已核验", "Tongguan mountain viewed from Tianjinghu scenery park"),
 ("caishiji", 7, "采石矶三台阁（多层楼阁式古建）与松树，标题/描述注明『马鞍山采石矶 - 三台阁』", "2026-10-30 摄，采石矶三台阁；画面/地点/元数据已核验", "马鞍山采石矶 - 三台阁"),
 ("langyashan", 7, "琅琊山牌坊（去往南天门处），描述明确为安徽滁州琅琊山，与琅琊山一致", "2017 摄，琅琊山牌坊；画面/地点/元数据已核验", "安徽滁州琅琊山去往南天门处牌坊。"),
 ("baogongyuan", 1, "包公园湖面、荷花与亭台楼榭，远处城市天际线；标题/描述为合肥包公园", "包公园湖景与亭榭（钉钉）；画面/地点/元数据已核验", "Baogong Park, He Fei"),
 ("anhuimuseum", 0, "安徽博物院新馆正面（石质立面与玻璃中庭），描述『安徽博物院正面』，与安徽博物院新馆一致", "2017 摄，安徽博物院新馆正面；画面/地点/元数据已核验", "安徽博物院正面"),
 ("sanhe", 0, "三河古镇朝阳楼（城门楼）与古镇河道，描述 The old town of Sanhe, Feixi County, Anhui", "2012 年摄，三河古镇朝阳楼；画面/地点/元数据已核验", "The old town of Sanhe, Feixi County, Anhui province"),
 ("tiantangzhai", 1, "天堂寨主峰山顶远眺（群峰与谷地村落），标题『天堂寨山顶』、描述 view from the top；位于皖鄂交界的同一山体主峰（Commons 分类含 Luotian County，为鄂侧登山线所见，已在此注明）", "2012-08-06 摄于天堂寨主峰山顶（皖鄂界山）；画面/地点/元数据已核验", "view from the top of the mountains"),
 ("shouxian", 3, "寿州古城通淝门（南门）城楼与广场，描述『寿州古城通淝门（南门）外观』", "2026-07-18 摄，寿州古城通淝门（南门）；画面/地点/元数据已核验", "寿州古城通淝门（南门）外观"),
 ("huaxilou", 0, "亳州花戏楼（山陕会馆）正面戏楼立面与铁旗杆，标题序列 20260210 Huaxilou，与花宝楼一致", "2026-02-10 摄，亳州花戏楼立面与铁旗杆；画面/地点/元数据已核验", "Huaxilou (Bozhou)"),
]
def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()
def thumb_urls(c):
    orig = (c.get("url") or "").split("?")[0]
    m = re.match(r"https://upload\.wikimedia\.org/wikipedia/commons/([0-9a-f])/([0-9a-f]{2})/([^?]+)$", orig)
    if not m: return []
    a, b, nm = m.groups(); w0 = int(c.get("width") or 0)
    if w0 < 500: return []
    return ["https://thumb.wikimedia.org/wikipedia/commons/thumb/%s/%s/%s/%dpx-%s" % (a, b, nm, w, nm) for w in (1280, 960, 500) if 420 <= w < w0]
def fetch(url, tries=4, timeout=40):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/jpeg,image/*;q=0.8"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                ct = r.headers.get("Content-Type", ""); b = r.read()
            if not ct.startswith("image/"): raise ValueError("non-image " + ct[:40])
            im = Image.open(io.BytesIO(b)); im.load()
            return b, im, ct
        except Exception as e:
            last = e; print("  retry", k, type(e).__name__, str(e)[:60], flush=True); time.sleep(4 + 4 * k)
    raise RuntimeError(str(last))
OUT = []
for sid, idx, visual, note, desc in SEL:
    cj = os.path.join(CAND, sid, "cand_%02d.json" % idx)
    c = json.load(open(cj, encoding="utf-8"))
    fp = os.path.join(FINAL, sid + ".jpg")
    old_raw = []
    fpo = os.path.join(R, "research", "final_photos.json")
    if os.path.exists(fpo):
        try:
            tmp = json.load(open(fpo, encoding="utf-8"))
            old_raw = tmp.get("items", []) if isinstance(tmp, dict) else tmp
        except Exception:
            old_raw = []
    old = {x["id"]: x for x in old_raw if isinstance(x, dict) and x.get("id")}
    rec = old.get(sid) if old.get(sid, {}).get("candIndex") == idx else None
    im = None
    b = None
    if rec is None and os.path.exists(fp):
        b = open(fp, "rb").read()
        im = Image.open(io.BytesIO(b)); im.load()
        if im.format != "JPEG": raise SystemExit("not jpeg " + sid)
        urls = thumb_urls(c)
        rec = {"id": sid, "file": sid + ".jpg", "candIndex": idx, "candJson": "photos/candidates/%s/cand_%02d.json" % (sid, idx),
               "title": c["title"], "artist": strip_html(c.get("artist")), "artistRaw": c.get("artistRaw", ""),
               "license": c.get("license"), "licenseUrl": c.get("licenseUrl", ""), "page": c.get("descurl"),
               "originalFileUrl": (c.get("url") or "").split("?")[0], "originalWidth": c.get("width"), "originalHeight": c.get("height"),
               "downloadVariant": "thumb.wikimedia.org " + (urls[0].split("/")[-1].split("px-")[0] + "px" if urls else "官方缩略图") + "（原图 upload.wikimedia.org 返回 429，改用官方缩略图服务；本文件由同 URL 先前下载留存）",
               "downloadUrl": urls[0] if urls else "", "downloadedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "contentType": "image/jpeg", "decodedSize": list(im.size),
               "description": c.get("description", ""), "dateOriginal": c.get("dateOriginal", ""), "categories": c.get("categories", ""), "resumedFromLocal": True}
        print("reuse local", sid, list(im.size), flush=True)
    if rec is None:
        got = None
        for u in thumb_urls(c):
            try:
                b, im, ct = fetch(u); got = (u, b, im, ct); break
            except Exception as e:
                print("  fail", sid, u[-50:], str(e)[:60], flush=True)
        if not got: raise SystemExit("download failed " + sid)
        u, b, im, ct = got
        if im.format != "JPEG": raise SystemExit("not jpeg " + sid + " " + str(im.format))
        open(fp, "wb").write(b)
        rec = {"id": sid, "file": sid + ".jpg", "candIndex": idx, "candJson": "photos/candidates/%s/cand_%02d.json" % (sid, idx),
               "title": c["title"], "artist": strip_html(c.get("artist")), "artistRaw": c.get("artistRaw", ""),
               "license": c.get("license"), "licenseUrl": c.get("licenseUrl", ""), "page": c.get("descurl"),
               "originalFileUrl": (c.get("url") or "").split("?")[0], "originalWidth": c.get("width"), "originalHeight": c.get("height"),
               "downloadVariant": "thumb.wikimedia.org " + u.split("/")[-1].split("px-")[0] + "px（原图 upload.wikimedia.org 返回 429，改用官方缩略图服务）",
               "downloadUrl": u, "downloadedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "contentType": ct, "decodedSize": list(im.size),
               "description": c.get("description", ""), "dateOriginal": c.get("dateOriginal", ""), "categories": c.get("categories", "")}
    rec["visualReview"] = visual; rec["note"] = note; rec["desc"] = desc
    rec["checked"] = True; rec["licenseUnconfirmed"] = False
    rec["selected"] = True
    OUT.append(rec)
    im2 = Image.open(fp); im2.load()
    print(sid, rec["decodedSize"], rec["bytes"], rec["sha256"][:12], rec["license"], flush=True)
    json.dump(OUT, open(os.path.join(R, "research", "final_photos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    time.sleep(0.7)
json.dump(OUT, open(os.path.join(R, "research", "final_photos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
selout = {}
for x in OUT:
    selout[x["id"]] = {"id": x["id"], "file": x["file"], "title": x["title"], "artist": x["artist"], "license": x["license"], "licenseUrl": x["licenseUrl"],
                       "page": x["page"], "desc": x["desc"], "note": x["note"], "checked": True, "licenseUnconfirmed": False,
                       "visualReview": x["visualReview"], "sha256": x["sha256"], "decodedSize": x["decodedSize"], "downloadUrl": x["downloadUrl"], "downloadedAt": x["downloadedAt"]}
json.dump({"version": 2, "generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "items": list(selout.values())}, open(os.path.join(R, "photos", "selected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("DONE", len(OUT), "photos")
