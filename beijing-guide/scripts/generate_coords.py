# json literal generator for Beijing coordinate evidence
import json
from pathlib import Path
rows=[
('beijing_01',116.39111111111,39.9125,'午门建筑/唯一参观入口','https://commons.wikimedia.org/wiki/Category:Meridian_Gate_(Forbidden_City)','午门建筑本体，故宫官网证明唯一观众入口，非游客中心'),
('beijing_02',115.989852,40.35461,'八达岭关城长城本体代表点','https://commons.wikimedia.org/wiki/Category:Great_Wall_of_China_in_Badaling','八达岭关城长城本体，不是水关、公交站或游客中心'),
('beijing_03',116.5619,40.4380167,'慕田峪长城区域代表点','https://commons.wikimedia.org/wiki/Category:Great_Wall_of_China_at_Mutianyu','分类地图实际点40.4380167,116.5619，非精确检票入口'),
('beijing_04',116.2739583,39.9989556,'佛香阁建筑本体','https://commons.wikimedia.org/wiki/Category:Tower_of_Buddhist_Incense','分类坐标39°59′56.24″N116°16′26.25″E，万寿山建筑非园区入口'),
('beijing_05',116.40678,39.88192,'祈年殿建筑本体','https://commons.wikimedia.org/wiki/Category:Hall_of_Prayer_for_Good_Harvests','建筑本体，非遗存/门区或圜丘'),
('beijing_06',116.391392,39.904567,'城市公共广场代表点','https://commons.wikimedia.org/wiki/Category:Tiananmen_Square','分类Kartographer点，公共广场非天安门城楼或国博'),
('beijing_07',116.39652,39.92565,'景山山顶万春亭','https://www.wikidata.org/wiki/Q204937','万春亭对象，非故宫御花园同名亭'),
('beijing_08',116.38474,39.92506,'北海琼华岛白塔','https://www.wikidata.org/wiki/Q1073397','北海白塔，非妙应寺白塔'),
('beijing_09',116.379862,39.936636,'恭王府建筑群','https://commons.wikimedia.org/wiki/Category:Prince_Gong_Mansion','分类实体点，非什刹海游客中心'),
('beijing_10',116.41091666667,39.947086111111,'雍和宫寺院建筑','https://commons.wikimedia.org/wiki/Category:Yonghe_Temple','分类Kartographer点，非国子监/孔庙'),
('beijing_11',116.395,39.90361111111111,'国博建筑本体','https://commons.wikimedia.org/wiki/Category:National_Museum_of_China','广场东侧博物馆，非天安门广场本体'),
('beijing_12',116.336,39.905,'首都博物馆本馆','https://commons.wikimedia.org/wiki/Category:Capital_Museum','复兴门外大街本馆，非通州东馆'),
('beijing_13',116.3058,40.0100,'大水法遗址本体','https://commons.wikimedia.org/wiki/Category:Dashuifa_and_Yuanyingguan','西洋楼遗址内的大水法，不是远瀛观或门区'),
('beijing_14',116.19194444,39.990997222222,'香炉峰山顶点','https://commons.wikimedia.org/wiki/Category:Fragrant_Hills','分类地图香山顶坐标，非公园东门'),
('beijing_15',116.3969,39.9915,'国家体育场建筑','https://commons.wikimedia.org/wiki/Category:Beijing_National_Stadium','奥林匹克公园内鸟巢，非公园总入口'),
('beijing_16',116.2964,40.2636,'明定陵陵园代表点','https://commons.wikimedia.org/wiki/Category:Dingling_Tomb_of_the_Ming_Dynasty','明定陵非明长陵或清东陵定东陵'),
('beijing_17',116.06944,40.2888888,'居庸关长城本体代表点','https://commons.wikimedia.org/wiki/Category:Great_Wall_of_China_at_Juyongguan','关城区域实体点，非云台/水关/八达岭'),
('beijing_18',115.9299,39.6878,'遗址博物馆建筑','https://www.wikidata.org/wiki/Q699371','遗址博物馆建筑，区别于洞穴/考古地点'),
('beijing_19',117.2702,40.6515,'古北水镇景区代表点','https://commons.wikimedia.org/wiki/Category:Gubei_Water_Town','分类地图点，辜北水镇非司马台长城'),
('beijing_20',116.7108,39.8795,'大运河博物馆建筑','https://commons.wikimedia.org/wiki/Category:The_Grand_Canal_Museum_of_Beijing','分类地图点，区别于城镇游客中心')
]
out={'crs':'WGS84','coordinate_semantics':'指定建筑用建筑代表点；公共景区/城市广场用全域代表点，绝不把实体中心说成入口','items':[]}
for station in json.loads((Path(__file__).resolve().parents[1]/'data'/'attractions.json').read_text(encoding='utf-8'))['attractions']:
 r=next(r for r in rows if r[0]==station['id'])
 out['items'].append({'id':r[0],'lng':r[1],'lat':r[2],'objectKind':r[3],'coordSource':r[4],'notes':r[5],'city':station['city']})
(Path(__file__).resolve().parents[1]/'research'/'coords.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
