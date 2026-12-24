import json,time
from commons_robust import api,ROOT
search_terms=['巴丹吉林沙漠','沙漠胡杨','响沙湾','内蒙古-响沙湾景区','额尔古纳湿地','根河湿地','额尔古纳河','希拉穆仁草原','Xilamuren grassland','草原风景','Xilin Gol','锡林郭勒草原','红山','Hongshan, Chifeng','阿尔山天池','Graves of Zhaojun','昭君博物院','大召寺','呼和浩特','内蒙古博物院','博物馆内蒙古','Inner Mongolia Museum Hohhot']
qs={
'neimenggu_02':['ChineseBorderGate1a.JPG','ChineseBorderGate.JPG','ChineseBorderGate1.JPG','Gates on the border - panoramio.jpg'],
'neimenggu_04':['阿尔山天池 全景.jpg'],
'neimenggu_05':['成吉思汗陵2021.jpg','Ghingg一sKhanMausoleum.jpg','成吉思汗陵-2008 - panoramio.jpg','1995 Mausoleum of Genghis Khan, Inner Mongolia.jpg'],
'neimenggu_06':['内蒙古-响沙湾景区 - panoramio.jpg','Kubuqi.chameaux.jpg','Kubuqi desert.tout terrain.jpg'],
'neimenggu_07':['Xilamuren Temple 普会寺, Damao, Inner Mongolia, 2020 (52423861540).jpg'],
'neimenggu_08':['石林迷宫 - Granite Pillars Labyrinth - 2011.06 - panoramio.jpg','突兀的大石 - Outstanding Rock - 2011.06 - panoramio.jpg'],
'neimenggu_09':['Crater of Ulan Hada Volcano.jpg','Ulan Hada Volcanic Geology Park.jpg','Crater Liandanlu of Chahaer.jpg','Wulanhadavolcaniccluster2019.jpg','Wulanhada Volcanic Crater Being Mined2019.jpg'],
'neimenggu_10':['内蒙古 额济纳 胡杨秋景 - panoramio.jpg','内蒙古额济纳 胡杨晨曦 - panoramio.jpg','内蒙古 额济纳 金色胡杨林 - panoramio.jpg'],
'neimenggu_11':['Small Dunes of Badain Jaran Desert.JPG','Badain Jaran Lake.JPG','Desert in Badain Jaran.JPG'],
'neimenggu_12':['Da Zhao Temple.jpg','Da Zhao Temple in Hohhot3.JPG','Dazhao Temple 20230730.jpg','Da Zhao Temple (19558676570).jpg'],
'neimenggu_13':['Inner Mongolia Museum.JPG','2004年内蒙古博物馆门前广场 - panoramio.jpg','Common wikidata reserved.jpg'],
'neimenggu_14':['昭君墓-青冢牌楼.JPG','昭君墓 (3806-040083-0).jpg'],
'neimenggu_15':['鸟瞰五当召.JPG','五当召 - panoramio.jpg','InnerMongoliaBuddhistTemple.jpg'],
'neimenggu_16':['美岱召城墙角楼.jpg','美岱召博物馆西侧图.jpg','美岱召城墙上遥见大雄宝殿与琉璃殿.jpg'],
'neimenggu_17':['Hongshan, Chifeng, Inner Mongolia, China - panoramio.jpg'],
'neimenggu_18':['草原风景.jpg'],
'neimenggu_19':['Duolun Lake01 2017.jpg','Duolun Lake02 2017.jpg'],
'neimenggu_20':['内蒙古 居延海湿地公园 - panoramio.jpg','内蒙古 额济纳 居延海芦苇 - panoramio.jpg']
}
c={}
for q in search_terms:
    try:
        j=api({'generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':30,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1400,'coprop':'type|name|dim|country|globe'})
        c[q]=j
        print(q,list(j.get('query',{}).keys()))
    except Exception as e:c[q]={'error':repr(e)}
    time.sleep(.8)
titles=sorted(set(x for v in qs.values() for x in v))
meta={}
for i in range(0,len(titles),6):
    try:
        j=api({'titles':'|'.join('File:'+f for f in titles[i:i+6]),'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1600,'coprop':'type|name|dim|country|globe'})
        pages=j.get('query',{}).get('pages',[])
        if isinstance(pages,dict):pages=list(pages.values())
        for p in pages:meta[p.get('title')]=p
        print('metadata batch',i,'ok',len(pages),flush=True)
    except Exception as e:print('metadata batch',i,repr(e),flush=True)
    time.sleep(.8)
out=ROOT/'research/raw/selected-candidates-metadata.json'
out.write_text(json.dumps({'queryGroups':qs,'queryResults':c,'pages':meta},ensure_ascii=False,indent=2),encoding='utf-8')
print(out,flush=True)
