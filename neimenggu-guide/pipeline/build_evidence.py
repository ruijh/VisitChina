from pathlib import Path
import json,base64,hashlib,html,re,urllib.request,urllib.parse,io
from PIL import Image
from shapely.geometry import shape,Point
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1]
def save(n,x):p=R/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def clean(s):return html.unescape(re.sub('<[^>]+>','',str(s or ''))).strip()
base=json.loads((R/'data/attractions.json').read_text(encoding='utf-8'))
state=json.loads((R/'research/photos-download-state.json').read_text(encoding='utf-8'))
state={k:[{**x,'decoded_size':x.get('decoded_size') or x.get('decodedSize')} for x in v] for k,v in state.items()}
for p in (R/'photos/raw_candidates').glob('*/*.json'):
 x=json.loads(p.read_text(encoding='utf-8'));state.setdefault(x['id'],[]).append(x)
for p in (R/'photos/candidates/neimenggu_01').glob('*.json'):
 x=json.loads(p.read_text(encoding='utf-8'));x['file']=str(p.with_suffix('.jpg').relative_to(R)).replace('\\','/');x['decoded_size']=x['decodedSize'];state.setdefault(x['id'],[]).append(x)
choose={'neimenggu_01':'陈巴尔虎 莫尔格勒河 02','neimenggu_02':'ChineseBorderGate1','neimenggu_03':'马蹄岛','neimenggu_04':'阿尔山天池 全景','neimenggu_05':'成吉思汗陵2021','neimenggu_06':'内蒙古-响沙湾景区','neimenggu_07':'Horse rider','neimenggu_08':'石林迷宫','neimenggu_09':'Crater Liandanlu','neimenggu_10':'胡杨秋景','neimenggu_11':'Small Dunes','neimenggu_12':'Dazhao Temple 20230730','neimenggu_13':'20230608 Inner Mongolia Museum','neimenggu_14':'青冢牌楼','neimenggu_15':'鸟瞰五当召','neimenggu_16':'美岱召博物馆西侧图','neimenggu_17':'Hongshan','neimenggu_18':'File:草原风景.jpg','neimenggu_19':'滦河源国家森林公园的万亩榆木川','neimenggu_20':'居延海湿地公园'}
# Explicit WGS84 source object coordinates, not inferred from viewport or hard-coded map locations.
points={
'01':(119.912815,49.564129,'viewpoint_curve_wetland','Commons:陈巴尔虎 莫尔格勒河 02.jpg','WGS-84 GPSLatitude/GPSLongitude metadata','曲水观景摄影代表点；游客中心另外记录，不是导航入口'),
'02':(117.3408719,49.6293909,'border_gate_building','OSM way/322203088','OSM 中国国门建筑中心，另有Commons同点摄影交叉证据','中国国门建筑；不是俄罗斯国门、景区检票口或游客中心'),
'03':(120.137558,50.251112,'viewpoint_curve_wetland','Commons:额尔古纳湿地公园—马蹄岛 - panoramio.jpg','原始文件页面坐标，globe=earth','马蹄岛观景摄影代表点；非额尔古纳城市点或国家湿地公园入口'),
'04':(120.4045925,47.3169812,'national_forest_park','OSM way/1156708032','Nominatim 阿尔山天池湖面way中心','森林公园内阿尔山天池代表点，非金江沟游客中心'),
'05':(109.779066,39.3712428,'mausoleum_complex','OSM way/1080850125 + zh.wikipedia:成吉思汗陵','陵宫建筑中心，与条目坐标39.371387,109.778863一致','陵宫建筑代表点，不称考古意义上的真实埋葬地'),
'06':(109.93216,40.25739,'desert_scenic_area','Commons:内蒙古-响沙湾景区 - panoramio.jpg','文件名为明确景区且WGS84摄影坐标','响沙湾景区摄影代表点，不拿泛库布齐沙丘替代'),
'07':(111.2593138,41.4360991,'grassland_scenic_area','OSM relation/6273617','希拉穆仁草原relation几何代表点','草原地域代表点；不是希拉穆仁镇或普会寺'),
'08':(117.5156396,43.9537324,'geopark_rock_formation','OSM way/961619853 + Commons:石林迷宫','园区中心与明确石阵摄影坐标交叉验证','花岗岩石阵代表点，不用同省其它石头照片凑数'),
'09':(113.1561756134,41.6141589386,'volcanic_cone','OpenFreeMap place peak osmId=84742941091 + Commons:Crater Liandanlu','具体3号北炼丹炉的真实位置，照片坐标进一步交叉验证','3号火山锥；不采用停车场或游客中心'),
'10':(101.085994,41.966909,'poplar_forest_scenic_area','Commons:内蒙古 额济纳 胡杨秋景 - panoramio.jpg','额济纳胡杨摄影坐标','胡杨林内摄影代表点；非城市、非新疆胡杨'),
'11':(101.6815276,40.431787,'desert_geopark','OSM way/241887171 + zh.wikipedia:巴丹吉林沙漠','真实沙漠区域way中心','沙漠地域代表点，非入口或精确停车点'),
'12':(111.64666667,40.79805556,'religious_building','zh.wikipedia:大召 + Commons:Da Zhao Temple','寺院条目WGS84主坐标与明确原图页','大召寺院建筑，不等于附近塞上老街'),
'13':(111.75807222,40.84008056,'museum_building','zh.wikipedia:内蒙古博物院','博物院条目WGS84主坐标；配2023现址外观原图','现址博物院建筑；不混用旧博物馆'),
'14':(111.67666667,40.70833333,'museum_historic_site','zh.wikipedia:昭君墓（昭君博物院）','青冢/昭君墓条目主坐标','博物院与青冢历史区域代表，不声称全部院内建筑同点'),
'15':(110.3077531,40.7914979,'historic_monastery','OSM way/538683907 + Commons:五当召','寺院way中心与摄影坐标110.308399,40.78743交叉验证','五当召寺院区域；不是五当召镇'),
'16':(110.70388889,40.60388889,'historic_monastery','zh.wikipedia:美岱召 + Commons:美岱召城墙角楼','条目与照片WGS84坐标吻合','美岱召城寺建筑区域'),
'17':(118.9935708,42.2995657,'city_natural_park','OSM way/555576623','红山国家森林公园way中心','森林公园区域代表；摄影点另外记录'),
'18':(116.079,43.9312,'grassland_region','Commons:草原风景.jpg','草原文件页的区域级主题证据；尚无精确摄影点','区域代表点，非导航入口；需要补明确地理对象'),
'19':(116.6579454,41.9909267,'luanhe_forest_park','OSM node/8433642909 + 中国网榆木川报道','三道沟林场WGS84点；森林公园所在区域，非精确检票口','榆木川/三道沟林场区域代表；多伦湖照片不替代此地'),
'20':(101.210561,42.291532,'lake_wetland','Commons:内蒙古 居延海湿地公园 - panoramio.jpg','湿地公园明确名称与摄影坐标','东居延海湿地观景摄影代表点，不是同名火车站')}
coords=[];boundary=unary_union([shape(f['geometry']) for f in json.loads((R/'data/boundary-wgs84.json').read_text(encoding='utf-8'))['features']])
for a in base['attractions']:
 n=a['id'][-2:];lng,lat,role,src,notes,scope=points[n]
 if not boundary.contains(Point(lng,lat)):raise RuntimeError('outside province '+a['id'])
 checked=n not in ('18','19')
 item={'id':a['id'],'name':a['name'],'lng':lng,'lat':lat,'datum':'WGS84','scope':role,'scopeNote':scope,'source':src,'coordUrl':('https://www.openstreetmap.org/'+src.split(' + ')[0].replace('OSM ','') if src.startswith('OSM ') else 'https://commons.wikimedia.org/wiki/'+src.split(':')[-1].split(' + ')[0].replace(' ','_') if src.startswith('Commons:') else 'https://www.openstreetmap.org/node/8433642909' if n=='19' else 'https://zh.wikipedia.org/wiki/'+src.split(':')[-1].split(' + ')[0].replace(' ','_')),'notes':notes,'checked':checked,'visitorCenterDistinct':True,'visitorCenter':{'point':[119.70251,49.459338],'role':'游客中心入口','source':'Commons File:莫尔格勒景区 游客中心入口 20250713.jpg','relationToPin':'不是地图观景代表点'} if n=='01' else None}
 coords.append(item)
