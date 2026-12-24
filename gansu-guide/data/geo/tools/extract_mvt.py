# -*- coding: utf-8 -*-
"""Decode each local OSM MVT preserving actual properties and uint32 commands."""
import gzip, math, json
from collections import Counter
from geo_utils import ROOT, load_json, write_json, sha256, own

def varint(buf,pos):
    value=shift=0
    while True:
        if pos>=len(buf) or shift>63: raise ValueError("invalid varint")
        b=buf[pos]; pos+=1; value |= (b & 127) << shift
        if b<128: return value,pos
        shift+=7

def fields(buf):
    pos=0
    while pos<len(buf):
        key,pos=varint(buf,pos); keynum=key>>3; wire=key&7
        if wire==0: value,pos=varint(buf,pos)
        elif wire==1: value=buf[pos:pos+8];pos+=8
        elif wire==2:
            size,pos=varint(buf,pos); value=buf[pos:pos+size];pos+=size
        elif wire==5: value=buf[pos:pos+4];pos+=4
        else: raise ValueError("unsupported wire %s"%wire)
        if pos>len(buf): raise ValueError("truncated protobuf field")
        yield keynum,value

def packed_uint32(data):
    result=[];pos=0
    while pos<len(data):
        value,pos=varint(data,pos);result.append(value)
    return result

def geometry_uint32(buf):
    out=[]
    for key,data in fields(buf):
        if key!=4: continue
        pos=0
        while pos<len(data):
            v,pos=varint(data,pos);out.append(v)
    return out

def zig(v): return (v>>1)^-(v&1)

def geometry_paths(buf):
    vals=geometry_uint32(buf);paths=[];pos=x=y=0
    while pos<len(vals):
        cmd=vals[pos];pos+=1;kind=cmd&7;count=cmd>>3
        if kind not in (1,2,7): raise ValueError("unknown geometry command %s"%kind)
        if kind==7:
            if paths and len(paths[-1])>2 and paths[-1][0]!=paths[-1][-1]: paths[-1].append(paths[-1][0])
            continue
        pts=[]
        if pos+count*2>len(vals): raise ValueError("truncated geometry")
        for _ in range(count):
            x+=zig(vals[pos]);y+=zig(vals[pos+1]);pos+=2;pts.append([x,y])
        paths.append(pts)
    return vals,paths

def value(buf):
    import struct
    for k,v in fields(buf):
        if k==1:return v.decode("utf-8")
        if k==2:return struct.unpack("<f",v)[0]
        if k==3:return struct.unpack("<d",v)[0]
        if k in (4,5):return v
        if k==6:return zig(v)
        if k==7:return bool(v)
    return None

def decode_tile(data):
    body=gzip.decompress(data) if data[:2]==bytes.fromhex("1f8b") else data;layers=[]
    for k,v in fields(body):
        if k!=3:continue
        layer={"name":"","features":[],"keys":[],"values":[],"extent":4096,"version":None}
        for a,b in fields(v):
            if a==1:layer["name"]=b.decode("utf-8")
            elif a==2:layer["features"].append(b)
            elif a==3:layer["keys"].append(b.decode("utf-8"))
            elif a==4:layer["values"].append(value(b))
            elif a==5:layer["extent"]=b
            elif a==15:layer["version"]=b
        layers.append(layer)
    return body,layers

def area(ring):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:])))/2.0

def inside(pt,ring):
    even=True
    even=True
    for a,b in zip(ring,ring[1:]):
        if (a[1]>pt[1])!=(b[1]>pt[1]) and pt[0]<(b[0]-a[0])*(pt[1]-a[1])/(b[1]-a[1])+a[0]: even=not even
    return not even

def polygons(rings):
    items=sorted([{"ring":r,"area":area(r),"parent":None} for r in rings if len(r)>=4],key=lambda r:-r["area"])
    for i,item in enumerate(items):
        parents=[j for j in range(i) if items[j]["area"]>=item["area"] and inside(item["ring"][0],items[j]["ring"])]
        if parents:item["parent"]=min(parents,key=lambda j:items[j]["area"])
    def depth(i):return 0 if items[i]["parent"] is None else 1+depth(items[i]["parent"])
    groups=[]
    for i,item in enumerate(items):
        if depth(i)%2:continue
        groups.append([item["ring"]]+[other["ring"] for j,other in enumerate(items) if other["parent"]==i and depth(j)%2])
    return groups

def project(point,extent,tx,ty,z):
    lon=tx*360.0/(2**z)-180+point[0]*360.0/(extent*(2**z))
    lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*(ty+point[1]/extent)/(2**z)))))
    return [lon,lat]

