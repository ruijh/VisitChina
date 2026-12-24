# -*- coding: utf-8 -*-
"""为每个景点检索 Wikimedia（Wikipedia 媒体列表 + Commons 搜索）上的真实照片候选。
串行、慢速、带退避，避免触发 API 限流；结果增量写入 candidates.json，可断点续跑。"""
import json, os, re, sys, time, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

ROOT = r"E:\3D地图\shandong-guide"
CAND = os.path.join(ROOT, "data", "photos", "cand")
SHEET = os.path.join(ROOT, "data", "photos", "sheets")
OUT = os.path.join(ROOT, "data", "photos", "candidates.json")
os.makedirs(CAND, exist_ok=True)
os.makedirs(SHEET, exist_ok=True)
UA = "Shandong3DGuide/1.0 (offline travel guide build; python-urllib)"

TARGETS = {
    "taishan": (["Mount Tai", "Taishan Shandong"], "泰山", "Mount Tai"),
    "qufu": (["Temple of Confucius Qufu", "Kong Miao"], "曲阜孔庙", "Temple of Confucius"),
    "penglai": (["Penglai Pavilion", "Penglaige"], "蓬莱阁", "Penglai Pavilion"),
    "laoshan": (["Laoshan", "Mount Lao Qingdao"], "崂山", "Mount Lao"),
    "baotu": (["Baotu Spring", "趵突泉"], "趵突泉", "Baotu Spring"),
    "daminghu": (["Daming Lake", "大明湖"], "大明湖", "Daming Lake"),
    "zhanqiao": (["Zhanqiao Pier", "Qingdao pier"], "栈桥 (青岛)", "Zhanqiao Pier"),
    "badaguan": (["Badaguan", "八大关"], "八大关", "Badaguan"),
    "beer": (["Tsingtao Brewery Museum", "Tsingtao Brewery"], "青岛啤酒博物馆", "Tsingtao Brewery"),
    "liugongdao": (["Liugong Island", "刘公岛"], "刘公岛", "Liugong Island"),
    "taierzhuang": (["Tai'erzhuang", "台儿庄古城"], "台儿庄古城", "Tai'erzhuang Ancient City"),
    "huanghekou": (["Yellow River Delta", "Yellow River estuary"], "黄河口生态旅游区", "Yellow River Delta"),
    "mengshan": (["Mount Meng Shandong", "Mengshan Linyi"], "蒙山", "Mount Meng"),
    "qingzhou": (["Qingzhou old town", "Qingzhou Shandong"], "青州古城", "Qingzhou"),
    "changdao": (["Changdao Yantai", "Miaodao Islands"], "长岛 (烟台)", "Changdao"),
    "nishan": (["Nishan Qufu", "Nishan Sacred Land"], "尼山圣境", "Nishan"),
    "zhoucun": (["Zhoucun Zibo", "周村古商城"], "周村古商城", "Zhoucun"),
    "qiwenhua": (["Linzi Zibo", "Qi culture museum"], "齐文化博物馆", "Linzi"),
    "weifang": (["Weifang Kite Museum", "Weifang kite"], "潍坊风筝博物馆", "Weifang Kite Museum"),
    "caozhou": (["Caozhou Peony Garden", "Heze peony"], "曹州牡丹园", "Caozhou Peony Garden"),
    "guangyue": (["Guangyue Tower", "光岳楼"], "光岳楼", "Guangyue Tower"),
    "wanpingkou": (["Rizhao beach", "Wanpingkou"], "万平口", "Rizhao"),
    "zhuquan": (["Zhuquan village", "竹泉村"], "竹泉村", "Zhuquan Village"),
    "yangmadao": (["Yangma Island", "养马岛"], "养马岛", "Yangma Island"),
    "badaju": (["Zibo Badaju", "Zibo barbecue"], "八大局", "Badaju"),
    "weishanhu": (["Weishan Lake", "微山湖"], "微山湖", "Weishan Lake"),
    "qianfoshan": (["Thousand Buddha Mountain Jinan", "千佛山"], "千佛山", "Thousand Buddha Mountain"),
    "xinhaoshan": (["Signal Hill Qingdao", "信号山"], "信号山公园", "Signal Hill Park"),
    "chengshantou": (["Chengshantou", "成山头"], "成山头", "Chengshantou"),
    "dixiaxiagu": (["Yishui underground canyon", "地下大峡谷"], "地下大峡谷", "Yishui Underground Canyon"),
    "yangjiabu": (["Yangjiabu", "杨家埠"], "杨家埠", "Yangjiabu"),
    "taoci": (["Zibo Ceramics Museum", "淄博陶瓷琉璃馆"], "淄博中国陶瓷琉璃馆", "Zibo Ceramics Museum"),
}

TARGETS2 = {
    "mengshan": (["Mengshan National Forest Park", "Pingyi Mengshan", "龟蒙顶", "Yimeng Mountain"], "沂蒙山", "Yimeng Mountain"),
    "changdao": (["Changdao island Shandong", "Changshan Islands", "九丈崖", "长岛 烟台"], "庙岛群岛", "Changshan Islands"),
    "qiwenhua": (["Qi Culture Museum", "Linzi Qi State ruins", "齐文化博物馆", "临淄齐国故城"], "齐国故城", "Linzi"),
    "caozhou": (["Caozhou Peony Garden", "Heze peony garden", "菏泽牡丹园", "Caozhou Heze"], "菏泽牡丹", "Caozhou"),
    "yangmadao": (["Yangma Island Yantai", "养马岛", "Yangmadao", "Muping Yangma"], "养马岛", "Yangma Island"),
    "huanghekou": (["Yellow River Estuary", "Dongying Yellow River", "黄河入海口", "Yellow River mouth Shandong"], "黄河入海口", "Yellow River Estuary"),
}

