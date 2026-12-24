# -*- coding: utf-8 -*-
"""安徽 3D 地图综合数据审计：边界、DEM、OSM、照片、事实、HTML 内联与警示文本、许可表。输出 verify/audit/*.json。"""
import base64, hashlib, io, json, os, re, datetime
from PIL import Image
R = r"E:\3D地图\anhui-guide"
AUD = os.path.join(R, "verify", "audit")
os.makedirs(AUD, exist_ok=True)
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def lj(*p):
    with open(os.path.join(R, *p), encoding="utf-8") as f:
        return json.load(f)
def sha_file(fp):
    return hashlib.sha256(open(fp, "rb").read()).hexdigest()
def wj(name, obj):
    json.dump(obj, open(os.path.join(AUD, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

summary = {"generatedAt": now, "checks": {}}

# ---------------- 边界 ----------------
import shapely
from shapely.geometry import shape, Polygon
outline = lj("data", "geo", "anhui_outline_wgs84.json")
full = lj("data", "geo", "anhui_full_wgs84.json")
ba = lj("data", "geo", "boundary_audit.json")
g = shape(outline["features"][0]["geometry"])
polys = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
rings = []
for p in polys:
    rings.append(p.exterior)
    rings.extend(p.interiors)
def ring_ok(ring):
    c = list(ring.coords)
    return len(c) >= 4 and ring.is_valid and ring.length > 0 and Polygon(ring).area > 0
raw_files = []
for d in ("data/geo/raw", "data/geo/cities_raw"):
    dd = os.path.join(R, d)
    for fn in sorted(os.listdir(dd)):
        if fn.endswith(".json"):
            raw_files.append({"file": d + "/" + fn, "bytes": os.path.getsize(os.path.join(dd, fn)), "sha256": sha_file(os.path.join(dd, fn))[:16]})
boundary = {
    "generatedAt": now,
    "boundaryAuditPassed": bool(ba.get("passed", ba.get("PASSED", False))),
    "wgs84Type": outline["features"][0]["geometry"]["type"],
    "wgs84Rings": len(rings), "allRingsValidNonDegenerate": all(ring_ok(r) for r in rings),
    "wgs84AreaKm2": round(g.area * 111.32 * 0.8480 * 110.574, 1),
    "prefectureFeatures": len(full["features"]),
    "rawGcj02Files": len(raw_files), "rawGcj02Bytes": sum(x["bytes"] for x in raw_files),
    "rawSample": raw_files[:2],
    "note": "DataV 原 GCJ-02 文件原样保留于 data/geo/raw 与 cities_raw（字节未改）；WGS84 为独立的迭代转换派生副本（data/geo/*_wgs84.json）。",
    "detailAuditFile": "data/geo/boundary_audit.json"
}
wj("boundary.json", boundary)
summary["checks"]["boundary"] = bool(boundary["boundaryAuditPassed"] and boundary["allRingsValidNonDegenerate"])

# ---------------- DEM ----------------
dem = lj("data", "dem", "audit.json")
tl = lj("data", "dem", "tiles.json")
dem_out = {
    "generatedAt": now, "tileCount": dem["tileCount"], "tilesManifest": len(tl.get("tiles", [])),
    "allTiles256": dem["allTiles256"], "sha256VerifiedTiles": dem["sha256VerifiedTiles"],
    "zoom": dem["zoom"], "tileRange": dem["tileRange"], "mosaicSize": dem["mosaicSize"],
    "decodeFormula": "elevation_m = R*256 + G + B/256 - 32768",
    "provincePixels": dem["provincePixels"], "provinceVoidPixels": dem["provinceVoidPixels"],
    "provinceValidStats_m": dem["provinceValidStats_m"], "source": dem.get("source"),
    "detailAuditFile": "data/dem/audit.json"
}
wj("dem.json", dem_out)
summary["checks"]["dem"] = bool(dem_out["tileCount"] == 80 and dem_out["allTiles256"] and dem_out["sha256VerifiedTiles"] == 80)

# ---------------- OSM ----------------
layers = {}
for name in ("place", "water", "waterway", "water_name", "mountain_peak", "park"):
    fp = os.path.join(R, "data", "geo", "osm_" + name + ".json")
    if os.path.isfile(fp):
        feats = json.load(open(fp, encoding="utf-8")).get("features", [])
        layers[name] = {"features": len(feats), "propsKeys": sorted(list(feats[0].get("props", {}).keys())) if feats else []}
    else:
        layers[name] = {"features": 0, "missing": True}
manifest = lj("data", "geo", "osm", "tiles_manifest.json")
tiles = manifest.get("tiles", manifest if isinstance(manifest, list) else [])
extract_rep = lj("data", "geo", "osm_extract_report.json")
osm_out = {
    "generatedAt": now, "source": "OpenFreeMap planet 版本化 z10 矢量瓦片（TileJSON: data/geo/osm/openfreemap_planet.json）",
    "tileJsonTemplate": (lj("data", "geo", "osm", "openfreemap_planet.json").get("tiles") or [""])[0],
    "z10Tiles": len(tiles), "z10TileBytes": sum(int(t.get("bytes", 0)) for t in tiles),
    "layers": layers, "extractReport": {k: extract_rep.get(k) for k in list(extract_rep.keys())[:12]},
    "coordinateTransform": "MVT 像素坐标经 tile z/x/y 与 extent 展开：经度 (tx*extent+px)/(extent*2^z)*360-180；纬度 atan(sinh(pi*(1-2*(ty*extent+py_flipped)/(extent*2^z))))",
    "clipping": "按 WGS84 省界外扩 ~0.002° 裁剪并去重；残留检查见 scripts/check_osm_residue.py 与 data/geo/osm/survey.json"
}
wj("osm.json", osm_out)
summary["checks"]["osm"] = bool(all(layers[k]["features"] > 0 for k in ("place", "water", "waterway", "water_name", "mountain_peak", "park")) and len(tiles) > 0)

# ---------------- 照片 ----------------
final = lj("research", "final_photos.json")
if isinstance(final, dict):
    final = final.get("items", [])
sel = lj("photos", "selected.json")
sel_items = sel.get("items", sel) if isinstance(sel, dict) else sel
sel_map = {x["id"]: x for x in sel_items}
stations = lj("research", "stations.json")["stations"]
sid_list = [s["id"] for s in stations]
html_path = os.path.join(R, "dist", "anhui-3d-travel-map.html")
html = open(html_path, encoding="utf-8").read() if os.path.isfile(html_path) else ""
photos_out = {"generatedAt": now, "items": [], "checks": {}}
all_ok = True
for f in final:
    sid = f["id"]
    fp = os.path.join(R, "photos", "final", f["file"])
    bp = os.path.join(R, "build", "photos", sid + ".jpg")
    b = open(fp, "rb").read()
    im = Image.open(io.BytesIO(b)); im.load()
    row = {"id": sid, "file": "photos/final/" + f["file"], "title": f["title"], "artist": f["artist"], "license": f["license"], "licenseUrl": f.get("licenseUrl"),
           "page": f["page"], "originalFileUrl": f.get("originalFileUrl"), "downloadUrl": f.get("downloadUrl"), "downloadVariant": f.get("downloadVariant"),
           "downloadedAt": f.get("downloadedAt"), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "decodedSize": list(im.size), "format": im.format,
           "buildFile": "build/photos/" + sid + ".jpg", "buildExists": os.path.isfile(bp), "buildSha256": sha_file(bp) if os.path.isfile(bp) else None,
           "selectedMatches": bool(sel_map.get(sid) and sel_map[sid].get("sha256") == hashlib.sha256(b).hexdigest()),
           "visualReview": f.get("visualReview", ""), "checked": bool(f.get("checked")), "licenseUnconfirmed": bool(f.get("licenseUnconfirmed")),
           "sourceHtmlStripped": "<" not in (f.get("artist") or "")}
    all_ok = all_ok and row["buildExists"] and row["format"] == "JPEG" and row["decodedSize"][0] >= 400 and row["decodedSize"][1] >= 400 and row["selectedMatches"] and row["checked"] and row["sourceHtmlStripped"]
    if html:
        data_m = html.find("window.__ANHUI_DATA__ = ")
        end_m = html.find("</script>", data_m)
        embedded = html[data_m:end_m]
        if bp and os.path.isfile(bp):
            b64 = base64.b64encode(open(bp, "rb").read()).decode("ascii")
            row["inlineInHtml"] = ("data:image/jpeg;base64," + b64[:96]) in embedded and b64 in embedded
            all_ok = all_ok and row["inlineInHtml"]
    photos_out["items"].append(row)
photos_out["checks"] = {"count": len(final), "allOk": all_ok and len(final) == 20 and len(sid_list) == 20,
                        "licenseUnconfirmedStations": [x["id"] for x in photos_out["items"] if x["licenseUnconfirmed"]],
                        "note": "checked=true 仅表示画面/地点/元数据核验，不等于分发授权；licenseUnconfirmed=true 的站点须在页面显示授权未确认警示。"}
wj("photos.json", photos_out)
summary["checks"]["photos"] = bool(photos_out["checks"]["allOk"])

# ---------------- 事实 ----------------
fa = lj("research", "facts_audit.json")
wj("facts.json", {"generatedAt": now, "stationCount": fa["stationCount"], "checks": fa["checks"], "order": fa["order"],
                  "summary": [{"id": s["id"], "name": s["name"], "tier": s["tier"], "city": s["city"], "highlights": s["highlights"], "tips": s["tips"], "practicalMissing": s["practicalMissing"], "dynamicNotePresent": s["dynamicNotePresent"], "ok": s["ok"]} for s in fa["stations"]]})
summary["checks"]["facts"] = bool(fa["checks"].get("allStationsPass"))

# ---------------- HTML 内联与警示文本 ----------------
html_out = {"generatedAt": now, "file": "dist/anhui-3d-travel-map.html", "exists": os.path.isfile(html_path), "bytes": os.path.getsize(html_path) if os.path.isfile(html_path) else 0, "textChars": len(html), "sha256": sha_file(html_path) if os.path.isfile(html_path) else None}
if html:
    script_src = re.findall(r"<script[^>]+\bsrc\s*=\s*[\"']?([^\"'>\s]+)", html, re.I)
    link_href = re.findall(r"<link[^>]+\bhref\s*=\s*[\"']([^\"']+)", html, re.I)
    ext_src = re.findall(r"<(?:img|iframe|source|audio|video|embed|object)[^>]+\bsrc\s*=\s*[\"'](https?:[^\"']+)", html, re.I)
    css_url_ext = re.findall(r"url\(\s*[\"']?(https?:[^)\"']+)", html, re.I)
    css_import = re.findall(r"@import\s+(?:url\()?[\"']?(https?:[^)\"';]+)", html, re.I)
    data_img = len(re.findall(r"data:image/", html))
    data_jpeg_b64 = len(re.findall(r"data:image/jpeg;base64,", html))
    must_texts = {
        "credits_dynamic": "以官方当日公告为准",
        "license_warn": "授权未确认：公开再利用前须先获得权利人许可",
        "checked_note": "checked 仅表示画面、地点与元数据已核对，不等于商业或公开分发授权",
        "dyn_note": "门票、预约、开放时间、交通与最佳季节均为参考口径",
        "objkind": "代表点类型：",
        "credits_boundary_label": "边界：",
        "credits_boundary_value": "高德地图 DataV.GeoAtlas 安徽行政边界",
        "dem_label": "Mapzen Terrarium",
        "water_label": "OpenStreetMap 贡献者（ODbL）",
        "photo_license_note": "照片许可与授权警示"
    }
    html_out.update({
        "scriptSrcCount": len(script_src), "linkHrefCount": len(link_href),
        "externalSrcCount": len(ext_src), "cssExternalUrlCount": len(css_url_ext), "cssImportCount": len(css_import),
        "dataImageOccurrences": data_img, "dataJpegBase64Occurrences": data_jpeg_b64,
        "externalSrcSamples": (ext_src + css_url_ext + css_import)[:5],
        "mustTexts": {k: (v in html) for k, v in must_texts.items()},
        "stationNames": {s["id"]: (s["name"] in html) for s in stations},
        "httpsLinksInHtmlInfo": len(re.findall(r"href=\"https?://", html))
    })
wj("html.json", html_out)
html_ok = bool(html_out.get("exists") and html_out["scriptSrcCount"] == 0 and html_out["linkHrefCount"] == 0 and html_out["externalSrcCount"] == 0 and html_out["cssExternalUrlCount"] == 0 and html_out["cssImportCount"] == 0 and html_out["dataImageOccurrences"] >= 23 and html_out["dataJpegBase64Occurrences"] >= 22 and all(html_out["mustTexts"].values()) and all(html_out["stationNames"].values()))
summary["checks"]["html"] = html_ok

summary["pass"] = all(summary["checks"].values())
wj("summary.json", summary)
print(json.dumps(summary, ensure_ascii=False, indent=1))
