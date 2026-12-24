import urllib.request,urllib.parse,json,time,io
from pathlib import Path
root=Path(__file__).resolve().parents[1]
queries=['承德避暑山庄','金山岭长城','老龙头 山海关','鸽子窝公园','白洋淀','西柏坡纪念馆','隆兴寺 正定','赵州桥','清东陵','清西陵','百里峡','白石山 河北','嶂石岩','苍岩山 桥楼殿','广府古城','娲皇宫','响堂山石窟','崆山白云洞','沧州铁狮子','太舞滑雪小镇']
for i,q in enumerate(queries,1):
 u='https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch='+urllib.parse.quote(q)+'&gsrnamespace=6&gsrlimit=3&prop=imageinfo&iiprop=url%7Cextmetadata&iiurlwidth=1400&format=json'
 try:
  req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 Chrome/145.0'})
  with urllib.request.urlopen(req,timeout=60) as r:
   b=r.read();d=json.loads(b)
  p=root/f'research/commons-cn/hebei_{i:02d}.json';p.parent.mkdir(exist_ok=True)
  p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8');print(i,q,len(d.get('query',{}).get('pages',{})),flush=True)
 except Exception as e:print(i,q,repr(e),flush=True)
 time.sleep(1)