save('data/coords.json',{'datum':'WGS84','status':'precise_object_evidence_except_two_region_points','items':coords,'rule':'camera, landscape representative, architecture and visitor center are distinct; unknown or regional locations never described as precise entrances.'})
photos={}
for a in base['attractions']:
 n=a['id'][-2:]
 chosen=[x for x in state.get(a['id'],[]) if choose[a['id']] in x['title'] and (R/x.get('file','')).is_file()]
 if not chosen:raise RuntimeError('photo missing '+n)
 x=dict(chosen[0]);x['artist']=clean(x['artist']);x['decoded_size']=x.get('decoded_size') or x.get('decodedSize');x['checked']=n not in ('18','19');x['review']='按同景点原始文件页、命名与地理对象核对；视觉检查按报告明示。';photos[a['id']]=x
save('data/selected.json',{'status':'nineteen_exact_named_photos_and_one_pending_permissions','items':list(photos.values()),'rule':'Photograph, source page, author and license are recorded. news-content image permission remains unconfirmed for station 19.'})
# photo 19 exact news original, permissions not presumed
u='https://grassland.china.com.cn/2020-11/10/content_41354959.html'
rec={'url':u,'author':'管永新（来源页面署名：中国网草原频道特约摄影师）','license':'授权未确认（未见开放许可声明）','licenseUrl':None,'confirmed':False}
try:
 req=urllib.request.Request(u,headers={'User-Agent':'NeimengguOfflineMap/1.0'})
 with urllib.request.urlopen(req,timeout=35) as f:b=f.read();rec['finalUrl']=f.geturl()
 (R/'research/raw/luanhe-source.html').write_bytes(b)
 from bs4 import BeautifulSoup
 s=BeautifulSoup(b,'html.parser');urls=[]
 for im in s.select('img[src]'):
  src=im.get('src','')
  if any(t in src.lower() for t in ['.jpg','.jpeg','.png']) and not any(t in src.lower() for t in ['logo','share','wx','code']):urls.append(urllib.parse.urljoin(rec['finalUrl'],src))
 rec['imageCandidates']=urls
 (R/'research/raw/luanhe-source-images.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8');print('NEWS_IMAGES',urls)
