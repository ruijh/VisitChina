"""Robust Commons API: literal request URLs construct-proof URLSearchParams parity and response cache."""
import hashlib,json,time,urllib.parse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from http_utils import ROOT,request
C=ROOT/'research/raw/commons-cache'
C.mkdir(parents=True,exist_ok=True)
def api(params):
    params={'action':'query','format':'json','formatversion':2,**params}
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)
    name=C/(hashlib.sha256(url.encode()).hexdigest()+'.json')
    if name.exists():return json.loads(name.read_text(encoding='utf-8'))
    e=''
    for i in range(5):
        try:
            b,_,status,_=request(url,timeout=75,attempts=2)
            j=json.loads(b);name.write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf-8')
            time.sleep(1.5)
            return j
        except Exception as x:e=repr(x);time.sleep(4*(i+1))
    raise RuntimeError(e)
def search(q):
    j=api({'generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':30,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1000,'coprop':'type|name|dim|country|globe'})
    ps=j.get('query',{}).get('pages',[])
    if isinstance(ps,dict):ps=list(ps.values())
    return sorted(ps,key=lambda p:p.get('index',999))
if __name__=='__main__':
    qs=['Badain','Aershan','Arxan','阿尔山','Ergun','Erguna','额尔古纳','额济纳','胡杨','胡杨林','Xilamuren','希拉穆仁','Wudangzhao','美岱召','Meidaizhao','Meidai','Inner Mongolia Museum','内蒙古博物院','Zhaojun','昭君墓','Compliance SQL safety','Badain Jaran','Duolun','滦河源','滦河国家森林公园','多伦'] 
    d={}
    for q in qs:
        try:
            p=search(q);d[q]={'pages':p};print(q,len(p));print([x.get('title') for x in p if str(x.get('title','')).lower().endswith(('.jpg','.jpeg','.png','.tif','.tiff','.webp'))])
        except Exception as e:d[q]={'error':repr(e)};print(q,e)
        time.sleep(.5)
    (ROOT/'research/raw/commons-literature-search.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
