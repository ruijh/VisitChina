from pathlib import Path
import json,hashlib,urllib.request,urllib.parse,html,re,time
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
UA={'User-Agent':'NeimengguOfflineMap/1.0 (geographic research and attribution inventory)'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60) as f:return f.read(),f.geturl(),f.headers.get('Content-Type')
def api(titles):
    p={'action':'query','format':'json','titles':'|'.join(titles),'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':'1600','coprop':'type|name|dim|country|globe'}
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)
    b,final,ct=get(u);return {'request':u,'final':final,'contentType':ct,'response':json.loads(b)}
def val(m,k):
    v=m.get(k,{}).get('value','');return html.unescape(re.sub('<[^>]+>','',v)).strip()
spec={
'neimenggu_03':['File:额尔古纳湿地公园—马蹄岛 - panoramio.jpg'],
'neimenggu_13':['File:20230608 Inner Mongolia Museum and Wulanqiate.jpg']}
for id,titles in spec.items():
    try:
        d=api(titles);(ROOT/'research/raw'/('exact-photo-'+id+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    except Exception as e:print(id,'META_ERROR',repr(e),flush=True);continue
    for x in d['response'].get('query',{}).get('pages',{}).values():
        if not x.get('imageinfo'):continue
        m=x['imageinfo'][0];e=m.get('extmetadata',{});url=m.get('thumburl') or m.get('url');(folder:=ROOT/'photos/raw_candidates'/id).mkdir(parents=True,exist_ok=True);p=folder/(hashlib.sha256(title:=x['title'].encode()).hexdigest()[:10]+'.jpg')
        try:
            b,final,ct=get(url);p.write_bytes(b)
            with Image.open(p) as im:im.verify()
            with Image.open(p) as im:size=list(im.size);fmt=im.format
            rec={'id':id,'file':str(p.relative_to(ROOT)).replace('\\','/'),'title':x['title'],'page':m.get('descriptionurl'),'originalUrl':m.get('url'),'downloadUrl':final,'artist':val(e,'Artist'),'license':val(e,'LicenseShortName'),'licenseUrl':e.get('LicenseUrl',{}).get('value'),'cameraCoordsWgs84':x.get('coordinates'),'notes':val(e,'ImageDescription'),'copyrighted':val(e,'Copyrighted'),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'decodedSize':size,'format':fmt,'contentType':ct,'sourceMetadata':'research/raw/exact-photo-'+id+'.json','checked':False,'visualStatus':'awaiting_visual_review'}
            (folder/(p.stem+'.json')).write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(rec,ensure_ascii=False),flush=True)
        except Exception as ex:print(id,title,'DOWNLOAD_ERROR',repr(ex),flush=True)
    time.sleep(1)
for id,q in [('neimenggu_07','Xilamuren grassland'),('neimenggu_19','滦河源'),('neimenggu_19','多伦 榆木川')]:
    p={'action':'query','format':'json','generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':20,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1600}
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)
    try:
        b,final,ct=get(u);d={'request':u,'final':final,'response':json.loads(b)};(ROOT/'research/raw'/('missing-'+id+'-'+hashlib.sha1(q.encode()).hexdigest()[:6]+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
        print(id,q,[x['title'] for x in d['response'].get('query',{}).get('pages',{}).values()],flush=True)
    except Exception as e:print(id,q,repr(e),flush=True)
    time.sleep(1)
