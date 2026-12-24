import json,math,gzip,mapbox_vector_tile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
kw=['洪崖洞','解放碑','磁器口','李子坝','长江索道','一棵树','来福士','朝天门','三峡博物馆','人民大礼堂','湖广会馆','白公馆','渣滓洞','大足石刻','宝顶山','天生三桥','仙女山','金佛山','小三峡','白帝城','鬼城','桃花源','龚滩','濯水','钓鱼城','歌乐山','龙水峡','缙云山','四面山','黑山谷']
tj=json.loads((R/'data/ofm/tiles.json').read_text('utf-8')); tiles=tj['tiles']
rows=[]
for t in tiles:
  raw=(R/'data/ofm'/t['file']).read_bytes()
  if raw[:2]==b'\x1f\x8b': raw=gzip.decompress(raw)
  z=t['z']; zz=2**z
  for lname,layer in mapbox_vector_tile.decode(raw).items():
    if lname not in ('poi','place','mountain_peak','park','water_name','waterway','transportation_name','housenumber','aerodrome_label'): continue
    ex=layer['extent']
    for f in layer['features']:
      p=f['properties']; nm=p.get('name') or ''; nz=p.get('name:zh') or ''
      if not any(k in nm or k in nz for k in kw): continue
      g=f['geometry']; cc=g['coordinates']; tt=g['type']
      pts=[]
      def walk(c):
        if isinstance(c[0],(int,float)): pts.append(c)
        else:
          for x in c: walk(x)
      walk(cc)
      if not pts: continue
      mx=sum(q[0] for q in pts)/len(pts); my=sum(q[1] for q in pts)/len(pts)
      lon=(t['x']+mx/ex)/zz*360-180; lat=math.degrees(2*math.atan(math.exp(math.pi-2*math.pi*(t['y']+my/ex)/zz))-math.pi/2)
      rows.append({'name':nm or nz,'layer':lname,'class':p.get('class'),'subclass':p.get('subclass'),'tourism':p.get('tourism'),'lat':round(lat,5),'lon':round(lon,5),'z':z})
(R/'research/local-ofm-pois.json').write_text(json.dumps(rows,ensure_ascii=False,indent=0),'utf-8')
seen={}
for r in rows:
  k=(r['name'],r['class'],round(r['lat'],3),round(r['lon'],3))
  if k not in seen: seen[k]=r
print('rows',len(rows),'uniq',len(seen))
for k,r in list(seen.items())[:80]: print(r['name'],r['layer'],r['class'],r.get('subclass'),r['lat'],r['lon'])