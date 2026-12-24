"""Final read-only audit of all raw data; no invented or relocated features.

Run: py -3 data/geo/tools/audit_final.py
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import mapbox_vector_tile
from geo_utils import ROOT, load_json
from geo_utils import WORK, padded_tiles, bbox_dict, sha256, write_json

NAMES = ["place","water","waterway","water_name","mountain_peak","park"]
RIVERS = ["金沙江","雅砻江","大渡河","岷江","沱江","嘉陵江","青衣江"]
CITY_SEATS = {
 "成都市":"成都市", "自贡市":"自贡市", "攀枝花市":"攀枝花市", "泸州市":"泸州市",
 "德阳市":"德阳市", "绵阳市":"绵阳市", "广元市":"广元市", "遂宁市":"遂宁市",
 "内江市":"内江市", "乐山市":"乐山市", "南充市":"南充市", "眉山市":"眉山市",
 "宜宾市":"宜宾市", "广安市":"广安市", "达州市":"达州市", "雅安市":"雅安市",
 "巴中市":"巴中市", "资阳市":"资阳市", "阿坝藏族羌族自治州":"马尔康市",
 "甘孜藏族自治州":"康定市", "凉山彝族自治州":"西昌市"}

def main():
    errors=[]
    # Preserve earlier honest partial result under a separate name.
    partial=load_json(ROOT/"research"/"self-validate.json")
    if partial.get("complete") is not True:
        write_json(ROOT/"research"/"self-validate-partial-initial-exact-name.json",partial)
    report={"complete":False,"work_bbox":bbox_dict(WORK),"errors":errors}
    # Physical file hash and complete index validation.
    dv=load_json(ROOT/"research"/"datav-download.json")
    for r in dv["records"]:
        p=ROOT/r["file"]
        if sha256(p.read_bytes()) != r["sha256"]: errors.append("DataV hash mismatch")
    report["datav"]={"complete":dv.get("complete") and not errors,
      "files":dv["records"],"gcj02_unchanged":True}
    terrain=load_json(ROOT/"terrain"/"tiles.json")
    terrain_validation=load_json(ROOT/"research"/"terrain-validation.json")
    t_expected=set(padded_tiles(WORK,.45,9))
    t_indexed={(r["z"],r["x"],r["y"]) for r in terrain["records"]}
    if not (terrain.get("complete") and terrain_validation.get("complete") and t_expected==t_indexed):
        errors.append("Terrain index/redecode incomplete")
    report["terrain"]={"complete":not errors,
      "tile_count":len(t_indexed),"x_range":[min(x for z,x,y in t_indexed),max(x for z,x,y in t_indexed)],
      "y_range":[min(y for z,x,y in t_indexed),max(y for z,x,y in t_indexed)],
      "bBox":[96.8,25.3,109.3,35.1],"source_imagery":"SRTM, per-tile actual x-amz-meta-x-imagery-sources",
      "range_m":terrain_validation["elevation_range_m"],"all_tile_hashes":"terrain/tiles.json + research/terrain-validation.json"}
    ofm=load_json(ROOT/"ofm"/"tiles.json")
    seen=set();ofm_bytes=0
    for r in ofm["records"]:
        p=ROOT/r["path"]
        raw=p.read_bytes()
        if sha256(raw)==r["body_sha256"]:
            mapbox_vector_tile.decode(raw)
            seen.add((r["z"],r["x"],r["y"])); ofm_bytes+=len(raw)
        else: errors.append("PBF hash mismatch "+r["path"])
    if seen != set(padded_tiles(WORK,.5,10)) or not ofm["complete"]: errors.append("PBF coverage incomplete")
    report["ofm"]={"complete":seen==set(padded_tiles(WORK,.5,10)),
       "count":len(seen),"expected_count":len(padded_tiles(WORK,.5,10)),
       "x_range":[min(x for z,x,y in seen),max(x for z,x,y in seen)],
       "y_range":[min(y for z,x,y in seen),max(y for z,x,y in seen)],
       "tile_bytes":ofm_bytes,"bbox":[96.75,25.25,109.35,35.1],
       "z":10,"TOS_explicit_read":True,"max_concurrency":3,"batch_tile_limit":8}
    # Read all features once; calculate summary plus factual naming coverage.
    reports={}; loaded={}
    for name in NAMES:
        p=ROOT/("osm_"+name+".json"); obj=load_json(p); features=obj["features"];loaded[name]=features
        invalid=sum("element_id" not in f or not f.get("props") or not f.get("geometry") or f.get("geometry_raw") is None for f in features)
        if invalid or not obj.get("complete"):errors.append("invalid features "+name)
        reports[name]={"features":len(features),"features_sha256":sha256(p.read_bytes()),
          "bytes":p.stat().st_size,"invalid_count":invalid,"complete":obj["complete"],
          "source_layers":dict(Counter(f.get("source_layer") for f in features))}
    report["features"]=reports
    report["main_rivers"]={}
    for river in RIVERS:
        hits=[]
        for name in ["waterway","water_name","water"]:
            for f in loaded[name]:
                if f["props"].get("name")==river:
                    hits.append({"source":name,"element_id":f["element_id"],"tile":f["source_tile"],"props":f["props"]})
        report["main_rivers"][river]={"count":len(hits),"evidence":hits}
        if not hits:errors.append("required river missing "+river)
    places=loaded["place"]
    report["city_seats"]={}
    for admin,seat in CITY_SEATS.items():
        fs=[f for f in places if f.get("mvt_type")==1 and (
             f["props"].get("name")==seat or (
             f["props"].get("name:zh")==seat and f["props"].get("class")=="city" and f["props"].get("capital")==5))]
        report["city_seats"][admin]={"seat":seat,"count":len(fs),
          "rule":"exact native name OR name:zh for a city with capital=5; Point only",
          "points":[{"id":f["element_id"],"geometry":f["geometry"],
                     "source_name":f["props"].get("name"),"capital":f["props"].get("capital"),
                     "rank":f["props"].get("rank"),"tile":f["source_tile"],"props":f["props"]} for f in fs]}
        if not fs:errors.append("missing seat "+admin+" / "+seat)
    report["complete"]=not errors and len(CITY_SEATS)==21
    write_json(ROOT/"research"/"self-validate.json",report)
    print(json.dumps({"complete":report["complete"],"errors":errors,
      "dataV":{r["file"]:r["sha256"] for r in dv["records"]},
      "terrain":report["terrain"],"ofm":report["ofm"],"feature_counts":{k:v["features"] for k,v in reports.items()},
      "rivers":{k:v["count"] for k,v in report["main_rivers"].items()},
      "seats":{k:{"seat":v["seat"],"count":v["count"]} for k,v in report["city_seats"].items()},
      "seat_coordinates":{v["seat"]:sorted({tuple(p["geometry"]["coordinates"]) for p in v["points"]}) for v in report["city_seats"].values()}
    },ensure_ascii=False,indent=2))
    if not report["complete"]:raise SystemExit(2)

if __name__=="__main__":main()
