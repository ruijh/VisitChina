# -*- coding: utf-8 -*-
# 只读本省资料、构建产物与实际HTML，禁止跨省回退。
import json, math, os, re
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
province = 'zhejiang'
def load(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8-sig') as f:
        return json.load(f)
data = load('build/data.json')
master = load('data/attractions.json')
research = {x['id']: x for x in load('research/coords.json')}
photos = load('photos/selected.json')
extract = open(os.path.join(ROOT, 'scripts', 'build_data.py'), encoding='utf-8').read()
block = extract[extract.index('def _tlat('):extract.index('# ---------------------------------------------------------------- 行政边界（转 WGS84）')]
ns = {'math': math}
exec(block, ns)
regions = []
for f in load('data/geo/' + province + '_full.json')['features']:
    g = ns['conv_geom'](f['geometry'])
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    shape = unary_union([Polygon(p[0], p[1:]).buffer(0) for p in polys]).buffer(0)
    regions.append((f['properties']['name'].removesuffix('市'), shape))
filename = os.path.join(ROOT, 'dist', province + '-3d-travel-map.html')
html = open(filename, encoding='utf-8').read()
external = re.findall(r"<(?:script|img|iframe)[^>]+src=[\"']https?://|<link[^>]+href=[\"']https?://", html, re.I)
marker = re.search(r'<script>\s*window\.__[A-Z]+_DATA__ = (.*?);\s*</script>', html, re.S)
issues, points = [], []
expected = len(master['order'])
if not marker:
    issues.append('HTML缺少全部内联数据')
    packed = None
else:
    packed = json.loads(marker.group(1))
for a in data['attractions']:
    cities = [name for name, shape in regions if shape.buffer(.0005).covers(Point(a['lng'], a['lat']))]
    if cities and not any(name in a['city'] for name in cities):
        issues.append(a['id'] + '城市字段与行政区不一致')
    if not cities:
        issues.append(a['id'] + '没有落入省内地级行政区')
    if not a['summary'] or len(a['highlights'])<3 or len(a['tips'])<3:
        issues.append(a['id'] + '介绍/看点/贴士不完整')
    ph = photos.get(a['id'], {})
    if not ph.get('checked') or (a['photo']['artist'], a['photo']['page'], a['photo']['license']) != (ph['artist'], ph['page'], ph['license']):
        issues.append(a['id'] + '照片署名与原选片证据不一致')
    if not a['coordSource'].startswith('http') or not a['coordNotes']:
        issues.append(a['id'] + '缺少来源或定位精度说明')
    if a['id'] in research and math.hypot(a['lat'] - research[a['id']]['lat'], a['lng'] - research[a['id']]['lng']) > .00002:
        issues.append(a['id'] + '与核验坐标不一致')
    points.append({'id':a['id'],'name':a['name'],'city':a['city'],'district':cities,'lat':a['lat'],'lng':a['lng'],'coordSource':a['coordSource'],'coordNotes':a['coordNotes'],'photoSource':a['photo']['page'],'artist':a['photo']['artist'],'license':a['photo']['license']})
if len(points) != expected or data['order'] != master['order'] or len({a['id'] for a in data['attractions']}) != expected:
    issues.append('站点数量、ID或顺序不合法')
if set(research) != {a['id'] for a in data['attractions']}:
    issues.append('核验坐标与20站ID不对应')
if external:
    issues.append('HTML存在运行时网络依赖')
if packed:
    for item in packed['attractions']:
        if not item['photo'].get('src', '').startswith('data:image/jpeg;base64,'):
            issues.append(item['id'] + '照片未内联')
    if not all(packed['assets'][x].startswith('data:image/') for x in ('terrain', 'normal', 'mask')):
        issues.append('贴图未完整内联')
report = {'province':province,'file':filename,'bytes':os.path.getsize(filename),'stationCount':len(points),'expectedStations':expected,'prefectureCount':len(regions),'topCityLabels':[c for c in data['cities'] if c['level']==1],'htmlRuntimeNetworkDependencies':external,'points':points,'passBeforeBrowser':not issues,'issues':issues}
json.dump(report, open(os.path.join(ROOT, 'research', 'output-audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(province, '成品数据/来源/地市/隔离检查', not issues, issues)
raise SystemExit(bool(issues))