def feature(buf,layer,z,x,y):
    f={"element_id":None,"type":0,"props":{},"geometry":None,"geometry_raw":None}
    for k,v in list(fields(buf)):
        if k==1:f["element_id"]=v
        elif k==3:f["type"]=v
        elif k==2:
            tags=packed_uint32(v)
            for i in range(0,len(tags),2):
                f["props"][layer["keys"][tags[i]]]=layer["values"][tags[i+1]]
    raw,paths=geometry_paths(buf)
    f["geometry_raw"]=raw
    paths=[[project(p,layer["extent"],x,y,z) for p in path] for path in paths]
    typ=f["type"]
    if typ==1:
        cs=[p for path in paths for p in path];f["geometry"]={"type":"Point","coordinates":cs[0]} if len(cs)==1 else {"type":"MultiPoint","coordinates":cs}
    elif typ==2:
        f["geometry"]={"type":"MultiLineString" if len(paths)>1 else "LineString","coordinates":paths}
    elif typ==3:f["geometry"]={"type":"MultiPolygon","coordinates":polygons(paths)}
    else:f["geometry_raw"]=None
    f["geometry_raw_pack_uint32_varint"]=[v for k,b in fields(buf) if k==4 for v in b]
    # Command integer packed vector decoded from varint stream above; packed bytes preserved separately for audit.
    f["geometry_uint32_commands"]=raw
    return f

def desired(layer,props,typ):
    if layer=="place" and typ==1 and props.get("name"):return "place"
    if layer=="water" and typ==3 and props.get("class") in ("river","lake"):return "water"
    if layer=="waterway" and typ==2 and props.get("class") in ("river","canal","stream","ditch"):return "waterway"
    if layer=="water_name" and props.get("name"):return "water_name"
    if layer=="natural" and (props.get("class")=="mountain_peak" or props.get("natural")=="peak"):return "mountain_peak"
    if layer=="mountain_peak":return "mountain_peak"
    if layer in ("leisure","park","poi") and (props.get("leisure")=="park" or props.get("class") in ["park","national_park"]):return "park"
    return None

def flat(g):
    t=g.get("type");c=g.get("coordinates",[])
    if t=="Point":return [[c]]
    if t in ("MultiPoint","LineString","MultiLineString","Polygon"):return c
    if t=="MultiPolygon":return [r for p in c for r in p]
    return []

def load_index():return load_json(ROOT/"ofm"/"tiles.json")

def build_outputs():
    index=load_index()
    if not index.get("complete"):raise RuntimeError("incomplete OFM cache")
    by_source={n:[] for n in ("place","water","waterway","water_name","mountain_peak","park")};failures=[];layer_count=Counter();source_count=0
    for rec in index["records"]:
        path=ROOT/"ofm"/("%s/%s/%s.pbf"%(rec["z"],rec["x"],rec["y"]))
        try:
            _,layers=decode_tile(path.read_bytes())
            for layer in layers:
                for buf in layer["features"]:
                    f=feature(buf,layer,rec["z"],rec["x"],rec["y"]);source_count+=1;layer_count[(layer["name"],f["type"])]+=1
                    out=desired(layer["name"],f["props"],f["type"])
                    if out:
                        f.update({"source_layer":layer["name"],"source_zoom":rec["z"],"source_x":rec["x"],"source_y":rec["y"],"source_tile":"%s/%s/%s"%(rec["z"],rec["x"],rec["y"]),"tile_body_sha256":rec["body_sha256"],"rings":flat(f["geometry"])})
                        by_source[out].append(f)
        except Exception:
            import traceback
            failures.append({"tile":str(path),"traceback":traceback.format_exc()})
    result={"complete":not failures,"failures":failures,"source_tile_count":len(index["records"]),"expected_tile_count":572,"feature_count":source_count,"layers":[{"layer":k[0],"geometry":k[1],"count":v} for k,v in sorted(layer_count.items())]}
    for n,fs in by_source.items():
        path=ROOT/("osm_"+n+".json");obj={"zoom":index["zoom"],"bbox":index["bbox"],"complete":not failures,"WGS84":True,"crs":"urn:ogc:def:crs:OGC:1.3:CRS84","source_release":index.get("tilejson"),"features":fs};write_json(path,obj);result["osm_"+n+".json"]={"features":len(fs),"bytes":path.stat().st_size,"sha256":sha256(path.read_bytes())}
    write_json(ROOT/"ofm"/"extraction.json",result)
    print(json.dumps({"complete":not failures,"failure_count":len(failures),"layers":{n:len(fs) for n,fs in by_source.items()},"source_features":source_count},ensure_ascii=False))
    if failures:raise RuntimeError("%d MVT decode tile failures"%len(failures))

if __name__=="__main__":build_outputs()
