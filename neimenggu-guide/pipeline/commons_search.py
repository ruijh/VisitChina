"""Conservative Commons MediaSearch API, raw results preserved for human selection."""
import concurrent.futures,datetime,html,json,re,time,urllib.parse
from http_utils import ROOT,request
CFG=json.loads((ROOT/'research/stations.json').read_text(encoding='utf-8'))
AT=json.loads((ROOT/'data/attractions.json').read_text(encoding='utf-8'))['attractions']
NAMES={'neimenggu_01':['莫尔格勒','Morigele','Mergel','Murgur'],'neimenggu_02':['Manzhouli border gate','满洲里 国门'],'neimenggu_03':['Ergun wetland','额尔古纳 湿地'],'neimenggu_04':['Aershan','Arxan','阿尔山'],'neimenggu_05':['Genghis Khan Mausoleum Inner Mongolia','成吉思汗陵'],'neimenggu_06':['Xiangshawan','响沙湾'],'neimenggu_07':['Xilamuren','希拉穆仁'],'neimenggu_08':['Ashatu','克什克腾石阵','阿斯哈图'],'neimenggu_09':['Ulan Hada volcano','乌兰哈达 火山'],'neimenggu_10':['Ejina Populus euphratica','额济纳 胡杨'],'neimenggu_11':['Badain Jaran','巴丹吉林'],'neimenggu_12':['Dazhao Hohhot','大召 呼和浩特'],'neimenggu_13':['Inner Mongolia Museum','内蒙古博物院'],'neimenggu_14':['Zhaojun Museum','昭君博物院'],'neimenggu_15':['Wudangzhao','五当召'],'neimenggu_16':['Meidaizhao','美岱召'],'neimenggu_17':['Hongshan Chifeng','红山 赤峰'],'neimenggu_18':['Xilin Gol grassland','锡林郭勒 草原'],'neimenggu_19':['Duolun Luanhe','多伦 滦河'],'neimenggu_20':['Juyanhai','Gaxun Nur','居延海']}
def clean(v):
    v=re.sub(r'<[^>]*>',' ',str(v or ''))
    return re.sub(r'\s+',' ',html.unescape(v)).strip()
def work(item):
    params={'action':'query','format':'json','generator':'search','gsrsearch':item['query'],'gsrnamespace':6,'gsrlimit':36,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1600,'coprop':'type|name|dim|country|globe'}
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)
    raw=''; err=None
    for i in range(4):
        try:
            b,_,_,_=request(url,timeout=100,attempts=1); raw=json.loads(b); break
        except Exception as e:
            err=repr(e); time.sleep(4*(i+1))
    if raw:
        pages=list(raw.get('query',{}).get('pages',{}).values())
        pages.sort(key=lambda p:p.get('index',999))
        out=[{'index':p.get('index'),'title':p['title'],'coordinates':p.get('coordinates'),'imageinfo':p.get('imageinfo',[{}])[0]} for p in pages if p.get('imageinfo')]
        return {'id':item['id'],'query':item['query'],'sourceApi':url,'resultCount':len(out),'items':out}
    return {'id':item['id'],'query':item['query'],'sourceApi':url,'error':err,'items':[]}
queries=[{'id':item['id'],'query':q} for item in CFG for q in NAMES[item['id']]]
allrec=[]
for q in queries:
    r=work(q); allrec.append(r); print(q['id'],q['query'],r.get('resultCount'),r.get('error',''),flush=True)
    time.sleep(.8)
path=ROOT/'research/raw/commons-candidates.json'
path.write_text(json.dumps({'retrievedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'unreviewed_candidates','queries':allrec},ensure_ascii=False,indent=2),encoding='utf-8')
print(path)
