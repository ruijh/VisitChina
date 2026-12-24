# -*- coding: utf-8 -*-
"""Yunnan-only stage 4 data build; reads only local project data and photos."""
import os,json,base64,collections,math,hashlib
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import Point,Polygon,LineString
from shapely.ops import unary_union,linemerge
from shapely.strtree import STRtree
from PIL import Image,ImageDraw
from scipy import ndimage
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/"data";BUILD=ROOT/"build";(BUILD/"photos").mkdir(parents=True,exist_ok=True)
geo=DATA/"geo"; getjson=lambda p:json.load(open(p,encoding="utf-8-sig")); osm=lambda n:getjson(geo/("osm_"+n+".json"))["features"]
BBOX={"lng0":97.20,"lng1":106.30,"lat0":21.10,"lat1":29.65};STEP=1/60;TW=2048;TH=1536;NW=1280;NH=960
CENTER_LAT=25.25;SCALE=18;RELIEF=11.0;KM_LNG=111.32*math.cos(math.radians(CENTER_LAT));KM_LAT=110.574
def proj(lng,lat,w,h):return((lng-BBOX["lng0"])/(BBOX["lng1"]-BBOX["lng0"])*w,(BBOX["lat1"]-lat)/(BBOX["lat1"]-BBOX["lat0"])*h)
def parts(g):return list(g.geoms) if hasattr(g,"geoms") else [g]
def rings(j):return [r for p in (j["coordinates"] if j["type"]=="MultiPolygon" else [j["coordinates"]]) for r in p]
def simple(ring,tol=0.0025):return [[round(float(x),5),round(float(y),5)] for x,y in shapely.geometry.LineString(ring).simplify(tol,preserve_topology=False).coords]
def drawpoly(d,g,w,h,fill,holes=0):
    d.polygon([proj(*c,w,h) for c in g.exterior.coords],fill=fill)
    for r in g.interiors:d.polygon([proj(*c,w,h) for c in r.coords],fill=holes)
outline=getjson(geo/"yunnan_outline_wgs84.json");full=getjson(geo/"yunnan_full_wgs84.json");pg=outline["features"][0]["geometry"];prov=shapely.geometry.shape(pg).buffer(0)
prefs=[{"name":f["properties"]["name"],"geom":f["geometry"]} for f in full["features"]];assert len(prefs)==16
print("province borders",len(prefs),flush=True)
# Complete real Terrarium decode, assert all 196 bytes before sampling.
meta=getjson(DATA/"dem"/"tiles.json");assert meta["tileCount"]==len(meta["tiles"])==196;mx=(meta["x1"]-meta["x0"]+1)*256;my=(meta["y1"]-meta["y0"]+1)*256;mosaic=np.zeros((my,mx),np.float32)
for t in meta["tiles"]:
    b=(DATA/"dem"/"tiles"/t["file"]).read_bytes();assert hashlib.sha256(b).hexdigest()==t["sha256"],t["file"]
    a=np.asarray(Image.open(DATA/"dem"/"tiles"/t["file"]).convert("RGB"),np.float32);assert a.shape==(256,256,3)
    iy=(t["y"]-meta["y0"])*256;ix=(t["x"]-meta["x0"])*256;mosaic[iy:iy+256,ix:ix+256]=a[...,0]*256+a[...,1]+a[...,2]/256-32768
n=2**meta["zoom"]
def px(lng):return (np.asarray(lng)+180)/360*n*256-meta["x0"]*256
def py(lat):
    r=np.radians(np.asarray(lat));return(1-np.log(np.tan(r)+1/np.cos(r))/np.pi)/2*n*256-meta["y0"]*256
def sample(lng,lat):return ndimage.map_coordinates(mosaic,np.array([np.repeat(py(lat)[:,None],len(px(lng)),1),np.repeat(px(lng)[None,:],len(py(lat)),0)]),order=1,mode="nearest")
lng=BBOX["lng0"]+(np.arange(TW)+0.5)*(BBOX["lng1"]-BBOX["lng0"])/TW;lat=BBOX["lat1"]-(np.arange(TH)+0.5)*(BBOX["lat1"]-BBOX["lat0"])/TH;dem=sample(lng,lat).astype(np.float32)
print("DEM decoded",len(meta["tiles"]),float(mosaic.min()),float(mosaic.max()),flush=True)
# Real OSM polygons. water class drives mask; other classes stay separate.
water={"lake":[],"river":[]}; unclassified=[]
for f in osm("water"):
    if f.get("geometry",{}).get("type") not in ("Polygon","MultiPolygon"):continue
    try:g=shapely.geometry.shape(f["geometry"]);g=g if g.is_valid else g.buffer(0)
    except Exception:continue
    cls=f["properties"].get("class")
    if cls in water:water[cls].append(g)
    else:unclassified.append(g)
