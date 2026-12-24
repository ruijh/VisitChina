"""Issue sequential literal / translated search terms to recover false negatives from OR syntax."""
import json,time,urllib.parse
from http_utils import ROOT,request
QUERIES={
'neimenggu_02':['Manzhouli','ChineseBorderGate','中俄边境国门','满洲里中俄边境国门'],
'neimenggu_03':['额尔古纳','Erguna','Ergun','Ergun River'],
'neimenggu_04':['Arxan','Aershan','阿尔山'],
'neimenggu_07':['Xilamuren','Xilamulun','希拉穆仁草原'],
'neimenggu_08':['克什克腾','Keshiketeng','Ashihatu','Hexigten'],
'neimenggu_09':['Ulanhada volcano','Ulan Hada volcano','乌兰哈达火山','Wulanhada','Ulanqab volcano'],
'neimenggu_10':['Ejina','胡杨林','额济纳','Ejin'],
'neimenggu_11':['Badain','Badain Jaran','巴丹吉林沙漠'],
'neimenggu_12':['Dazhao','大召寺','Da Zhao'],
'neimenggu_13':['Inner Mongolia Museum','内蒙古博物院','呼和浩特博物馆'],
'neimenggu_14':['Zhaojun','昭君','昭君墓'],
'neimenggu_16':['Meidaizhao','美岱召','Meidai'],
'neimenggu_19':['滦河源','Luan River headwaters','滦河森林公园','多伦','榆木川','Duolun','Shanxi Luanhe']
}
def work(item):
    p={'action':'query','format':'json','list':'search','srsearch':item['query'],'srnamespace':6,'srlimit':30}
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)
    try:
        raw,_,_,_=request(url,timeout=75,attempts=2); d=json.loads(raw)
        print(item['id'],item['query'],len(d.get('query',{}).get('search',[])),flush=True)
        return {**item,'sourceApi':url,'search':d.get('query',{}).get('search',[])}
    except Exception as e:return {**item,'sourceApi':url,'error':repr(e),'search':[]}
result=[]
for ident,qs in QUERIES.items():
    for q in qs:
        result.append(work({'id':ident,'query':q}));time.sleep(.6)
path=ROOT/'research/raw/commons-expanded-search.json'
path.write_text(json.dumps({'items':result},ensure_ascii=False,indent=2),encoding='utf-8')
titles=sorted(set(x['title'] for r in result for x in r['search']))
meta=[]
for i in range(0,len(titles),25):
    params={'action':'query','format':'json','titles':'|'.join(titles[i:i+25]),'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1000}
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)
    try:
        b,_,_,_=request(url,timeout=80,attempts=2); d=json.loads(b)
        for p in d.get('query',{}).get('pages',{}).values():
            if p.get('imageinfo'):meta.append(p)
        time.sleep(1)
    except Exception as e:print('meta_error',repr(e),flush=True)
(ROOT/'research/raw/commons-expanded-metadata.json').write_text(json.dumps({'pages':meta},ensure_ascii=False,indent=2),encoding='utf-8')
print('total',len(meta),flush=True)
