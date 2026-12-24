# -*- coding: utf-8 -*-
import sys, json, hashlib, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor" / "python"))
from PIL import Image
R = Path(__file__).resolve().parents[1]
fin = R / "photos" / "final"
rej = R / "photos" / "rejected"
old = rej / "old-sources"
rej.mkdir(parents=True, exist_ok=True); old.mkdir(parents=True, exist_ok=True)
repl = R / "photos" / "replacements"

# archive old mismatched photos and old metadata
shutil.copy2(fin / "beijing_10.jpg", rej / "beijing_10-old-guide-plaque.jpg")
shutil.copy2(fin / "beijing_12.jpg", rej / "beijing_12-old-jinsha-mismatch.jpg")
for i in ("10", "12"):
    for suffix in ("metadata", "source"):
        src = R / "research" / "photos" / f"beijing_{i}-{suffix}.json"
        if src.exists():
            shutil.copy2(src, old / src.name)

shutil.copy2(repl / "yonghe-candidate-03.jpg", fin / "beijing_10.jpg")
shutil.copy2(repl / "capital-candidate-01.jpg", fin / "beijing_12.jpg")

new_meta = {
 "beijing_10": {
   "artist": "Jan Bockaert", "license": "CC BY-SA 2.0",
   "wikiCategories": ["CC-BY-SA-2.0", "Flickr images reviewed by FlickreviewR 2", "Yonghe Temple"],
   "page": "https://commons.wikimedia.org/wiki/File:2015-01-14_Yonghe_Temple.jpg",
   "requested_title": "2015-01-14 Yonghe Temple.jpg",
   "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/08/2015-01-14_Yonghe_Temple.jpg/1280px-2015-01-14_Yonghe_Temple.jpg",
   "credit": "https://www.flickr.com/photos/janbockaert/15722610473/",
   "original_size": [5224, 3481],
   "permission_notice": "checked仅表示画面和元数据核验；未证明另行商业授权，许可不足已标明"
 },
 "beijing_12": {
   "artist": "Gary Lee Todd, Ph.D.", "license": "CC0",
   "wikiCategories": ["CC-Zero", "Capital Museum", "Flickr images reviewed by FlickreviewR 2"],
   "page": "https://commons.wikimedia.org/wiki/File:2008_Capital_Museum,_Beijing_01.jpg",
   "requested_title": "2008 Capital Museum, Beijing 01.jpg",
   "url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/ff/2008_Capital_Museum%2C_Beijing_01.jpg/1280px-2008_Capital_Museum%2C_Beijing_01.jpg",
   "credit": "https://www.flickr.com/photos/101561334@N08/9886728323/",
   "original_size": [3888, 2592],
   "permission_notice": "checked仅表示画面和元数据核验；未证明另行商业授权，许可不足已标明"
 }
}
pm = json.load(open(R/"research"/"photo-metadata.json", encoding="utf-8"))
plan = json.load(open(R/"photos"/"photo-plan.json", encoding="utf-8"))
log = {"replaced": [], "reason": "视觉核验发现实景不匹配或非实景，保留旧文件并替换为真实同景点开放许可照片"}
for i, meta in new_meta.items():
    p = fin / f"{i}.jpg"
    im = Image.open(p); im.load()
    size = list(im.size); fmt = im.format; mode = im.mode
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    src_obj = {"id": i, "requested_title": meta["requested_title"], "page": meta["page"], "checked": False,
               "file": f"{i}.jpg", "bytes": p.stat().st_size, "decoded_size": size, "format": fmt, "mode": mode,
               "sha256": sha, "url": meta["url"]}
    (R/"research"/"photos"/f"{i}-source.json").write_text(json.dumps(src_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    meta_obj = dict(meta)
    (R/"research"/"photos"/f"{i}-metadata.json").write_text(json.dumps(meta_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    for row in pm:
        if row["id"] == i:
            row.update({"artist": meta["artist"], "license": meta["license"], "wikiCategories": meta["wikiCategories"],
                        "page": meta["page"], "permission_notice": meta["permission_notice"]})
    for row in plan:
        if row["id"] == i:
            row["name"] = meta["requested_title"]
    log["replaced"].append({"id": i, "reason": "old beijing_10 was a temple guide-map plaque (not real scenery)" if i=="beijing_10" else "old beijing_12 showed Jinsha Site Museum in Chengdu, not Capital Museum",
                            "archived_photo": str(rej / ("beijing_10-old-guide-plaque.jpg" if i=="beijing_10" else "beijing_12-old-jinsha-mismatch.jpg")),
                            "new_title": meta["requested_title"], "new_page": meta["page"], "new_license": meta["license"], "new_artist": meta["artist"],
                            "decoded_size": size, "sha256": sha})
(R/"research"/"photo-metadata.json").write_text(json.dumps(pm, ensure_ascii=False, indent=2), encoding="utf-8")
(R/"photos"/"photo-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
(rej/"README.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")

# decode all 20
rows=[]
for n in range(1,21):
    i=f"beijing_{n:02d}"; p=fin/f"{i}.jpg"
    try:
        im=Image.open(p); im.load(); im.verify() if False else None
        rows.append({"id":i,"ok":True,"format":im.format,"mode":im.mode,"width":im.width,"height":im.height,"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
    except Exception as e:
        rows.append({"id":i,"ok":False,"error":str(e)})
(R/"photos"/"decode-check.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
for r in rows: print(r["id"], r["ok"], r.get("format"), r.get("mode"), r.get("width"), r.get("height"), r.get("bytes"))
