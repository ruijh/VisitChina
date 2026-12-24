# -*- coding: utf-8 -*-
"""Audit data/attractions.json for stage 2 acceptance."""
import os, json, re, datetime, sys
from shapely.geometry import shape, Point
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WARN = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
PRACT = ['ticket','booking','hours','transport','bestSeason','duration']
d = json.load(open(os.path.join(BASE,'data','attractions.json'), encoding='utf-8'))
arr = d['attractions'] if isinstance(d, dict) else d
prov = shape(json.load(open(os.path.join(BASE,'data','boundary','shaanxi-province-wgs84.geojson'),encoding='utf-8'))['features'][0]['geometry'])
errs = []; rows = []
ids = [a.get('id') for a in arr]
if len(arr) != 20: errs.append('count=%d' % len(arr))
if len(set(ids)) != len(ids): errs.append('duplicate ids')
for a in arr:
    e = []
    sid = a.get('id')
    for k in ('id','name','city','county','objectKind','objectKindNote','summary','lat','lng','coordSource','coordPrecision','photo'):
        if not a.get(k): e.append('missing '+k)
    if not isinstance(a.get('highlights'), list) or len(a['highlights']) < 5: e.append('highlights<5')
    if not isinstance(a.get('tips'), list) or len(a['tips']) < 3: e.append('tips<3')
    if len(set(a.get('highlights', []))) != len(a.get('highlights', [])): e.append('dup highlights')
    hl = a.get('highlights', []); 
    if len(set(len(x) for x in hl)) < len(hl): pass
    pr = a.get('practical') or {}
    for k in PRACT:
        if not pr.get(k): e.append('practical.'+k+' empty')
    for k in ('ticket','booking','hours'):
        v = pr.get(k, '')
        if ('参考' not in v) and ('以官方当日公告为准' not in v): e.append(k+' lacks dynamic-official wording')
    src = a.get('sources') or []
    if len(src) < 2: e.append('sources<2')
    for s in src:
        u = s.get('url') if isinstance(s, dict) else s
        if not (isinstance(u, str) and re.match(r'^https?://', u)): e.append('bad source url')
    cs = a.get('coordSource') or {}
    if not re.match(r'^https?://', str(cs.get('url',''))): e.append('coordSource.url not http(s)')
    ph = a.get('photo') or {}
    if ph.get('usageConfirmed') is not False: e.append('photo.usageConfirmed not False')
    if ph.get('checked') is not False: e.append('photo.checked not False')
    if ph.get('checkedScope') is not None: e.append('photo.checkedScope not None')
    if ph.get('licenseWarning') != WARN: e.append('photo.licenseWarning mismatch')
    try:
        lat, lng = float(a.get('lat')), float(a.get('lng'))
        if not (105.0 <= lng <= 111.6 and 31.5 <= lat <= 39.9): e.append('coord outside Shaanxi bbox')
        if not prov.buffer(0.01).contains(Point(lng, lat)): e.append('coord outside province polygon')
    except Exception as ex: e.append('coord parse')
    if a.get('isLargeArea') and ('非精确入口' not in a.get('objectKindNote','')): e.append('large area lacks 非精确入口 note')
    if not str(a.get('coordPrecision','')).strip(): e.append('no coordPrecision')
    rows.append({'id': sid, 'name': a.get('name'), 'city': a.get('city'), 'objectKind': a.get('objectKind'), 'lat': a.get('lat'), 'lng': a.get('lng'), 'highlights': len(hl), 'tips': len(a.get('tips',[])), 'sources': len(src), 'errors': e})
    for x in e: errs.append('%s: %s' % (sid, x))
kinds = {}
for a in arr: kinds[a.get('objectKind','').split('/')[0]] = kinds.get(a.get('objectKind','').split('/')[0],0)+1
cities = {}
for a in arr: cities[a.get('city','')] = cities.get(a.get('city',''),0)+1
rep = {'generatedAt': datetime.datetime.now().isoformat(), 'stationCount': len(arr), 'uniqueIds': len(set(ids)), 'cities': cities, 'objectKinds': kinds, 'errorCount': len(errs), 'errors': errs, 'passed': len(errs)==0, 'rows': rows}
json.dump(rep, open(os.path.join(BASE,'research','audit-report.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('AUDIT passed=%s stations=%d errors=%d' % (rep['passed'], len(arr), len(errs)))
if errs: print('ERR', errs[:12])
for r_ in rows: print(' ', r_['id'], r_['name'], r_['city'], r_['objectKind'], r_['lat'], r_['lng'], 'H%d T%d S%d' % (r_['highlights'], r_['tips'], r_['sources']), 'OK' if not r_['errors'] else r_['errors'])
print('cities', cities)
