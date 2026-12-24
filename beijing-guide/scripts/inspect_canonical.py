# -*- coding: utf-8 -*-
import json,sys,collections
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R=Path(r"E:\3D地图\beijing-guide")
c=json.load(open(R/"data"/"geo"/"osm-canonical.json",encoding="utf-8"))
by=collections.defaultdict(list)
for f in c["features"]:
    by[f["properties"]["source_layer"]].append(f)
for k,v in by.items(): print(k,len(v))
pl=by["place"]
print("place classes",collections.Counter((f["properties"].get("class"),f["properties"].get("rank")) for f in pl))
city=[f for f in pl if f["properties"].get("class") in ("city","town","province","state","county","suburb")]
for f in city[:60]:
    g=f["geometry"]; print("  ",f["properties"].get("class"),f["properties"].get("rank"),f["properties"].get("name"),f["properties"].get("name_en"),g["coordinates"] if g["type"]=="Point" else g["type"])
print("--- peaks named top")
pk=[f for f in by["mountain_peak"] if f["properties"].get("name")]
print("named peaks",len(pk),"of",len(by["mountain_peak"]))
pk2=sorted(pk,key=lambda f:-(f["properties"].get("ele") or 0))
for f in pk2[:25]:
    p=f["properties"]; print("  ",p.get("name"),p.get("ele"),p.get("class"),f["geometry"]["coordinates"])
print("--- water named")
wn=[f for f in by["water"] if f["properties"].get("name")]
print("named water",len(wn))
for f in wn[:30]:
    p=f["properties"]; print("  ",p.get("name"),p.get("class"),f["geometry"]["type"],p.get("source_tile"))
print("--- water_name")
for f in by["water_name"]:
    p=f["properties"]; print("  ",p.get("name"),p.get("class"),f["geometry"]["type"],f["geometry"]["coordinates"][:1] if f["geometry"]["type"]=="Point" else str(f["geometry"]["coordinates"])[:90])
print("--- waterway classes",collections.Counter((f["properties"].get("class"), bool(f["properties"].get("name"))) for f in by["waterway"]))
for f in by["waterway"][:15]:
    p=f["properties"]; g=f["geometry"]; print("  ",p.get("class"),p.get("name"),g["type"],len(g["coordinates"]))
