from pathlib import Path
import urllib.parse, urllib.request, json, time, hashlib
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'research/raw'; RAW.mkdir(exist_ok=True)
UA={'User-Agent':'NeimengguOfflineMap/1.0 (geographic research and attribution inventory)'}
def fetch(url,timeout=45):
    with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=timeout) as f:return f.read(),f.geturl(),f.headers.get_content_type()
def api(q):
    p={'action':'query','format':'json','generator':'search','gsrsearch':q,'gsrnamespace':'6','gsrlimit':'40','prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':'1600','coprop':'type|name|dim|country|globe'}
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)
    b,final,ct=fetch(u);return {'request':u,'url':final,'contentType':ct,'response':json.loads(b)}
out={}
for id,q in [('neimenggu_03','额尔古纳 湿地'),('neimenggu_07','Xilamuren'),('neimenggu_13','Inner Mongolia Museum'),('neimenggu_18','Ulaanbutan'),('neimenggu_19','滦河 多伦'),('neimenggu_19b','Duolun Luanhe'),('neimenggu_17','辽上京')]:
    try:
        d=api(q);out[id]=d
        (RAW/('target-'+id+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
        for x in d['response'].get('query',{}).get('pages',{}).values():
            ii=(x.get('imageinfo') or [{}])[0]; em=ii.get('extmetadata',{})
            print(id,x['title'],em.get('LicenseShortName',{}).get('value'),ii.get('descriptionurl'),flush=True)
    except Exception as e:
        print(id,repr(e),flush=True);out[id]={'query':q,'error':repr(e)}
    time.sleep(1)
print('FINISHED',flush=True)
