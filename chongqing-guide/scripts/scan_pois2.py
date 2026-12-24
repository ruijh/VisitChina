import json,math,gzip,mapbox_vector_tile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
kw=['洪崖洞','解放碑','磁器口','李子坝','长江索道','一棵树','来福士','朝天门','三峡博物馆','人民大礼堂','湖广会馆','白公馆','渣滓洞','宝顶山','大足石刻']
tj=json.loads((R/'data/ofm/tiles.json').read_text('utf-8'))
layers_seen={}
for t in tj['tiles']:
  raw=(R/'data/ofm'/t['file']).read_bytes()
  if raw[:2]==b'\x1f\x8b': raw=gzip.decompress(raw)
  for lname,layer in mapbox_vector_tile.decode(raw).items():
    layers_seen[lname]=layers_seen.get(lname,0)+len(layer['features'])
    z=t['z']; zz=2**z; ex=layer['extent']
    for f in layer['features']:
      p=f['properties']; nm=(p.get('name') or '')+(p.get('name:zh') or '')
      if not any(k in nm for k in kw): continue
      g=f['geometry']; cc=g['coordinates']; tt=g['type']; pts=[]
      def walk(c):
        if isinstance(c[0],(int,float)): pts.append(c)
        else:
          for x in c: walk(x)
      walk(cc)
      xs=[q[0] for q in pts]; ys=[q[1] for q in pts]; mx=(min(xs)+max(xs))/2; my=(min(ys)+max(ys))/2
      lon=(t['x']+mx/ex)/zz*360-180; lat=math.degrees(2*math.atan(math.exp(math.pi-2*math.pi*(t['y']+my/ex)/zz))-math.pi/2)
      print(t['file'],lname,tt,p.get('name'),p.get('class'),p.get('subclass'),round(lat,5),round(lon,5))
print('LAYERS',layers_seen)