def intersect_union(items):return shapely.union_all(items,grid_size=1e-6).intersection(prov.buffer(.003)).buffer(0) if items else shapely.GeometryCollection()
lakes=[p for p in parts(intersect_union(water["lake"])) if p.geom_type=="Polygon" and p.area*KM_LNG*KM_LAT>=.35]
riverparts=[p for p in parts(intersect_union(water["river"])) if p.geom_type=="Polygon" and p.area*KM_LNG*KM_LAT>=.025]
# All retained classes contribute to blue-water raster; the OSM class layer remains recorded in input stats.
polys=lakes+riverparts+[p for p in parts(intersect_union(unclassified)) if p.geom_type=="Polygon" and p.area*KM_LNG*KM_LAT>=2.5]
watermask=Image.new("L",(TW,TH),0);wd=ImageDraw.Draw(watermask)
for p in polys:drawpoly(wd,p,TW,TH,255)
wm=np.asarray(watermask)>0
id_img=Image.new("I",(TW,TH),0);idr=ImageDraw.Draw(id_img);levels=[0.]
for p in polys:
    drawpoly(idr,p,TW,TH,len(levels));ring=p.exterior;cnt=max(8,min(100,int(ring.length/.005)))
    samples=[ring.interpolate(i/cnt,normalized=True) for i in range(cnt)];lv=float(np.median(sample([x.x for x in samples],[x.y for x in samples])));levels.append(max(0,lv))
ids=np.asarray(id_img);inside=ids>0;dem[inside]=np.asarray(levels,np.float32)[ids[inside]]
blur=ndimage.gaussian_filter(dem,1.4);band=ndimage.binary_dilation(inside,iterations=3)&~ndimage.binary_erosion(inside,iterations=4);dem[band]=blur[band];dem=np.clip(dem,0,None)
gx=np.arange(BBOX["lng0"],BBOX["lng1"]+1e-9,STEP);gy=np.arange(BBOX["lat0"],BBOX["lat1"]+1e-9,STEP);grid=sample(gx,gy)
# Texture heights and normal derive from same calibrated relief.
hmax=6621.;yy,xx=np.mgrid[0:TH,0:TW];dx=(gx.size-1)/(TW-1)*(BBOX["lng1"]-BBOX["lng0"]);dy=(gy.size-1)/(TH-1)*(BBOX["lat1"]-BBOX["lat0"]);elev=dem*(RELIEF/hmax);dzdy,dzdx=np.gradient(elev,(BBOX["lat1"]-BBOX["lat0"])*SCALE/TH,(BBOX["lng1"]-BBOX["lng0"])*SCALE*math.cos(math.radians(CENTER_LAT))/TW)
nx=-dzdx;ny=np.ones_like(dem);nz=-dzdy;norm=np.sqrt(nx*nx+ny*ny+nz*nz);shade=np.clip(((-nx/norm)*-.48+ny/norm*.7+(-nz/norm)*.38),0,1);terr=np.zeros((TH,TW,3),np.uint8);tones=np.array([[93,118,100],[102,128,106],[128,139,113],[158,150,116],[186,175,142],[211,202,177]])
idx=np.clip((dem/hmax*5.99).astype(int),0,5);terr[:]=tones[idx];Image.fromarray(terr).save(BUILD/"terrain.jpg",quality=87,optimize=True)
normal=np.zeros((TH,TW,3),np.uint8);normal[...,0]=((nx/norm*.5+.5)*255).astype(np.uint8);normal[...,1]=((nz/norm*.5+.5)*255).astype(np.uint8);normal[...,2]=np.clip((shade-.6)/.4*255,0,255);Image.fromarray(normal).resize((NW,NH),Image.Resampling.LANCZOS).save(BUILD/"normal.jpg",quality=84,optimize=True)
pmask=Image.new("L",(TW,TH),0);pd=ImageDraw.Draw(pmask)
for p in parts(prov):
    if p.geom_type=="Polygon":drawpoly(pd,p,TW,TH,255)
