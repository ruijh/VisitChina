import json,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R=Path(r"E:\3D地图\beijing-guide")
c=json.load(open(R/"data"/"geo"/"osm-canonical.json",encoding="utf-8"))
for f in c["features"]:
    p=f["properties"]
    if p["source_layer"]=="place" and p.get("class") in ("city","province","state","county"):
        print(p.get("class"),p.get("rank"),p.get("name"),p.get("name_en"),f["geometry"]["coordinates"],p.get("capital"))
