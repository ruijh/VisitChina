import os,json
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L=os.path.join(ROOT,'data','osm','layers')
KW={'黄果树':'黄果树','小七孔':'小七孔','荔波':'荔波','梵净山':'梵净山','西江':'西江','镇远':'镇远','青岩':'青岩','织金洞':'织金洞','龙宫':'龙宫','百里杜鹃':'百里杜鹃','赤水':'赤水','万峰林':'万峰林','马岭河':'马岭河','肇兴':'肇兴','加榜':'加榜','遵义会议':'遵义会议','娄山关':'娄山关','天河潭':'天河潭','南江':'南江','双乳峰':'双乳峰','夜郎洞':'夜郎洞','草海':'草海','韭菜坪':'韭菜坪','红枫湖':'红枫湖','花溪':'花溪'}
for layer in ['place','park','mountain_peak','water','water_name','waterway']:
    d=json.load(open(os.path.join(L,layer+'.json'),encoding='utf-8'))['features']; hits=[]
    for f in d:
        p=f['properties']; nm=' '.join(str(p.get(k,'')) for k in ('name','name:zh'))
        for k,kw in KW.items():
            if kw in nm:
                g=f['geometry']; c=g['coordinates']; pt=None
                def first(x):
                    if isinstance(x[0],(int,float)): return x
                    for q in x:
                        r=first(q)
                        if r: return r
                pt=first(c)
                hits.append((k,p.get('name'),p.get('name:zh'),p.get('class'),p.get('subclass'),p.get('ele'),g['type'],pt))
    uniq={}
    for h in hits: uniq.setdefault((h[0],h[1],h[2],h[4],h[6],tuple(round(v,4) for v in h[7]) if h[7] else None),h)
    print('==',layer,len(uniq));
    for h in list(uniq.values())[:40]: print(h)