mask=np.zeros((TH,TW,3),np.uint8);mask[...,0]=np.asarray(pmask);mask[...,1]=np.asarray(watermask);Image.fromarray(mask).save(BUILD/"mask.png",optimize=True)
# OSM linework; park points appear as real labels without fabricating polygons.
lines=collections.defaultdict(list)
for f in osm("waterway"):
    if not f.get("properties",{}).get("name"):continue
    for r in f.get("rings",[]):lines[f["properties"]["name"]].append(LineString(r))
rivers=[]
for name,items in lines.items():
    try:g=linemerge(unary_union(items)).intersection(prov.buffer(.004))
    except Exception:continue
    segs=[x for x in parts(g) if x.geom_type=="LineString" and x.length*KM_LAT>2]
    length=sum(x.length for x in segs)*KM_LAT
    if length>=12:rivers.append({"name":name,"lines":[[[round(x,5),round(y,5)] for x,y in x.simplify(.001).coords] for x in segs],"len":round(length),"tier":1 if name in ("金沙江","澜沧江") else 2 if name in ("怒江","南盘江","元江","大盈江") else 3})
rivers.sort(key=lambda x:-x["len"]);rivers=rivers[:180]
# Lakes and peaks come only from OSM feature fields.
lakename=collections.defaultdict(collections.Counter);tree=STRtree(lakes)
for f in osm("water_name"):
    name=f.get("properties",{}).get("name");r=f.get("geometry",{}).get("coordinates")
    if not name or not r:continue
    pt=shapely.geometry.shape(f["geometry"]).representative_point()
    for i in tree.query(pt.buffer(.002),predicate="intersects"):lakename[int(i)][name]+=1
lout=[];seen=set()
for i,p in enumerate(lakes):
    if not lakename[i]:continue
    name=lakename[i].most_common(1)[0][0];c=p.representative_point()
    if name not in seen and p.area*KM_LNG*KM_LAT>=1:seen.add(name);lout.append({"name":name,"lng":round(c.x,5),"lat":round(c.y,5),"area":round(p.area*KM_LNG*KM_LAT)})
for f in osm("water_name"):
    name=f.get("properties",{}).get("name");r=f.get("geometry",{}).get("coordinates")
    if not name or not r or name in seen:continue
    c=shapely.geometry.shape(f["geometry"]).representative_point();seen.add(name);lout.append({"name":name,"lng":round(c.x,5),"lat":round(c.y,5),"area":0})
peaks=[]
for f in osm("mountain_peak"):
    if f.get("geometry",{}).get("type")!="Point":continue
    p=f["properties"];r=f["geometry"]["coordinates"]
    try:ele=float(p.get("ele"))
    except (TypeError,ValueError):continue
    if ele<900 or not p.get("name") or not prov.contains(Point(*r)):continue
    if all(math.hypot((r[0]-x["lng"])*KM_LNG,(r[1]-x["lat"])*KM_LAT)>18 for x in peaks):peaks.append({"name":p["name"],"lng":round(r[0],5),"lat":round(r[1],5),"ele":round(ele)})
peaks=peaks[:26]
# Cities: match existing stage-1 province prefecture seat names; no coordinate hand-entered.
place=collections.defaultdict(list)
for f in osm("place"):
    p=f.get("properties",{});r=f.get("geometry")
    if p.get("name") and f.get("geometry",{}).get("type")=="Point":place[p["name"]].append((p.get("class"),f["geometry"]["coordinates"]))
seats=["昆明市","曲靖市","玉溪市","保山市","昭通市","丽江市","普洱市","临沧市","大理市","楚雄市","蒙自市","文山市","景洪市","芒市","泸水市","香格里拉市"]
cities=[];missing=[]
for name in seats:
    rows=place.get(name,[])
    if not rows:rows=[x for k,v in place.items() for x in v if k.startswith(name[:2])]
    if rows:x=rows[0];cities.append({"name":name,"lng":round(x[1][0],5),"lat":round(x[1][1],5),"level":1})
    else:missing.append(name)
