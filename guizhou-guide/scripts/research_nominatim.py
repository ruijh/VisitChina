import os,json,time,urllib.request,urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); UA='guizhou-guide-research/1.0 (geographic study; contact local)'
QUERIES={'黄果树瀑布':'黄果树瀑布 贵州','龙宫':'龙宫风景区 安顺 贵州','青岩古镇':'青岩古镇 贵阳','天河潭':'天河潭 贵阳','遵义会议会址':'遵义会议会址 遵义','娄山关':'娄山关 遵义','赤水大瀑布':'赤水大瀑布 赤水','乌蒙大草原':'乌蒙大草原 盘州','织金洞':'织金洞 织金 贵州','百里杜鹃':'百里杜鹃 毕节 贵州','威宁草海':'草海 威宁 贵州','韭菜坪':'韭菜坪 赫章 贵州','梵净山':'梵净山 贵州','西江千户苗寨':'西江千户苗寨 雷山','镇远古城':'镇远古城 镇远 贵州','肇兴侗寨':'肇兴侗寨 黎平','加榜梯田':'加榜梯田 从江','荔波小七孔':'小七孔 荔波 贵州','万峰林':'万峰林 兴义 贵州','马岭河峡谷':'马岭河峡谷 兴义 贵州'}
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept-Language':'zh-CN,zh;q=0.9'})
    with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read().decode('utf-8'))
out={}
for k,q in QUERIES.items():
    u='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':q,'format':'jsonv2','limit':4,'countrycodes':'cn','addressdetails':1})
    try:
        d=get(u); out[k]={'query':q,'url':u,'results':[{'name':x.get('name'),'display_name':x.get('display_name'),'lat':float(x['lat']),'lon':float(x['lon']),'category':x.get('category'),'type':x.get('type'),'class':x.get('class'),'osm_type':x.get('osm_type'),'osm_id':x.get('osm_id'),'place_rank':x.get('place_rank'),'importance':x.get('importance')} for x in d[:3]]}
        print(k,len(out[k]['results']),[(r['name'],r['category'],r['type'],round(r['lat'],4),round(r['lon'],4)) for r in out[k]['results'][:2]])
    except Exception as e: out[k]={'query':q,'error':str(e)}; print(k,'ERR',e)
    time.sleep(1.25)
json.dump(out,open(os.path.join(ROOT,'research','coords_nominatim.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
