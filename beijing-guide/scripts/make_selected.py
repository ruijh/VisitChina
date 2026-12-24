# -*- coding: utf-8 -*-
import sys, json, hashlib, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor" / "python"))
from PIL import Image
R = Path(__file__).resolve().parents[1]
# 1) update vision report with replacements
vr = json.load(open(R/"research"/"vision"/"report-01-20.json", encoding="utf-8"))
tr = (R/"research"/"vision"/"tool-report-replace.json").read_text(encoding="utf-8-sig")
rep = json.loads(tr[tr.find("{"):])["results"]
by = {x["id"]: x for x in vr["results"]}
for idx, rid in [(0, "beijing_10"), (1, "beijing_12")]:
    old = by[rid]
    by[rid] = {"id": rid, "success": bool(rep[idx].get("success")), "description": rep[idx].get("description") or "", "error": rep[idx].get("error") or "",
               "supersededVisualEvidence": old.get("description") or "",
               "replacementReason": "旧图为雍和宫导览示意铭牌，不是实景" if rid == "beijing_10" else "旧图为成都金沙遗址博物馆展厅，与首都博物馆不符"}
vr["results"] = [by[f"beijing_{i:02d}"] for i in range(1, 21)]
vr["note"] = "01-10 初次识图中 02/05/06 曾失败，已通过 upload_temp_url 重新识别成功；10/12 视觉不匹配，已替换真实同景点照片并重新识别。"
(R/"research"/"vision"/"report-01-20.json").write_text(json.dumps(vr, ensure_ascii=False, indent=2), encoding="utf-8")

pm = {row["id"]: row for row in json.load(open(R/"research"/"photo-metadata.json", encoding="utf-8"))}
plan = {row["id"]: row for row in json.load(open(R/"photos"/"photo-plan.json", encoding="utf-8"))}
decode = {row["id"]: row for row in json.load(open(R/"photos"/"decode-check.json", encoding="utf-8"))}
attractions = json.load(open(R/"data"/"attractions.json", encoding="utf-8"))["attractions"]
names = {a["id"]: a["name"] for a in attractions}
rejlog = json.load(open(R/"photos"/"rejected"/"README.json", encoding="utf-8"))
repl_by = {x["id"]: x for x in rejlog["replaced"]}

def title_from_page(page):
    return page.rsplit("File:", 1)[-1].replace("_", " ")

items = []
for i in range(1, 21):
    sid = f"beijing_{i:02d}"
    meta = pm[sid]; v = by[sid]; d = decode[sid]
    assert d["ok"] and v["success"], f"photo not verified: {sid}"
    lic = meta["license"]
    open_ok = bool(re.match(r"^(CC0|CC BY|CC-BY|GFDL|Public domain)", lic, re.I))
    desc = v["description"].strip()
    # compact evidence: keep full description, plus conclusion (last 220 chars)
    item = {
        "id": sid, "name": names[sid], "file": f"photos/final/{sid}.jpg",
        "title": title_from_page(meta["page"]), "page": meta["page"], "artist": meta["artist"], "license": lic,
        "licenseStatus": "open" if open_ok else "unconfirmed",
        "licenseNote": ("开放许可（以来源页为准，非另行商业授权）" if open_ok else "未确认开放许可，请以来源页为准"),
        "wikiCategories": meta.get("wikiCategories", []),
        "visualEvidence": desc, "visualConclusion": desc[-260:].strip(),
        "checked": True, "checkedScope": "画面/地点/作者/来源/许可元数据核验；checked 不等于另行商业授权",
        "decoded_size": [d["width"], d["height"]], "bytes": d["bytes"], "sha256": d["sha256"],
        "note": "画面与元数据已核验 · 授权以来源页为准",
    }
    if sid in repl_by:
        item["replacedFrom"] = {"reason": repl_by[sid]["reason"], "archived": repl_by[sid]["archived_photo"]}
    items.append(item)
selected = {"province": "北京市", "generatedFrom": ["research/photo-metadata.json", "research/vision/report-01-20.json", "photos/decode-check.json"], "items": items,
            "summary": {"total": len(items), "checked": sum(1 for x in items if x["checked"]), "openLicense": sum(1 for x in items if x["licenseStatus"]=="open"), "unconfirmedLicense": sum(1 for x in items if x["licenseStatus"]=="unconfirmed"), "unchecked": 0}}
(R/"research"/"selected.json").write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8")
(R/"photos"/"selected.json").write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(selected["summary"], ensure_ascii=False))
for x in items:
    print(x["id"], x["artist"], "|", x["license"], "|", x["licenseStatus"], "|", x["decoded_size"], "|", x["name"])