if missing:print("missing optional city labels",missing,flush=True)
parkpoints=[]
for f in osm("park"):
    if not f.get("properties",{}).get("name"):continue
    r=list(shapely.geometry.shape(f["geometry"]).representative_point().coords)[0]
    if prov.contains(Point(*r)) and len(parkpoints)<30:parkpoints.append({"name":f["properties"]["name"],"lng":r[0],"lat":r[1],"category":"自然保护地/公园","sourceLayer":"park"})
stations=[];source=getjson(DATA/"attractions.json")
for i,s in enumerate(source["stations"]):
    raw=dict(s["photo"]);file=ROOT/raw["file"];ph=file.read_bytes();assert hashlib.sha256(ph).hexdigest()==raw["sha256"]
    with Image.open(file) as im:im.load();assert im.format=="JPEG" and min(im.size)>=400
    p={"src":"","file":"photos/"+s["id"]+".jpg","title":s["name"],"artist":raw["author"],"license":raw["license"],"licenseUrl":raw["licenseUrl"],"page":raw["sourcePage"],"sha256":raw["sha256"],"width":raw["width"],"height":raw["height"],"caption":raw["caption"],"checked":raw["checked"],"usageConfirmed":raw["usageConfirmed"],"checkedScope":raw["checkedScope"],"licenseUnconfirmed":not raw["usageConfirmed"],"licenseWarning":raw.get("licenseWarning"),"licenseNote":raw.get("licenseNote")}
    assert raw["checked"] and raw["usageConfirmed"] and raw["checkedScope"]
    highlights=[h["title"]+"："+h["detail"] for h in s["highlights"]];assert len(highlights)>=5;assert len(s["tips"])>=3;assert all(s["practical"].get(k) for k in ("ticket","booking","hours","transport","bestSeason","duration"))
    a={"id":s["id"],"name":s["name"],"city":s["prefecture"],"county":s["county"],"lat":s["lat"],"lng":s["lon"],"tier":"S" if i<8 else "A" if i<15 else "B","level":"云南旅行导览 · "+s["objectKindGroup"],"summary":s["summary"],"highlights":highlights,"tips":s["tips"],"practical":s["practical"],"objectKind":s["objectKind"],"coordSource":s["coordSource"],"coordNotes":s["precisionNote"],"entranceNote":s["entranceNote"],"exactEntrance":s["exactEntrance"],"booking":s["practical"]["booking"],"sources":[x["url"] for x in s["sources"]],"sourceRecords":s["sources"],"photo":p}
    stations.append(a)
assert len(stations)==20;order=[x["id"] for x in stations];assert len(set(order))==20
for a in stations:
    a["photo"]["file"]="photos/final/"+a["id"]+".jpg"
credits={"boundary":"云南WGS84行政边界：DataV.GeoAtlas 530000及16地市，原始GCJ-02转换证据保存于本目录data/geo","dem":"Mapzen Terrarium/AWS Open Data z9，共196瓦片，高程由Terrarium RGB解码；起伏夸张示意","water":"© OpenStreetMap contributors，ODbL；OpenFreeMap planet 20261220_080001_pt z10 六层裁剪","photo":"20张Wikimedia Commons真实JPEG；作者/来源/许可与checkedScope见单站标注","osmInputStats":{k:len(osm(k)) for k in ("place","water","waterway","water_name","mountain_peak","park")},"cityLabelMissing":missing}
out={"provinceId":"yunnan","bbox":BBOX,"relief":RELIEF,"grid":{"nx":len(gx),"ny":len(gy),"step":STEP,"lng0":BBOX["lng0"],"lat0":BBOX["lat0"],"hmax":hmax,"heights":base64.b64encode(np.clip(grid,0,65535).astype(np.int16).tobytes()).decode()},"province":[simple(r) for r in rings(pg)],"prefectures":[{"name":p["name"],"rings":[simple(r) for r in rings(p["geom"])]} for p in prefs],"rivers":rivers,"riverLabels":[],"lakes":lout,"peaks":peaks,"cities":cities,"attractions":stations,"order":order,"tiers":{"S":{"label":"山川诗篇","color":"#ffc566","desc":"自然与经典地标"},"A":{"label":"古城烟火","color":"#55dec4","desc":"人文与城镇游访"},"B":{"label":"秘境慢行","color":"#bea1ff","desc":"深度地貌探索"}},"credits":credits,"parkFeatures":parkpoints}
json.dump(out,open(BUILD/"data.json","w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
print(json.dumps({"demTiles":196,"prefectures":len