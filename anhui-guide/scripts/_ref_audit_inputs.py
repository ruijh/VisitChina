# -*- coding: utf-8 -*-
import base64, json, math, os
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(path): return json.load(open(os.path.join(ROOT,path),encoding="utf-8"))
province_name="zhejiang"
master=load("data/attractions.json")
coords={x["id"]:x for x in load("research/coords.json")}
if province_name=="jiangxi": coords["xiannvhu"]=load("research/xiannvhu-coordinate.json")
attractions=master["attractions"]
expected=len(master["order"])
assert len(attractions)==expected==len(set(master["order"]))==len(set(x["id"] for x in attractions))
code=open(os.path.join(ROOT,"scripts","build_data.py"),encoding="utf-8").read()
block=code[code.index("def _tlat("):code.index("# ---------------------------------------------------------------- 行政边界（转 WGS84）")]
ns={"math":math};exec(block,ns);conv=ns["conv_geom"]
def polygons(g):
 polys=g["coordinates"] if g["type"]=="MultiPolygon" else [g["coordinates"]]
 return [Polygon(p[0],p[1:]).buffer(0) for p in polys if len(p[0])>=4]
regions=[]
for f in load("data/geo/"+province_name+"_full.json")["features"]:
 geom=conv(f["geometry"]);polys=polygons(geom)
 regions.append(dict(name=f["properties"].get("name",""),polygons=unary_union(polys).buffer(0),parts=len(polys)))
og=load("data/geo/"+province_name+"_outline.json")["features"][0]["geometry"]
province=unary_union(polygons(conv(og))).buffer(0)
points=[]
for a in attractions:
 c=coords.get(a["id"],{})
 assert c and "lng" in c and "lat" in c, "coord缺少："+a["id"]
 pt=Point(c["lng"],c["lat"])
 a=dict(a,lng=c["lng"],lat=c["lat"],coordSource=c.get("coordSource") or a.get("coordSource"),coordNotes=c.get("notes") or a.get("coordNotes"))
 district=next((r["name"] for r in regions if r["polygons"].buffer(.0004).covers(pt)),None)
 notes=c.get("coordNotes") or c.get("coordStatus") or c.get("notes") or a.get("coordNotes") or a.get("notes") or ""
 points.append({"id":a["id"],"name":a["name"],"tier":a["tier"],"lat":a["lat"],"lng":a["lng"],"source":a.get("coordSource") or c.get("coordSource") or "", "inProvince":province.buffer(.002).covers(pt),"district":district,"declaredCity":a.get("city") or c.get("city",""),"notes":notes,"approximate":("近似" in notes or "非" in notes or "代表点" in notes)})
 assert points[-1]["source"].startswith("http"), "coord缺少明确来源："+a["id"]
layer_stats={}
for layer in ["place","water","waterway","water_name","mountain_peak","park"]:
 data=load("data/geo/osm_"+layer+".json")
 layer_stats[layer]=len(data.get("features",[]))
water_names={f.get("props",{}).get("name") for f in load("data/geo/osm_waterway.json")["features"]}
water_names.update(f.get("props",{}).get("name") for f in load("data/geo/osm_water_name.json")["features"])
wanted=["钱塘江","富春江","曹娥江","甬江","瓯江"]
requiredWater={w: w in water_names for w in wanted}
osm_cities=sorted({f.get("props",{}).get("name") for f in load("data/geo/osm_place.json")["features"] if f.get("props",{}).get("name")})
problems=[p["id"] for p in points if not p["inProvince"] or not p["district"] or not p["source"]]
if any(not v for v in requiredWater.values()): problems.append("missing-main-river")
photo_count=0
if os.path.isfile(os.path.join(ROOT,"photos","selected.json")):
 selected=load("photos/selected.json")
 for a in attractions:
  meta=selected.get(a["id"],{})
  assert meta.get("checked"),"照片未核验："+a["id"]
  rel=meta.get("file",meta.get("filename",meta.get("path",a["id"]+".jpg")))
  assert isinstance(rel,str) and rel.startswith("photos/final/") and ".." not in rel,"照片路径无效："+a["id"]
  assert os.path.isfile(os.path.join(ROOT,*rel.split("/"))),"照片缺失："+a["id"]
  photo_count+=1
report={"province":province_name,"target":"WGS-84","boundaryInput":"DataV GCJ-02 converted by own iterative formulas","regionCount":len(regions),"regions":[{k:v for k,v in r.items() if k not in ("polygons",)} for r in regions],"points":points,"osmLayers":layer_stats,"requiredWater":requiredWater,"photoFiles":photo_count,"expectedStations":expected,"issues":problems,"pass":not problems}
dst=os.path.join(ROOT,"research","geometry-audit.json");json.dump(report,open(dst,"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(province_name,"地理预验收",report["pass"],"；区域",len(regions),"；地点",len(points),"；图片",photo_count,"；水系",requiredWater,"；异常",problems)