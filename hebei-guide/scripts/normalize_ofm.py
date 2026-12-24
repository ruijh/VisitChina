import json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1];n=1024
agg={k:[] for k in ["water","waterway","water_name","place","mountain_peak","poi"]}
import mapbox_vector_tile
for t in json.loads((root/"data/ofm/tiles.json").read_text("utf8"))["tiles"]:
 raw=(root/"data/ofm"/t["file"]).read_bytes()
 if raw[:2]==b"\x1f\x8b":import gzip;raw=gzip.decompress(raw)
 for k,layer in mapbox_vector_tile.decode(raw).items():
  if k not in agg:continue
  ex=layer["extent"];zzz=2**t["z"]
  def c(p):
   lon=(t["x"]+p[0]/ex)/zzz*360-180
   lat=math.degrees(2*math.atan(math.exp(math.pi-2*math.pi*(t["y"]+p[1]/ex)/zzz))-math.pi/2)
   return [round(lon,7),round(lat,7)]
  for f in layer["features"]:
   g=f["geometry"];tt=g["type"];cc=g["coordinates"]
   if tt=="Point":rings=[c(cc)];qt=1
   elif tt in ("LineString","MultiPoint"):rings=[c(q) for q in cc];qt=2
   elif tt in ("Polygon","MultiLineString"):rings=[[c(q) for q in rr] for rr in cc];qt=3 if tt=="Polygon" else 2
   elif tt=="MultiPolygon":rings=[[[c(q) for q in rr] for rr in pp] for pp in cc];qt=3
   else:continue
   agg[k].append({"type":qt,"rings":rings,"props":f["properties"],"geometry":g})
for k,v in agg.items():
 (root/"data/geo").mkdir(exist_ok=True)
 (root/"data/geo"/("osm_map_"+k+".json")).write_text(json.dumps({"source":"OpenFreeMap 20261220_080001_pt © OpenStreetMap contributors, ODbL","features":v},ensure_ascii=False,separators=(",",":")),"utf8");print(k,len(v))
print("COMPLETE: bytes are all actually decoded above")