except Exception as e:rec['error']=repr(e);print('NEWS_ERROR',e)
save('research/luanhe-photo-attribution.json',rec)
# textual information does not state live fees or operating hours
facts=[]
for a in base['attractions']:
 c=next(v for v in coords if v['id']==a['id']);ph=photos.get(a['id'],{})
 facts.append({'id':a['id'],'reviewed':c['checked'],'summary':a['name']+'的地图标记采用'+c['scopeNote']+'。资料以已记录的真实地理对象和原始照片为依据。','highlights':[c['notes'],'本页呈现'+a['city']+'的实际地图代表点；摄影点不等同游客导航终。'],'tips':['长途跨区域出行，提前核实道路、天气与景区当日公告。','尊重边境、牧场、生态与文物保护规定，不进入未开放区域。'],'practical':{'hours':'以景区或管理机构当日公告为准；本图不作实时开放承诺。','ticket':'以景区当日公告为准；不列未经独立核实的费用。','bestSeason':'季节和植被随当年气候变化，请按目的地类型和天气规划。','transport':'本点是'+c['scopeNote']+'；实际导航应使用官方开放入口。','duration':'按路线、交通和当日开放安排预留，不作固定游玩时间承诺。'},'sources':[ph.get('page') or 'https://grassland.china.com.cn/2020-11/10/content_41354959.html',c['coordUrl']]})
save('data/facts.json',{'status':'20_recorded_18_precise_2_regional_pending','items':facts,'note':'Unknown operation details are qualified rather than fabricated.'})
# single source runtime payload (same scheme used by independent build)
osm=json.loads((R/'data/osm-wgs84.json').read_text(encoding='utf-8'))
allowed=['呼和浩特','包头','乌海','赤峰','通辽','鄂尔多斯','海拉尔','临河','集宁','乌兰浩特','锡林浩特','巴彦浩特']
cities=[{**x,'name':next(n for n in allowed if x['name'].startswith(n))} for x in osm['cities'] if any(x['name'].startswith(n) for n in allowed)]
seen=set();cities=[x for x in cities if not (x['name'] in seen or seen.add(x['name']))]
peaks=[x for x in osm['peaks'] if any(n in x['name'] for n in ['敖包圪垯','敖包疙瘩','贺兰山主峰'])]
( R/'data/display-osm.json').write_text(json.dumps({'cities':cities,'peaks':peaks,'lakes':osm.get('lakes',[])},ensure_ascii=False),encoding='utf-8')
print('cities',cities,'peaks',peaks,'lakes',len(osm.get('lakes',[])))
# boundary conversion original format
def rings(g):
 return g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
b=json.loads((R/'data/boundary-wgs84.json').read_text(encoding='utf-8'))
province=[];pref=[]
for f in b['features']:
 for poly in rings(f['geometry']):
  province.extend(poly)
 # municipal boundaries via exterior only reduces identical shared faces, source remains unchanged
 for poly in rings(f['geometry']):pref.append({'name':f['properties'].get('name'),'rings':[poly[0]]})
assets={}
for n,path in {'terrain':'data/derived/terrain.webp','normal':'data/derived/normal.png','mask':'data/derived/mask.png'}.items():p=R/path;assets[n]='data:'+('image/webp' if p.suffix=='.webp' else 'image/png')+';base64,'+base64.b64encode(p.read_bytes()).decode()
photoout={}
for a in base['attractions']:
 ph=photos.get(a['id']);
 if not ph:continue
 p=R/ph['file']
 with Image.open(p) as im:
  im=im.convert('RGB');im.thumbnail((1400,1100));bio=io.BytesIO();im.save(bio,format='JPEG',quality=86,optimize=True)
 photoout[a['id']]={'title':ph['title'].removeprefix('File:'),'artist':ph['artist'],'page':ph['page'],'license':ph['license'],'licenseUrl':ph.get('licenseUrl'),'licenceConfirmed':not '授权未确认' in ph.get('license',''),'sha256':ph['sha256'],'originalDecodedSize':ph['decoded_size'],'src':'data:image/jpeg;base64,'+base64.b64encode(bio.getvalue()).decode()}
R.joinpath('data/runtime-evidence.json').write_text(json.dumps({'province':province,'prefectures':pref,'photos':photoout,'assets':assets},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('runtime payload written')