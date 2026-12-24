from pathlib import Path
import json,urllib.parse,urllib.request,time,hashlib,html,re
from PIL import Image
R=Path(__file__).resolve().parents[1];U={'User-Agent':'NeimengguOfflineMap/1.0 (geographic research and attribution inventory)'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=U),timeout=45) as f:return f.read(),f.geturl()
def commons(params):
    p={'action':'query','format':'json',**params};u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p);b,final=get(u);return {'request':u,'finalUrl':final,'response':json.loads(b)}
def wiki(titles):
    p={'action':'query','format':'json','titles':'|'.join(titles),'prop':'coordinates|images|info','colimit':50,'imlimit':100,'redirects':1,'inprop':'url'}
    u='https://zh.wikipedia.org/w/api.php?'+urllib.parse.urlencode(p);b,final=get(u);return {'request':u,'finalUrl':final,'response':json.loads(b)}
def clean(s):return html.unescape(re.sub('<[^>]+>','',s or '')).strip()
def download(title,id):
    d=commons({'titles':title,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1600,'coprop':'type|name|dim|country|globe'})
    key=hashlib.sha256(title.encode()).hexdigest()[:10];(R/'research/raw'/('selected-exact-'+id+'-'+key+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    for pg in d['response'].get('query',{}).get('pages',{}).values():
        if not pg.get('imageinfo'):continue
        m=pg['imageinfo'][0];em=m.get('extmetadata',{});b,final=get(m.get('thumburl') or m['url']);folder=R/'photos/raw_candidates'/id;folder.mkdir(parents=True,exist_ok=True);p=folder/(key+'.jpg');p.write_bytes(b)
        with Image.open(p) as im:im.verify()
        with Image.open(p) as im:size=list(im.size);fmt=im.format
        rec={'id':id,'file':str(p.relative_to(R)).replace('\\','/'),'title':pg['title'],'page':m['descriptionurl'],'originalUrl':m['url'],'downloadUrl':final,'artist':clean(em.get('Artist',{}).get('value')),'license':clean(em.get('LicenseShortName',{}).get('value')),'licenseUrl':em.get('LicenseUrl',{}).get('value'),'cameraCoordsWgs84':pg.get('coordinates'),'notes':clean(em.get('ImageDescription',{}).get('value')),'decoded_size':size,'sha256':hashlib.sha256(b).hexdigest(),'format':fmt,'bytes':len(b),'sourceMetadata':'research/raw/selected-exact-'+id+'-'+key+'.json','checked':False}
        (folder/(key+'.json')).write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(rec,ensure_ascii=False),flush=True)
queries=['大召寺','五当召','美岱召','昭君墓','内蒙古博物院','红山公园 (赤峰市)','红山国家森林公园','锡林郭勒草原','辉腾锡勒草原','希拉穆仁草原','希拉穆仁镇','居延海','巴丹吉林沙漠','阿尔山国家森林公园','成吉思汗陵','乌兰布统生态文化旅游景区','榆木川','滦河源国家森林公园','响沙湾','克什克腾石阵','呼伦贝尔大草原·莫尔格勒河景区']
for titles in [queries[:10],queries[10:]]:
    try:
        d=wiki(titles);key=hashlib.sha256('|'.join(titles).encode()).hexdigest()[:10];(R/'research/raw'/('wiki-evidence-'+key+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');
        for a in d['response'].get('query',{}).get('pages',{}).values():print('WIKI',a.get('title'),a.get('coordinates'),[x['title'] for x in a.get('images',[]) if not x['title'].endswith('.svg')],flush=True)
    except Exception as e:print('WIKI_ERROR',repr(e),flush=True)
    time.sleep(1)
for id,q in [('neimenggu_07','Xilamuren'),('neimenggu_18','锡林郭勒 草原'),('neimenggu_19','丶木川')]:
    try:
        d=commons({'generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':25,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1600,'coprop':'type|name|dim|country|globe'});(R/'research/raw'/('final-search-'+id+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');
        for a in d['response'].get('query',{}).get('pages',{}).values():print('CANDIDATE',id,a['title'],a.get('coordinates'),flush=True)
    except Exception as e:print('CANDIDATE_ERROR',id,repr(e),flush=True)
    time.sleep(1)
for id,title in [('neimenggu_18','File:草原风景.jpg')]:
    try:download(title,id)
    except Exception as e:print('DOWNLOAD_ERROR',id,title,repr(e),flush=True)
