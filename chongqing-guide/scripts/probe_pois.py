import json,urllib.parse,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[1]
names=['洪崖洞','解放碑','磁器口','李子坝','长江索道','一棵树','来福士','朝天门','三峡博物馆','人民大礼堂','湖广会馆','白公馆','渣滓洞','大足石刻','宝顶山','天生三桥','仙女山','金佛山','小三峡','白帝城','鬼城','名山','桃花源','龚滩','濯水','钓鱼城','歌乐山']
rx='|'.join(names)
q=f'[out:json][timeout:90];(nwr["name"~"{rx}"](28.16,105.28,32.21,110.20););out center tags 400;'
j=None
for ep in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter']:
  try:
    req=urllib.request.Request(ep+'?'+urllib.parse.urlencode({'data':q}),headers={'User-Agent':'ChongqingTravelMap/1.0'})
    with urllib.request.urlopen(req,timeout=90) as r: j=json.loads(r.read().decode('utf-8'))
    print('endpoint',ep); break
  except Exception as e: print('EPFAIL',ep,repr(e)[:80]); j=None
if not j: raise SystemExit('overpass unavailable')
els=j['elements']; (R/'research/overpass-pois-raw.json').write_text(json.dumps(j,ensure_ascii=False),'utf-8')
rows=[]
for e in els:
  t=e.get('tags',{}); lat=e.get('lat') or (e.get('center') or {}).get('lat'); lon=e.get('lon') or (e.get('center') or {}).get('lon')
  if lat is None: continue
  keys={k:v for k,v in t.items() if k in ('name','tourism','historic','natural','amenity','railway','building','leisure','place','highway','public_transport','aerialway')}
  rows.append((t.get('name'),round(lat,5),round(lon,5),e['type']+'/'+str(e['id']),keys))
seen=set(); out=[]
for r in rows:
  if r[0] in seen: continue
  seen.add(r[0]); out.append(r)
print('total',len(els),'unique names',len(out))
for r in out[:70]: print(r[0],r[1],r[2],r[3],{k:v for k,v in r[4].items() if k not in ('name',)})