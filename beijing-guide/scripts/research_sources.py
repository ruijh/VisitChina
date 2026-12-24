# -*- coding: utf-8 -*-
"""Fetch only Beijing-specific Wikidata / Commons evidence; no coordinates are guessed."""
import sys,json,re,hashlib,html,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
import requests
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'research'
QUERIES=[
('beijing_01','故宫午门','"Meridian Gate" "Forbidden City" -Hue'),('beijing_02','八达岭长城','Badaling Great Wall Beijing'),('beijing_03','慕田峪长城','Mutianyu Great Wall Beijing'),('beijing_04','颐和园佛香阁','Tower of Buddhist Incense Summer Palace'),('beijing_05','天坛祈年殿','Hall of Prayer for Good Harvests Temple of Heaven'),('beijing_06','天安门广场','Tiananmen Square Beijing'),('beijing_07','景山公园万春亭','Wanchun Pavilion Jingshan Beijing'),('beijing_08','北海公园白塔','White Pagoda Beihai Park Beijing'),('beijing_09','恭王府','Prince Kung Mansion Beijing'),('beijing_10','雍和宫','Yonghe Temple Beijing'),('beijing_11','中国国家博物馆','National Museum of China Beijing building'),('beijing_12','首都博物馆','Capital Museum Beijing building'),('beijing_13','圆明园大水法遗址','Dashuifa Old Summer Palace Beijing'),('beijing_14','香山公园香炉峰','Xianglu Peak Fragrant Hills Beijing'),('beijing_15','北京奥林匹克公园','Olympic Green Beijing Bird Nest'),('beijing_16','明十三陵定陵','Dingling tomb Beijing'),('beijing_17','居庸关长城','Juyongguan Great Wall Beijing'),('beijing_18','周口店遗址博物馆','Peking Man Site museum Zhoukoudian'),('beijing_19','古北水镇','Gubei Water Town Beijing'),('beijing_20','北京大运河博物馆','Grand Canal Museum Beijing Tongzhou')]
S=requests.Session();S.headers['User-Agent']='BeijingOfflineMapResearch/1.0 (WGS84 and Commons attribution audit)'
def get(url,params=None):
    for n in range(4):
        try:
            r=S.get(url,params=params,timeout=50)
            if r.status_code==200:return r
            print('HTTP',r.status_code,r.url,flush=True)
        except Exception as e:print('RETRY',type(e).__name__,str(e)[:200],flush=True)
        time.sleep(2**n)
    raise RuntimeError('fetch failed '+url)
def search_station(row):
    sid,name,q=row
    wd=get('https://www.wikidata.org/w/api.php',{'action':'wbsearchentities','format':'json','language':'zh','search':name,'limit':6}).json()
    cm=get('https://commons.wikimedia.org/w/api.php',{'action':'query','format':'json','generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':12,'prop':'imageinfo','iiprop':'url|extmetadata|size|sha1','iiurlwidth':1200}).json()
    photos=list((cm.get('query') or {}).get('pages',{}).values());photos.sort(key=lambda p:p.get('index',999))
    file=OUT/'candidates';file.mkdir(exist_ok=True)
    (file/(sid+'.json')).write_text(json.dumps({'id':sid,'name':name,'wikidata':wd,'commons':cm},ensure_ascii=False,indent=2),encoding='utf-8')
    return {'id':sid,'name':name,'wikidata':[{'id':x.get('id'),'label':x.get('label'),'description':x.get('description')} for x in wd.get('search',[])], 'commons':[{'id':p.get('pageid'),'title':p.get('title'),'url':(p.get('imageinfo')or[{}])[0].get('url'),'descriptionurl':(p.get('imageinfo')or[{}])[0].get('descriptionurl')} for p in photos]}
S.headers["User-Agent"]="BeijingGuideOfflineMap/1.0 (educational map asset research; contact via Wikimedia user page)"
with ThreadPoolExecutor(max_workers=2) as ex:rows=list(ex.map(search_station,QUERIES))
(OUT/'source-candidates.json').write_text(json.dumps({'rule':'候选不等于核验；需实体声明、分类、画面与坐标证据交叉确认。','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(rows,ensure_ascii=False,indent=2))
