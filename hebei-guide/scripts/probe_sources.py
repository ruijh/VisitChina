import urllib.request,gzip,json
UA={'User-Agent':'hebei-guide-offline-map/1.0 (local user-requested research)'}
def read(url):
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=100) as r:
   b=r.read();print(r.status,len(b),r.headers.get_all('Access-Control-Allow-Origin'),r.headers)
   if r.headers.get('Content-Encoding')=='gzip' or b[:2]==b'\x1f\x8b':b=gzip.decompress(b)
   print('decoded',len(b),b[:40]);return b
 except Exception as e:print(repr(e))
print('STYLE');s=read('https://tiles.openfreemap.org/styles/liberty')
if s:print(s.decode('utf8')[:5000])
print('MVT');read('https://tiles.openfreemap.org/planet/10/836/395.pbf')
print('MVT gz');read('https://tiles.openfreemap.org/planet/10/836/395.pbf.gz')
print('OVERPASS')
q='[out:json][timeout:180];nwr["name"~"^(承德避暑山庄|金山岭长城|老龙头|鸽子窝公园|白洋淀|西柏坡纪念馆|隆兴寺|赵州桥|清东陵|清西陵|百里峡|白石山|嶂石岩|桥楼殿|广府古城|娲皇宫|响堂山石窟|崆山白云洞|沧州铁狮子|太舞滑雪小镇)$"](35.7,113.0,43.0,120.5);out center tags;'
b=read('https://overpass-api.de/api/interpreter?'+urllib.parse.urlencode({'data':q}))
if b:(__import__('pathlib').Path(__file__).resolve().parents[1]/'research/osm-site-candidates.json').write_bytes(b)
