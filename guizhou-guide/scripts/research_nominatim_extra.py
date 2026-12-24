import os,json,time,urllib.request,urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); UA='guizhou-guide-research/1.0 (geographic study; contact local)'
Q={'万峰林':'万峰林景区 兴义 贵州','百里杜鹃':'百里杜鹃景区 毕节 贵州','小七孔':'小七孔风景区 荔波 贵州','大韭菜坪':'大韭菜坪景区 赫章 贵州','乌蒙大草原':'乌蒙大草原 盘州 贵州'}
out={}
for k,q in Q.items():
    u='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':q,'format':'jsonv2','limit':5,'countrycodes':'cn','accept-language':'zh-CN'})
    try:
        req=urllib.request.Request(u,headers={'User-Agent':UA,'Accept-Language':'zh-CN,zh;q=0.9'})
        with urllib.request.urlopen(req,timeout=30) as r: d=json.loads(r.read().decode('utf-8'))
        out[k]={'query':q,'url':u,'results':[{'name':x.get('name'),'display_name':x.get('display_name'),'lat':float(x['lat']),'lon':float(x['lon']),'category':x.get('category'),'type':x.get('type'),'osm_type':x.get('osm_type'),'osm_id':x.get('osm_id')} for x in d]}
        print(k,[(x['name'],x['category'],x['type'],round(x['lat'],5),round(x['lon'],5),x['osm_type'],x['osm_id']) for x in out[k]['results'][:3]])
    except Exception as e: out[k]={'query':q,'error':str(e)}; print(k,'ERR',e)
    time.sleep(1.3)
json.dump(out,open(os.path.join(ROOT,'research','coords_nominatim_extra.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
