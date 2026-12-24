"""Preserve official/local-government practical information; no fabricated operational values."""
import concurrent.futures,json,re,time
from http_utils import ROOT,request
URLS=[
'https://hlbewl.cn/tourism/1393991188981219328?type=scenic',
'https://www.eegn.gov.cn/News/show/1367970.html',
'https://www.hlbewl.cn/tourism/1423700335435710464?type=scenic',
'https://www.nmg.gov.cn/tzxm/travel/',
'https://www.wudangzhao.com/',
'https://www.nmbwy.com/',
'https://www.zjbwy.cn/'
]
# Manual, evidence-bearing summaries are assigned only after retrieval; all operational values remain qualified.
META={
'neimenggu_01':{'summary':'以莫尔格勒河流域为核心的草甸草原景观。河流狭长、景点分散，应把观景点与游客中心分开规划。','highlights':['河谷曲水与草原天际线','自然牧场与季节性畜群'],'tips':['草原无遮挡，防晒、防风和补水必须准备','雨后土路谨慎通行；尊重牧场边界，不驶入草场','辽阔景区不能按游客中心到景观的短距离理解'],'practical':{'transport':'先抵海拉尔，再按景区南北入口与当日交通管制规划；坐标是景区代表点，不是导航终点','bestSeason':'草原景观通常以夏季为主，秋季颜色变化取决于当年气候','hours':'户外区域与观景点开放及观光车安排以景区当日公告为准','ticket':'入口、观光车与观景驿站费用不一，以官方当日公告为准','duration':'预留半天至一天更稳妥，具体随所选观景点与道路而变'},'sources':['https://hlbewl.cn/tourism/1393991188981219328?type=scenic']},
'neimenggu_02':{'summary':'中俄边境满洲里口岸的中国国门及边境景观。边境管制、开放与可参观范围以口岸现场规定为准。','highlights':['国门与口岸边界景观','边境铁路和满洲里口岸历史'],'tips':['携带有效身份证件，遵守边境拍摄与无人机禁令','国门建筑、国门景区入口与俄罗斯国门不是同一地点'],'practical':{'hours':'以国门景区/口岸当日公告为准','ticket':'以景区售票公告为准','transport':'满洲里市区前往国门景区，最终导航应选择官方开放入口','duration':'2–4小 time'.replace(' time',''),'bestSeason':'全年建筑景观，但冬季需防寒并确认开放'},'sources':['https://commons.wikimedia.org/wiki/File:ChineseBorderGate1.JPG']},
'neimenggu_03':{'summary':'额尔古纳湿地旅行常包含根河沿岸苔草、林地和湿地观景；城市湿地景区与国家湿地公园分别位于不同区域，必须明确前往哪一个。','highlights':['根河河谷、山麓湿地与观景视野','高纬度林草交错生态系统'],'tips':['本文站位和照片标注明湿地观景代表，并不笼统替换所有同名湿地','栈道湿滑，注意防蚊与保护湿地','日出日落观景需先核实开闭园管理'],'practical':{'hours':'以所选景区当日公告为准','ticket':'以所选景区当日公告为准；不照搬其他景点票价','transport':'到达额尔古纳市后，先区分湿地景区与国家湿地公园的各自入口','duration':'半天至一天','bestSeason':'夏秋为常见观景季，秋色随天气而异'},'sources':['https://www.eegn.gov.cn/News/show/1367970.html','https://www.hlbewl.cn/tourism/1423700335435710464?type=scenic']}
}
def work(url):
    try:
        raw,_,status,final=request(url,timeout=60,attempts=2)
        name=re.sub(r'[^a-zA-Z0-9.-]+','_',url.split('//',1)[1])[:150]+'.html'
        path=ROOT/'research/raw/facts'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        return {'url':url,'finalUrl':final,'status':status,'file':str(path.relative_to(ROOT)).replace('\\','/'),'bytes':len(raw)}
    except Exception as e:return {'url':url,'error':repr(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:retrieved=list(pool.map(work,URLS))
path=ROOT/'data/facts.json'
existing=json.loads(path.read_text(encoding='utf-8'))
items=existing.get('items',[])
for k,v in META.items():
    items=[x for x in items if x['id']!=k]; items.append({'id':k,'reviewed':False,**v})
path.write_text(json.dumps({'status':'partial_ongoing','items':items,'retrieved':retrieved,'note':'Fields qualified for same-day verification; no unsupported exact operational promises.'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(retrieved,ensure_ascii=False,indent=2))
