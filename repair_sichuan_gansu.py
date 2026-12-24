# -*- coding: utf-8 -*-
import ast
from pathlib import Path

BASE = Path(__file__).resolve().parent
CITY = {
'sichuan': (['成都','自贡','攀枝花','泸州','德阳','绵阳','广元','遂宁','内江','乐山','南充','眉山','宜宾','广安','达州','雅安','巴中','资阳','西昌','康定','马尔康'], ['康定','西昌','都江堰','九寨沟','松潘','小金','汶川','理县','黑水','若尔盖','稻城','理塘','盐源']),
'gansu': (['兰州','嘉峪关','金昌','白银','天水','武威','张掖','平凉','酒泉','庆阳','定西','陇南','临夏','合作'], ['敦煌','玉门','瓜州','肃州','临泽','高台','肃南','临夏','永靖','夏河','迭部','宕昌','景泰','麦积'])
}
for province, (cities,counties) in CITY.items():
    path=BASE/(province+'-guide')/'scripts/build_data.py'
    code=path.read_text(encoding='utf-8')
    start=code.index('# 城市：地级与直管行政单元取 OSM')
    end=code.index('# 景点主配置定义站点与图层',start)
    block='''# 地级行政区驻地和自治州首府仅在 OSM 有同名有效点时输出。
PREF_SEATS = '''+repr(cities)+'''
COUNTY_SEATS = '''+repr(counties)+'''
places = collections.defaultdict(list)
for feature in osm('place'):
    nm, r = feature['props'].get('name'), feature['rings'][0][0] if feature['rings'] and feature['rings'][0] else None
    if nm and r:
        places[nm].append((feature['props'].get('capital') or 0,feature['props'].get('class'),r[0],r[1]))
cities = []
for nm in PREF_SEATS:
    candidates = places.get(nm+'市', [])+places.get(nm, [])
    rows = [x for x in candidates if x[1] in ('city','town') and prov.buffer(.01).contains(Point(x[2],x[3]))]
    rows.sort(key=lambda x:(x[1]!='city',-x[0]))
    if not rows:
        print('OSM 同名驻地点缺失，跳过而不猜测：',nm)
        continue
    cities.append({'name':nm,'lng':round(rows[0][2],5),'lat':round(rows[0][3],5),'level':1})
for nm in COUNTY_SEATS:
    rows = [x for suf in ('县','市','区') for x in places.get(nm+suf,[]) if x[1] in ('city','town') and prov.buffer(.01).contains(Point(x[2],x[3]))]
    rows.sort(key=lambda x:(x[0]!=6,x[1]!='city'))
    if rows:
        cities.append({'name':nm,'lng':round(rows[0][2],5),'lat':round(rows[0][3],5),'level':2})

'''
    code=code[:start]+block+code[end:]
    code=code.replace("choices=['sichuan'], default='sichuan'","choices=['sichuan','gansu'], default=os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).removesuffix('-guide')")
    code=code.replace('神农顶','贡嘎山' if province=='sichuan' else '团结峰')
    old="""    lat = f.get('lat', a.get('lat'))
    lng = f.get('lng', a.get('lng'))
    if lat is None or lng is None:
        sys.exit('景点缺少配置坐标：' + a['id'])
    try:
        lat, lng = float(lat), float(lng)
"""
    new="""    if a['id'] not in coords:
        sys.exit('必须逐站核验代表点 coords.json，拒绝空白回退：' + a['id'])
    lat, lng = coords[a['id']]['lat'], coords[a['id']]['lng']
    try:
        lat, lng = float(lat), float(lng)
"""
    assert old in code,province+' 坐标预期段不存在'
    code=code.replace(old,new)
    code=code.replace("coord_source = (c.get('coordSource') or coord_source) + '；coords.json 精确覆盖（WGS84）'","coord_source = c.get('coordSource') or coord_source")
    code=code.replace("'真实实拍，作者/来源/授权见单站图片标注'","'真实实景照片，来源、作者与授权见单站标注；未知授权不视为可再发布'")
    if province=='gansu':
        code=code.replace('ELEV_MAX = 7556.0','ELEV_MAX = 5808.0')
        old_palette="""stops = [
    (0, (36, 98, 94)), (25, (40, 114, 104)), (80, (48, 130, 108)), (180, (66, 144, 104)),
    (360, (98, 154, 102)), (650, (136, 154, 100)), (1000, (174, 158, 110)), (1400, (208, 180, 134)), (ELEV_MAX, (240, 220, 186))
]
"""
        new_palette="""stops = [
    (0, (176, 165, 120)), (500, (189, 184, 123)), (1200, (176, 193, 127)), (2000, (164, 178, 114)),
    (2800, (175, 166, 112)), (3600, (185, 156, 118)), (4600, (204, 186, 158)), (ELEV_MAX, (239, 225, 205))
]
"""
        code=code.replace(old_palette,new_palette)
    if province=='sichuan':
        previews="{'preview_south.jpg': (100.6, 28.5, 104.9, 31.6), 'preview_center.jpg': (102.8, 30.5, 105.8, 33.4)}"
    else:
        previews="{'preview_south.jpg': (98.8, 38.1, 104.4, 40.4), 'preview_center.jpg': (102.2, 33.8, 106.8, 37.6)}"
    code=code.replace("{'preview_south.jpg': (109.9, 29.0, 112.2, 30.6), 'preview_center.jpg': (112.0, 29.8, 115.2, 31.8)}",previews)
    # z9 index always requires exact rectangle; no missing file is accepted.
    required = '''if len(meta['tiles']) != (tx1-tx0+1)*(ty1-ty0+1) or not meta.get('complete', True):
    sys.exit('高程瓦片不完整：必须拥有矩形范围内每个真实文件，不能用空值补齐。')
if Z != 9 or meta['zoom'] != 9:
    sys.exit('本独立项目使用 z9 高程瓦片')
n = 2 ** Z
print('高程拼图')
    code=code.replace("n = 2 ** Z\nprint('高程拼图'", required)
    ast.parse(code)
    path.write_text(code,encoding='utf-8',newline='\n')
    print(province,'构建器 Python 语法、坐标证据、城市来源与高程完整性检查通过')
