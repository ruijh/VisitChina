import json,urllib.parse,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from http_utils import ROOT,request,sha256_bytes
qs={
'03_ascar':{'generator':'search','gsrsearch':'额尔古纳湿地景区'},
'03_asia':{'generator':'search','gsrsearch':'亚洲第一湿地'},
'03_city':{'generator':'search','gsrsearch':'Ergun city'},
'dazhao':{'generator':'search','gsrsearch':'Dazhao'},
'museum':{'generator':'search','gsrsearch':'Inner Mongolia Museum'}
}
out={}
for ident,q in qs.items():
    p={'action':'query','format':'json',**q,'gsrnamespace':6,'gsrlimit':25,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1200}
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)
    try:
        raw,_,status,_=request(url,timeout=75,attempts=2)
        path=ROOT/'research/raw/api'/f'{ident}.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        d=json.loads(raw);pages=d.get('query',{}).get('pages',{}).values()
        out[ident]={'url':url,'status':status,'sha256':sha256_bytes(raw),'titles':[p.get('title') for p in pages]}
    except Exception as e:out[ident]={'url':url,'error':repr(e)}
    print(ident,out[ident].get('titles'),out[ident].get('error',''),flush=True)
    time.sleep(.8)
(ROOT/'research/image-api-small-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
