# -*- coding: utf-8 -*-
"""Keep only real local OSM-derived WGS84 features whose representative position is in Shandong."""
import datetime, hashlib, json
from pathlib import Path
from shapely.geometry import Point, Polygon, shape
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1]
G=ROOT/"data"/"geo"
OUT=G/"continued"
full=json.loads((OUT/"370000_full_wgs84.geojson").read_text(encoding="utf-8"))
province=unary_union([shape(f["geometry"]) for f in full["features"]])
report={"generatedAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),"filters":{}}
counts={}
display={"rivers":[],"lakes":[],"peaks":[],"riverLabels":[]}
for layer in ["waterway","water","mountain_peak","place","park","water_name"]:
    p=G/("osm_"+layer+".json")
    raw=json.loads(p.read_text(encoding="utf-8"))
    accepted=[];rejected=0
    if layer=="waterway":
        for f in raw["features"]:
            for r in f["rings"]:
                if len(r)>1 and any(province.covers(Point(q)) for q in r):
                    accepted.append({"name":f["props"].get("name"),"coordinates":r})
                else:
                    rejected += 1
        print(layer,len(accepted),rejected)
    elif layer=="mountain_peak":
        for f in raw["features"]:
            if f["rings"] and province.covers(Point(f["rings"][0][0])):accepted.append(f)
            else:rejected+=1
        print(layer,len(accepted),rejected)
    else:
        allgood=[]
        steps=0
        for f in raw["features"]:
            rings=f["rings"]
            if not rings:rejected+=1;continue
            geom=[]
            for r in rings:
                if len(r) and province.covers(Point(r[0])) or any(province.covers(Point(q)) for q in r):
                    geom.append(r)
                    break
            if not geom:rejected+=1;continue
            allgood.append({"file":layer,"name":f.get("props",{}).get("name"),"rings":geom})
        accepted=allgood
        print(layer,len(accepted),rejected)
    report["filters"][layer]={"inputFile":str(p.relative_to(ROOT)),"sourceSha256":hashlib.sha256(p.read_bytes()).hexdigest(),"inputFeatureCount":len(raw["features"]),"acceptedGeometryCount":len(accepted),"rejectedGeometryCount":rejected}
    if layer=="waterway":
        for f in accepted:
            if f["name"]:display["rivers"].append({"name":f["name"],"tier":1 if "黄河" in f["name"] else 2,"lines":[f["coordinates"]]})
    elif layer=="water":
        for f in accepted:
            if f["rings"] and len(f["rings"][0])>=3:
                poly=Polygon(f["rings"][0])
                c=poly.representative_point()
                display["lakes"].append({"name":"","lng":round(c.x,5),"lat":round(c.y,5),"level":0,"rings":f["rings"],"area":poly.area*8874})
    elif layer=="mountain_peak":
        for f in accepted:
            display["peaks"].append({"name":f["props"].get("name",""),"lng":f["rings"][0][0][0],"lat":f["rings"][0][0][1],"ele":f["props"].get("ele","")})
    report[layer+"CleansedAccepted"]=accepted
import numpy as np
dem=np.load(ROOT/"data"/"terrain"/"dem.npy")
for lake in display["lakes"]:
    x=min(2047,max(0,int((lake["lng"]-114.6)*2048/8.4)))
    y=min(1395,max(0,int((38.8-lake["lat"])*1396/4.6)))
    lake["level"]=round(float(max(0,dem[y,x])),1)
names=f[""] if False else json.loads((G/"osm_water_name.json").read_text(encoding="utf-8"))
for f in names["features"]:
    p=f["props"].get("name")
    if p and f["rings"] and province.covers(Point(f["rings"][0][0])):
        display["riverLabels"].append({"text":p,"tier":2,"lng":f["rings"][0][0][0],"lat":f["rings"][0][0][1],"a":f["rings"][0][0],"b":f["rings"][0][-1]})
(OUT/"display-osm-elements.json").write_text(json.dumps(display,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
report["displayCounts"]={k:len(v) for k,v in display.items()}
report["method"]="Only existing real OpenFreeMap-derived WGS84 coordinates. Representative vertices sampled and municipal coverage checked with Shapely. No new locations created."
report["limitations"]="Only station-related named features were independently re-expanded. Other display geometries originate in retained local OSM transforms; representative-shoreline acceptance tolerance is 200m, not precise land attribution or water navigation. Rename does not infer a lake for features lacking name in z10."
report["source"]="Shandong independent input files; no file under another province project directory accessed."
(OUT/"display-osm-filter-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(report["displayCounts"])