BAD = re.compile(r"(map|diagram|plan|logo|seal|stamp|flag|coat.of.arms|icon|svg|chart|graph|locator|blank|orthographic|\.pdf|\.tif|\.webm|\.ogv|\.gif|barnstar|award|signature|drawing|painting|sketch|engraving|postcard|book|page|scan|locator|relief|shaded|wiki|commons-|symbol|character|portrait)", re.I)


def get(url, binary=False, tries=4, wait=40):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print("  429, wait", wait, flush=True)
                time.sleep(wait)
            else:
                time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3 * (i + 1))
    return None


def media_list(host, title):
    url = f"https://{host}/api/rest_v1/page/media-list/" + urllib.parse.quote(title.replace(" ", "_"))
    d = get(url)
    time.sleep(1.2)
    out = []
    if not d:
        return out
    for it in d.get("items", []):
        if it.get("type") != "image" or not it.get("srcset"):
            continue
        t = it.get("title", "")
        if BAD.search(t):
            continue
        src = it["srcset"][0]["src"]
        if src.startswith("//"):
            src = "https:" + src
        out.append({"title": t, "thumb": src.split("?")[0], "origin": f"{host.split('.')[0]}wiki:{title}", "lead": bool(it.get("leadImage"))})
    return out


def commons_search(q, limit=10):
    url = "https://api.wikimedia.org/core/v1/commons/search/page?" + urllib.parse.urlencode({"q": q, "limit": limit})
    d = get(url)
    time.sleep(1.2)
    out = []
    if not d:
        return out
    for p in d.get("pages", []):
        if not p.get("key", "").startswith("File:"):
            continue
        th = p.get("thumbnail") or {}
        if th.get("mimetype") not in ("image/jpeg", "image/png") or not th.get("url"):
            continue
        t = p["title"]
        if BAD.search(t):
            continue
        u = th["url"].split("?")[0].replace("/60px-", "/500px-")
        out.append({"title": t, "thumb": u, "origin": f"commons:{q}", "lead": False})
    return out


def download(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return True
    data = get(url, binary=True, tries=3, wait=20)
    if not data:
        return False
    with open(path, "wb") as f:
        f.write(data)
    time.sleep(0.35)
    return True


def work(aid, cfg, limit=5, base=0):
    queries, zh, en = cfg
    zh_items = media_list("zh.wikipedia.org", zh)
    en_items = media_list("en.wikipedia.org", en)
    cs = []
    for q in queries:
        cs += commons_search(q)
    zh_lead = [c for c in zh_items if c["lead"]]
    zh_gal = [c for c in zh_items if not c["lead"]]
    en_lead = [c for c in en_items if c["lead"]]
    en_gal = [c for c in en_items if not c["lead"]]
    ordered = zh_lead + en_lead + zh_gal[:3] + cs + en_gal[:2]
    out, seen = [], set()
    for c in ordered:
        if c["title"] in seen:
            continue
        seen.add(c["title"])
        out.append(c)
        if len(out) >= limit:
            break
    keep = []
    for k, c in enumerate(out):
        fn = f"{aid}_{base + k:02d}.jpg"
        if download(c["thumb"], os.path.join(CAND, fn)):
            c["file"] = fn
            keep.append(c)
    return keep


def font(size):
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_sheets(result, per_sheet=8, cols=5):
    ids = list(result.keys())
    tw, th, pad, lab = 300, 200, 8, 24
    f, fs = font(17), font(13)
    for s in range(0, len(ids), per_sheet):
        chunk = ids[s:s + per_sheet]
        sheet = Image.new("RGB", (cols * (tw + pad) + pad, len(chunk) * (lab + th + pad) + pad), (24, 26, 32))
        d = ImageDraw.Draw(sheet)
        y = pad
        for i in chunk:
            d.text((pad, y), f"{i}  ({len(result[i])})", fill=(255, 220, 120), font=f)
            y += lab
            for k, c in enumerate(result[i]):
                x = pad + k * (tw + pad)
                try:
                    im = Image.open(os.path.join(CAND, c["file"])).convert("RGB")
                    im.thumbnail((tw, th))
                    sheet.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
                except Exception:
                    pass
                d.rectangle([x, y, x + tw, y + th], outline=(70, 74, 84))
                d.text((x + 4, y + 2), f"{i}_{k:02d}", fill=(255, 90, 90), font=fs)
                d.text((x + 4, y + th - 18), c["title"][5:60], fill=(220, 230, 240), font=fs)
            y += th + pad
        sheet.save(os.path.join(SHEET, f"sheet_{s // per_sheet}.jpg"), quality=80)


def main():
    global SHEET
    pass2 = "--pass2" in sys.argv
    targets = TARGETS2 if pass2 else TARGETS
    if pass2:
        SHEET = os.path.join(SHEET, "pass2")
        os.makedirs(SHEET, exist_ok=True)
    result = {}
    if os.path.exists(OUT):
        result = json.load(open(OUT, encoding="utf-8"))
    for aid, cfg in targets.items():
        old = result.get(aid) or []
        if not pass2 and old:
            continue
        try:
            new = work(aid, cfg, 8 if pass2 else 5, len(old) if pass2 else 0)
        except Exception as e:  # noqa
            print(aid, "ERR", e, flush=True)
            new = []
        result[aid] = old + new
        print(aid, "+", len(new), "=>", len(result[aid]), flush=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    make_sheets({k: result[k] for k in targets if k in result})
    print("done", sum(len(v) for v in result.values()), flush=True)


if __name__ == "__main__":
    main()
