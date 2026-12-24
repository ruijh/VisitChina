import json
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"data/osm-wgs84.json"
d=json.loads(p.read_text(encoding="utf-8"))
print("CITIES",[(x["name"],x["lng"],x["lat"]) for x in d["cities"] if any(q in x["name"] for q in ["呼和浩特","包头","乌兰浩特","赤峰","锡林浩特","巴彦浩特","满洲里","额尔古纳","阿拉善","多伦"])])
print("PEAKS",[(x["name"],x["lng"],x["lat"],x.get("ele")) for x in d["peaks"] if any(q in x["name"] for q in ["贺兰","乌兰哈达","火山","阿尔山","红山"])])
print("RIVERS",[(x["name"],sum(len(y) for y in x["lines"])) for x in d["rivers"]])
