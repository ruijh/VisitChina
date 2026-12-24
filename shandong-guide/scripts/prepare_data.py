# -*- coding: utf-8 -*-
import json,re,html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sel=json.loads((ROOT/'research/selection-and-licence-policy.json').read_text())['selected']
extra={
 'taishan':['南天门：十八盘尽端的门楼与盘道纵深感，辨识山顶路线转换点','唐摩崖：大观峰崖壁集中保存历代题刻，适合与玉皇顶分时段细看'],
 'qufu':['杏坛：孔庙中轴上纪念孔子讲学的亭式建筑','圣时门至奎文阁：观察孔庙层层递进的殿庭空间与碑亭'],
 'penglai':['天后宫：蓬莱阁古建筑群中的临海宫观与庭院','田横山栈道：沿海侧观察丹崖地貌，与不临水的阁区相对照'],
 'laoshan':['华严游览区：山海之间的古寺与海蚀地貌观察线','棋盘石：花岗岩石蛋风化形成的巨石形态，区分于人文宫观'],
 'baotu':['泺源堂：泉池北岸历史建筑，与观澜亭形成不同观泉视角','金线泉、柳絮泉：园内比较不同泉池形态和水纹，不把全园等同单一主泉'],
 'zhanqiao':['桥身回廊：观察长堤、栏杆与青岛湾两岸的历史岸线','回澜阁一层展陈：可了解栈桥历史沿革，具体开放以现场公告为准'],
 'badaguan':['宁武关路：海棠与历史街墙形成林荫步行体验','居庸关路：秋季银杏与沿街近现代建筑风貌相互映衬'],
 'beer':['糖化车间：老厂房内观察早期酿造设备与红砖工业空间','发酵池与包装展线：串联原料、发酵到成品包装的工艺脉络'],
 'liugongdao':['东泓炮台：岛东侧海防遗址，观察炮台与海岸射界关系','旗顶山炮台：在地势较高处回望威海湾与北洋防务格局'],
 'taierzhuang':['复兴楼：古城复兴广场周边识别抗战纪念与运河城镇重建主题','船形街：街区轮廓及滨河商铺是运河商贸城市的空间标本','天后宫：闽台商贸往来的宗教建筑遗存，区别于大战纪念场馆'],
 'qingzhou':['万年桥：横跨南阳河的古桥，与偶园街步行线形成空间联系','昭德古街：看老字号、回族聚居历史和传统生活仍在延续的街区','云门山：城外山体巨寿石刻属于另一处到访点，不与古城门混为一点'],
 'zhoucun':['今日无税碑：结合周村商业历史理解旧时税收政策','杨家大院：从宅院格局观察当地商贾生活与传统营造','瑞蚨祥等老字号：把丝绸贸易与沿街店铺建筑对应阅读'],
 'weifang':['民间工艺厅：比较风筝与年画、剪纸等地方工艺的材料和造型','世界风筝精品：按国家和地区辨析软翅、硬翅、板式等风筝类别','互动体验区：了解竹骨架扎制、裱糊和彩绘分工，需以当天活动为准'],
 'guangyue':['墩台十字券洞：从楼下观察古城街道交汇的通行格局','木构梁架与斗栱：辨识楼阁承重体系和层层出檐','清代匾额与碑刻：结合重修历史阅读楼内文字遗存'],
 'wanpingkou':['万平石：海滨广场地标，可与潮汐塔分别定位观察','沙雕与岸线：步行认识沙滩宽度及近岸地形，注意活动展区变化','婚拍海岸：防波堤与海湾背景构成区别于沙滩浴场的游憩空间','海上运动区：按管理方公示了解帆船等项目，不把景观代表点当上下船点'],
 'weishanhu':['微山岛：通过轮渡区分湖上岛屿与湖区湿地两类空间','微子文化苑：把湖景游线与微子历史陈列相互补充','铁道游击队纪念园：在湖区看抗战地方史，不与孔庙等内陆线路混淆','芦苇荡与千亩荷花：看植被、水面、洲滩所构成的湿地层次'],
 'qianfoshan':['历山院：观察舜文化与山中寺庙院落的关系','万佛洞：依现场开放观看近代石窟造像陈列，区别于千佛崖古迹','观音园：园林铺装与宗教造像构成山下另一条安静游线','山间盘道：不靠索道时逐段观察山体与城市天际线变化'],
 'xinhaoshan':['踏浪观景台：山下不同高度的青岛湾与德式建筑眺望位','连心桥：林木、山石和小桥形成小尺度园路体验','五龙潭喷泉：山脚山腰的园林水景点，与顶端旋转观景楼分明不同','青岛湾老城天际线：从高处辨析红瓦屋顶、海湾与远处栈桥方位'],
 'chengshantou':['秦代立石：结合始皇东巡传说理解海岸的人文叙事','国际灯塔：观察岬角通航环境，与祭海群雕分处观看','海蚀柱与礁石：沿合规游线看岩石受海浪侵蚀的岬角地貌','走天涯栈道：临海栈道串联岬角转折，强风时服从临时管控'],
 'yangjiabu':['木版套色年画：分辨刻版、分色套印、晾晒等制作环节','风筝扎制作坊：把骨架扎制与绘画装裱的工艺对应到实物','明代古槐与村落：在民俗展陈之外识别村庄生活空间','民俗展馆：对照传统节令、生活器具和木版年画的传播关系']}
