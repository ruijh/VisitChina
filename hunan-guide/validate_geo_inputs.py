# -*- coding: utf-8 -*-
"""Validate Hunan-only geographic inputs; never reads another project."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GEO = ROOT / "data" / "geo"
DEM = ROOT / "data" / "dem"
LAYERS = ("place", "water", "waterway", "water_name", "mountain_peak", "park")


def load(name):
    with (GEO / name).open(encoding="utf-8") as stream:
        return json.load(stream)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--osm-only", action="store_true")
    args = parser.parse_args()
    answers = {"province": "湖南省", "layers": {}, "waterChecks": {}, "cityChecks": {}, "mountainChecks": {}}
    if not args.osm_only:
        full = load("hunan_full.json")
        outline = load("hunan_outline.json")
        assert len(full["features"]) == 14
        assert len(outline["features"]) == 1
        assert outline["features"][0]["properties"]["adcode"] == 430000
        answers["cities"] = [f["properties"]["name"] for f in full["features"]]
        meta = json.loads((DEM / "tiles.json").read_text(encoding="utf-8"))
        positions = {(t["x"], t["y"]) for t in meta["tiles"]}
        expected = {(x, y) for x in range(meta["x0"], meta["x1"] + 1) for y in range(meta["y0"], meta["y1"] + 1)}
        assert positions == expected
        for tile in meta["tiles"]:
            path = DEM / tile["file"]
            assert path.is_file() and path.stat().st_size == tile["bytes"], tile["file"]
        answers["dem"] = {k: meta[k] for k in ("zoom", "x0", "x1", "y0", "y1", "bbox" )}
        answers["dem"]["tileCount"] = len(expected)
        answers["dem"]["pixelGrid"] = [(meta["x1"] - meta["x0"] + 1) * 256, (meta["y1"] - meta["y0"] + 1) * 256]
        answers["dem"]["tileBytes"] = sum(tile["bytes"] for tile in meta["tiles"])
    docs = {}
    for layer in LAYERS:
        doc = load("osm_" + layer + ".json")
        features = doc["features"]
        assert features and doc["zoom"] == 10
        assert all(f.get("type") in (1, 2, 3) and f["rings"] and isinstance(f["props"], dict) for f in features)
        assert all(len(pt) == 2 for f in features for ring in f["rings"] for pt in ring)
        assert all(len(ring) == 1 for f in features if f["type"] == 1 for ring in f["rings"]), layer
        if layer == "water":
            assert all(f["type"] == 3 and len(ring) >= 4 and ring[0] == ring[-1] for f in features for ring in f["rings"]), layer
        if layer == "waterway":
            assert all(f["type"] == 2 and all(len(ring) >= 2 for ring in f["rings"]) for f in features), layer
        docs[layer] = features
        answers["layers"][layer] = {"features": len(features), "types": sorted({f["type"] for f in features})}
    for layer in ("waterway", "water_name"):
        for wanted in ("长江", "湘江", "資江", "资江", "沅江", "澧水", "洞庭湖", "东洞庭湖", "南洞庭湖", "西洞庭湖"):
            hits = [f for f in docs[layer] if wanted in f["props"].get("name", "")]
            if hits:
                answers["waterChecks"][layer + ":" + wanted] = {"count": len(hits), "names": sorted({f["props"]["name"] for f in hits}), "samples": [f["rings"][0][:2] for f in hits[:2]]}
    cities = list(answers.get("cities", ("长沙市", "株洲市", "湘潭市", "衡阳市", "邵阳市", "岳阳市", "常德市", "张家界市", "益阳市", "郴州市", "永州市", "怀化市", "娄底市", "湘西土家族苗族自治州"))) + ["吉首市"]
    for city in cities:
        hits = [f for f in docs["place"] if f["props"].get("name") == city and f["props"].get("class") in ("city", "town")]
        answers["cityChecks"][city] = {"count": len(hits), "samples": [f["rings"][0][0] for f in hits[:4]]}
    peaks = docs["mountain_peak"]
    for wanted in ("祝融", "衡山", "天门", "天子", "崀山", "壶瓶", "酃峰", "韭菜岭", "苏宝顶", "莽山", "大围山", "岳麓"):
        hits = [f for f in peaks if wanted in f["props"].get("name", "")]
        if hits:
            answers["mountainChecks"][wanted] = [{"name": f["props"].get("name"), "ele": f["props"].get("ele"), "point": f["rings"][0][0]} for f in hits[:6]]
    answers["topNamedPeaks"] = [{"name": f["props"]["name"], "ele": f["props"]["ele"], "point": f["rings"][0][0]} for f in sorted((f for f in peaks if f["props"].get("name") and isinstance(f["props"].get("ele"), (int, float))), key=lambda f: -f["props"]["ele"])[:20]]
    answers["ziWaterNames"] = sorted({f["props"]["name"] for f in docs["waterway"] if f["props"].get("name") and ("资" in f["props"]["name"] or "資" in f["props"]["name"])})
    problems = []
    for name in ("湘江", "沅江", "澧水", "长江"):
        if not answers["waterChecks"].get("waterway:" + name, {}).get("count"):
            problems.append("missing waterway " + name)
    if not answers["ziWaterNames"]:
        problems.append("missing Zijiang")
    if not any("洞庭" in key for key in answers["waterChecks"]):
        problems.append("missing Dongting label")
    # Xiangxi prefecture uses its seat Jishou as the normal OSM city point.
    if answers["cityChecks"].get("吉首市", {}).get("count"):
        answers["cityChecks"]["湘西土家族苗族自治州"]["seat"] = "吉首市"
        answers["cityChecks"]["湘西土家族苗族自治州"]["count"] = answers["cityChecks"]["吉首市"]["count"]
        answers["cityChecks"]["湘西土家族苗族自治州"]["samples"] = answers["cityChecks"]["吉首市"]["samples"]
    missing_cities = [name for name, row in answers["cityChecks"].items() if not row["count"]]
    if missing_cities:
        problems.append("missing exact place city/town: " + ", ".join(missing_cities))
    answers["problems"] = problems
    print(json.dumps(answers, ensure_ascii=False, indent=2))
    if problems:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
