import json,os,hashlib,datetime
B=r'E:\3D地图\shaanxi-guide'
d=json.load(open(B+r'\data\osm\osm-layers.json',encoding='utf-8'))['layers']
def names(l,k=8): return [r['name'] for r in d[l] if r.get('name')][:k]
pk=[(r.get('name'),r.get('ele')) for r in d['mountain_peak'] if r.get('name')]; pk.sort(key=lambda x:-(float(x[1]) if x[1] not in (None,'') and str(x[1]).replace('.','',1).isdigit() else 0))
pw=[(r.get('name'),r.get('cls')) for r in d['park'] if r.get('name')]
wh=[r['name'] for r in d['water_name'] if r.get('name')]
wn=sorted(set(r['name'] for r in d['water'] if r.get('name')))
wway=sorted(set(r['name'] for r in d['waterway'] if r.get('name')))
import collections
pc=collections.Counter(r['cls'] for r in d['place'])
want=['西安','延安','榆林','汉中','宝鸡','咸阳','渭南','铜川','安康','商洛']
have={w:sum(1 for r in d['place'] if r['name']==w) for w in want}
print('places',len(d['place']),'classes',dict(pc)); print('city names exact',have)
print('peaks top',pk[:8]); print('peak has 太白山/华山', any('太白' in (n or '') for n,_ in pk), any('华山'==n for n,_ in pk))
print('parks named',len(pw),pw[:10]); print('water_name',wh)
print('water named sample',wn[:14]); print('waterway named sample',wway[:10])
print('water 渭河/汉江 in names', any('渭河' in n for n in wn+wway), any('汉江' in n or '汉水' in n for n in wn+wway))
def sha(p): return hashlib.sha256(open(os.path.join(B,p),'rb').read()).hexdigest()
sel=['data/raw/boundary/datav-610000.json','data/raw/boundary/datav-610000-full.json','data/boundary/shaanxi-province-wgs84.geojson','data/boundary/shaanxi-cities-wgs84.geojson','data/boundary/boundary-report.json','data/dem/dem-manifest.json','data/osm/osm-download-manifest.json','data/osm/osm-layers.json','data/osm/osm-report.json']
audit={'generatedAt':datetime.datetime.now().isoformat(),'phase':1,'status':'basemap-complete','files':{p:{'bytes':os.path.getsize(os.path.join(B,p)),'sha256':sha(p)} for p in sel},'samples':{'peaksTop':pk[:6],'parksNamed':pw[:8],'waterNamed':wn[:10],'waterwayNamed':wway[:8],'cityExact':have,'placeClasses':dict(pc)}}
json.dump(audit,open(os.path.join(B,'data/phase1-audit.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('AUDIT written; dem tiles',len(json.load(open(B+r'\data\dem\dem-manifest.json',encoding='utf-8'))['tiles']))
