import json,urllib.parse,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from http_utils import ROOT,request
QUERIES={
'neimenggu_03':'nwr["name"~"湿地|马蹄岛|罕达盖"](50.0,119.6,50.8,121.0);',
'neimenggu_04':'nwr["name"~"阿尔山天池|驼峰岭天池|杜鹃湖|阿尔山国家森林公园"](46.8,120.1,47.5,121.2);',
'neimenggu_06':'nwr["name"~"响沙湾"](39.9,109.7,40.3,110.2);',
'neimenggu_09':'(nwr["name"~"乌兰哈达|火山|黑脑包"](41.1,112.7,41.8,113.5);nwr["natural"="volcano"](41.1,112.7,41.8,113.5););',
'neimenggu_10':'nwr["name"~"胡杨林"](41.6,100.7,42.4,101.5);',
'neimenggu_11':'nwr["name"~"巴丹吉林|巴丹湖|庙海子|必鲁图"](39.5,100.0,41.2,103.4);',
'neimenggu_12':'nwr["name"~"大召"](40.70,111.55,40.85,111.75);',
'neimenggu_13':'nwr["name"~"内蒙古博物院"](40.80,111.70,40.90,111.82);',
'neimenggu_14':'nwr["name"~"昭君博物院|昭君墓|青冢"](40.70,111.65,40.88,111.85);',
'neimenggu_15':'nwr["name"~"五当召"](40.60,109.9,41.10,110.6);',
'neimenggu_16':'nwr["name"~"美岱召"](40.3,110.3,40.8,111.0);',
'neimenggu_17':'nwr["name"~"红山公园|红山国家森林公园|红山"](42.1,118.7,42.5,119.2);',
'neimenggu_18':'nwr["name"~"锡林郭勒|九曲|平顶山|乌拉盖"](43.2,115.1,44.2,118.2);',
'neimenggu_19':'nwr["name"~"滦河|滦河源|榆木川|华北落叶松"](42.0,116.0,42.6,116.8);',
'neimenggu_20':'nwr["name"~"居延海|东居延海|Gaxun Nur"](41.3,100.6,42.9,102.4);'
}
result={}
for ident,q in QUERIES.items():
    raw=None
    path=ROOT/'research/raw/osm-refined'/f'{ident}.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        try:json.loads(path.read_text(encoding='utf-8'));raw=path.read_bytes()
        except Exception:pass
    if raw is None:
        host='https://overpass-api.de/api/interpreter'
        url=host+'?'+urllib.parse.urlencode({'data':f'[out:json][timeout:60];{q}out tags center 80;'})
        try:
            raw,_,status,_=request(url,timeout=80,attempts=2)
            if raw.strip().startswith('<'):
                host='https://overpass.kumi.systems/api/interpreter'
                url=host+'?'+urllib.parse.urlencode({'data':f'[out:json][timeout:60];{q}out tags center 80;'})
                raw,_,status,_=request(url,timeout=80,attempts=2)
            path.write_bytes(raw)
        except Exception as e:
            result[ident]={'error':repr(e),'query':q};print(ident,repr(e),flush=True);continue
    try:d=json.loads(raw.json if False else raw)
    except Exception as e:
        result[ident]={'error':repr(e),'rawFile':str(path.relative_to(ROOT)),'query':q}
        print(ident,repr(e),flush=True);continue
    elements=[]
    for e in d.get('elements',[]):
        if e.get('type')=='node':pt=[e.get('lon'),e.get('lat')]
        else:
            center=e.get('center') or {};pt=[center.get('lon'),center.get('lat')]
        if pt[0] is None or pt[1] is None:continue
        elements.append({'type':e['type'],'id':e['id'],'url':f"https://www.openstreetmap.org/{e['type']}/{e['id']}",'center':pt,'tags':e.get('tags',{})})
    result[ident]={'elements':elements,'query':q,'host':host}
    print(ident,[(e['url'],e['center'],e['tags'].get('name'),e['tags'].get('natural'),e['tags'].get('tourism'),e['tags'].get('waterway')) for e in elements],flush=True)
    time.sleep(.5)
(ROOT/'research/annotated-osm-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
