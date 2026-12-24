# -*- coding: utf-8 -*-
"""按人工挑选结果下载正式照片（960px），抓取作者/许可信息，裁成 3:2 并生成缩略图。
用法：python tools/pick_photos.py   （PICKS 里是 景点id -> 候选序号 或 文件标题）
"""
import json, os, re, html, time, urllib.parse, urllib.request
from PIL import Image

ROOT = r"E:\3D地图\shandong-guide"
CAND_JSON = os.path.join(ROOT, "data", "photos", "candidates.json")
FINAL = os.path.join(ROOT, "data", "photos", "final")
os.makedirs(FINAL, exist_ok=True)
UA = "Shandong3DGuide/1.0 (offline travel guide build; python-urllib)"

# 人工筛选结果（见 data/photos/sheets/*.jpg）。None 表示该景点暂无合适照片。
PICKS = json.load(open(os.path.join(ROOT, "data", "photos", "picks.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "data", "photos", "picks.json")) else {}


def get(url, binary=False, tries=4, wait=40):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print("  429, wait", wait, flush=True)
                time.sleep(wait)
            else:
                print("  HTTP", e.code, url[:90], flush=True)
                time.sleep(3 * (i + 1))
        except Exception as e:
            print("  ERR", e, flush=True)
            time.sleep(3 * (i + 1))
    return None


def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def file_info(title):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "titles": title, "prop": "imageinfo",
        "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 960,
    })
    d = get(url)
    time.sleep(1.5)
    if not d or "query" not in d:
        return None
    for p in d["query"].get("pages", {}).values():
        ii = (p.get("imageinfo") or [None])[0]
        if not ii:
            continue
        em = ii.get("extmetadata") or {}
        return {
            "title": p.get("title", title),
            "url": ii.get("thumburl") or ii.get("url"),
            "pageUrl": ii.get("descriptionurl", ""),
            "artist": strip_html((em.get("Artist") or {}).get("value", "")),
            "license": strip_html((em.get("LicenseShortName") or {}).get("value", "")),
            "licenseUrl": (em.get("LicenseUrl") or {}).get("value", ""),
            "desc": strip_html((em.get("ImageDescription") or {}).get("value", "")),
            "date": strip_html((em.get("DateTimeOriginal") or {}).get("value", "")),
            "origW": ii.get("width"), "origH": ii.get("height"),
        }
    return None


def crop32(im, focus=0.5):
    w, h = im.size
    if w / h > 1.5:
        nw = int(round(h * 1.5))
        x = int((w - nw) * 0.5)
        return im.crop((x, 0, x + nw, h))
    nh = int(round(w / 1.5))
    y = int((h - nh) * focus)
    return im.crop((0, y, w, y + nh))


def fit32(im, focus=0.5):
    """横图裁成 3:2；竖图保留完整主体，两侧用自身的模糊暗化版本填充。"""
    from PIL import ImageFilter, ImageEnhance
    w, h = im.size
    if w / h >= 1.25:
        return crop32(im, focus)
    cw, ch = int(round(h * 1.5)), h
    sc = max(cw / w, ch / h)
    bg = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS)
    x0 = (bg.width - cw) // 2
    y0 = (bg.height - ch) // 2
    bg = bg.crop((x0, y0, x0 + cw, y0 + ch)).filter(ImageFilter.GaussianBlur(ch / 22))
    bg = ImageEnhance.Brightness(bg).enhance(0.62)
    fg = im.resize((int(round(w * ch / h)), ch), Image.LANCZOS)
    bg.paste(fg, ((cw - fg.width) // 2, 0))
    return bg


def clean_artist(a):
    a = re.sub(r"^No machine-readable author provided\.?\s*", "", a or "")
    a = re.sub(r"\s*\(\s*User:[^)]*\)", "", a)
    a = re.sub(r"^User:", "", a).strip()
    a = re.sub(r"\s*[-–—]\s*Own work.*$", "", a)
    if len(a) > 56:
        a = a[:54].rstrip() + "…"
    return a or "Wikimedia Commons 贡献者"


def main():
    cands = json.load(open(CAND_JSON, encoding="utf-8"))
    meta_path = os.path.join(FINAL, "_meta.json")
    meta_all = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
    for aid, pick in PICKS.items():
        if pick is None:
            continue
        lst = cands.get(aid) or []
        if isinstance(pick, dict):
            pick = pick.get("pick")
        if isinstance(pick, int):
            if pick >= len(lst):
                print(aid, "候选序号越界", flush=True)
                continue
            title = lst[pick]["title"]
        else:
            title = pick if pick.startswith("File:") else "File:" + pick
        key = aid + "|" + title
        if key in meta_all and os.path.exists(os.path.join(FINAL, aid + ".jpg")):
            continue
        info = file_info(title)
        if not info or not info["url"]:
            print(aid, "未取得文件信息", title, flush=True)
            continue
        data = get(info["url"], binary=True, tries=3, wait=20)
        time.sleep(0.4)
        if not data:
            print(aid, "下载失败", flush=True)
            continue
        tmp = os.path.join(FINAL, aid + ".raw")
        with open(tmp, "wb") as f:
            f.write(data)
        im = Image.open(tmp).convert("RGB")
        focus = 0.5
        if isinstance(pick, dict):
            focus = float(pick.get("focus", 0.5))
        im = fit32(im, focus).resize((960, 640), Image.LANCZOS)
        im.save(os.path.join(FINAL, aid + ".jpg"), quality=84, optimize=True, progressive=True)
        im.resize((264, 176), Image.LANCZOS).save(os.path.join(FINAL, aid + ".thumb.jpg"), quality=80, optimize=True)
        os.remove(tmp)
        artist = clean_artist(info["artist"])
        credit = artist + (" · " + info["license"] if info["license"] else "")
        meta_all[key] = {
            "id": aid, "title": info["title"], "pageUrl": info["pageUrl"], "artist": artist,
            "license": info["license"], "licenseUrl": info["licenseUrl"], "credit": credit,
            "caption": credit + " · Wikimedia Commons", "desc": info["desc"][:160], "date": info["date"][:30],
            "width": 960, "height": 640, "origW": info["origW"], "origH": info["origH"],
        }
        with open(os.path.join(FINAL, aid + ".json"), "w", encoding="utf-8") as f:
            json.dump(meta_all[key], f, ensure_ascii=False, indent=1)
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta_all, f, ensure_ascii=False, indent=1)
        print(aid, "ok", info["title"], "|", credit, flush=True)


if __name__ == "__main__":
    main()