book={
 '泰山':'通过泰山景区官方渠道查询实名分时预约；节假日、夜爬与索道分别核实。','曲阜三孔':'实名购票按三孔官方或属地公告办理；活动日先查开放区域。','崂山':'按太清、仰口、巨峰、北九水等游览线分别实名预约，观光车与索道另核实。','刘公岛':'轮渡受风浪影响，实名购票并按当天航班安排往返。','台儿庄古城':'官方渠道购票，演艺及摇橹船场次独立查询；城内住宿不等于无限次入园。','青岛啤酒博物馆':'博物馆实名分时预约或购票，品鉴场次以官方票务页为准。','趵突泉':'常规购票或按惠民证件入园，高峰期是否预约以景区公告为准。','微山湖':'湖区、微山岛、船票与具体展馆分属不同服务，分别确认是否需预约。','潍坊风筝博物馆':'免费不免票，按馆方要求预约；闭馆日与团队活动提前核实。','淄博':'','青岛':'','default':'通常无需对整条线路预约；小景点、演出、船车或免费展馆须分别查官方要求。'}
def booking(s):
 if s['name'] in book and book[s['name']]:return book[s['name']]
 if s['id'] in book and book[s['id']]:return book[s['id']]
 if '博物馆' in s['name']:return '免费场馆也可能需要实名预约；是否收费、预约及当日活动以馆方公告为准。'
 if '古城' in s['name'] or '大观园' in s['name']:return '街区开放与收费小景点、体验项目分别查询，勿以古街可进入推断全部展馆免预约。'
 return '通常无需对自然公共区域另行预约；建筑登临、游船、活动及内部小景点按运营方当天公示办理。'
def hours(s):
 if '博物馆' in s['name']:return '室内馆通常白天开放并安排定期闭馆日；以各馆最新入馆截止时间和临时公告为准。'
 if s['id'] in ['guangyue','zhoucun','qingzhou']:return '街区游逛与楼馆入内时段不同；日月季节及节假日安排以官方现场公告为准。'
 if s['id'] in ['wanpingkou','zhanqiao','badaguan']:return '公共户外空间可散步不等于内部建筑全天开放；潮汐、风浪及养护期间服从封闭管理。'
 if s['id']=='liugongdao':return '须同时核实入岛末班登船与返程末船，不把陆上开放时间当轮渡24小时运营。'
 if s['id']=='taishan':return '不同入口、夜爬、车站和索道时段分别公告；天气与检修可能临时停运。'
 if s['id']=='laoshan':return '按选定游览线分别查开闭园、观光车和索道最后发车时间。'
 return '常规以白天游览为宜；入园末班、内部楼阁或活动时刻随季节调整，以官方当天公示为准。'
def season(s):return s.get('bestTime', s.get('bestSeason','春秋两季，具体以天气为准')).replace('最佳','')+'（花期、候鸟、演出与水量受天气影响，不保证看到）'
rows=[]
for x in sum([json.loads((ROOT/f'research/attractions_{z}.json').read_text()) for z in ['a','b']],[]):
 if x['id'] not in sel:continue
 x={k:v for k,v in x.items() if k != 'photoQuery'}; season=x['bestTime']; del x['bestTime']; x['highlights']=x['highlights']+extra[x['id']];x['booking']=booking(x);x['hours']=hours(x);x['bestSeason']=season.replace('最佳','')+'（花期、候鸟等自然现象受天气影响，不保证看到）'
 x['ticket']+=' 票价描述仅为旧资料中的参考，不作固定收费承诺，请查官方当日价格、优待及联票范围。'
 x['factsSourceNote']='既有28站真实资料经字段独立拆分与看点补充；价格与动态营业信息采用非固定承诺。';x['sources']=[re.sub(r'^http://','https://',u) for u in x['sources']];rows.append(x)
media=json.loads((ROOT/'research/commons-current.json').read_text()); points={p['id']:p for p in json.loads((ROOT/'research/station-representative-points.json').read_text())}
for x in rows:
 x['point']=points[x['id']];x['photoMeta']=next(m for m in media if m['id']==x['id'])
(ROOT/'data/stations-20.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8');print('stations',len(rows),'highlights',min(len(x['highlights']) for x in rows),'tips',min(len(x['tips']) for x in rows),'fields',all(all(x.get(k) for k in ['ticket','booking','hours','transport','bestSeason','duration','point','photoMeta']) for x in rows))
