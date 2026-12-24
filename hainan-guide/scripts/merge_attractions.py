# -*- coding: utf-8 -*-
"""Merge 5 station content chunks -> data/attractions.json, attach photo placeholders + license warning, validate."""
import os, json, time, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'research')
WARN = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
def photo_placeholder():
    return {'file': None, 'sourcePage': None, 'author': None, 'license': None, 'licenseUrl': None, 'sha256': None,
            'width': None, 'height': None, 'naturalWidth': None, 'usageConfirmed': False, 'licenseWarning': WARN,
            'checked': False, 'checkedScope': None, 'checkedAt': None}
stations = []
for i in range(1, 6):
    stations.extend(json.load(open(os.path.join(RES, 'stations_%02d.json' % i), encoding='utf-8')))
PRAC = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration']
errs = []
ids = set()
for s in stations:
    sid = s['id']
    if not s.get('booking'): s['booking'] = s['practical'].get('booking', '')
    if sid in ids: errs.append('%s duplicate id' % sid)
    ids.add(sid)
    for k in ['name', 'tier', 'city', 'county', 'lat', 'lng', 'objectKind', 'coordSource', 'coordNotes', 'level', 'summary', 'booking']:
        if k not in s or s[k] in (None, ''): errs.append('%s missing %s' % (sid, k))
    if not (18.1 <= s['lat'] <= 20.2 and 108.5 <= s['lng'] <= 111.2): errs.append('%s coord out of Hainan island bbox' % sid)
    if len(s['highlights']) < 5 or len(set(s['highlights'])) != len(s['highlights']): errs.append('%s highlights<5 or dup' % sid)
    if len(s['tips']) < 3: errs.append('%s tips<3' % sid)
    for k in PRAC:
        v = s['practical'].get(k, '')
        if not v: errs.append('%s practical.%s empty' % (sid, k))
    for k in ['ticket', 'booking', 'hours']:
        v = s['practical'].get(k, '') + s.get('booking', '')
        if '参考' not in v or '官方' not in v or '为准' not in v: errs.append('%s dynamic phrasing missing in %s' % (sid, k))
    if '大范围景区' in s['objectKind'] and not ('非' in s['coordNotes'] and ('入口' in s['coordNotes'] or '米级' in s['coordNotes'])): errs.append('%s large-area non-precise note missing' % sid)
    ok_src = [u for u in s['sources'] if re.match(r'^https?://', u)]
    if len(ok_src) < 2: errs.append('%s sources<2 http(s)' % sid)
    s['photo'] = photo_placeholder()
out = {'provinceId': 'hainan', 'province': '海南省', 'coordinateSystem': 'WGS-84', 'count': len(stations),
       'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'licenseWarning': WARN,
       'licensePolicy': 'checked=true 仅表示照片视觉/位置/元数据核验，不表示商业或公开分发授权；未确认开放许可的站点必须持续显示许可警示。',
       'coordinatePolicy': '代表点 WGS-84；大范围景区仅表示范围大致位置，不宣称精确入口或米级导航。',
       'stations': stations}
json.dump(out, open(os.path.join(ROOT, 'data', 'attractions.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
audit = {'generatedAt': out['generatedAt'], 'count': len(stations), 'ids': [s['id'] for s in stations], 'errors': errs, 'passed': not errs,
         'objectKinds': {s['id']: s['objectKind'] for s in stations},
         'coords': {s['id']: [s['lng'], s['lat']] for s in stations},
         'fieldCompleteness': {s['id']: {'highlights': len(s['highlights']), 'tips': len(s['tips']), 'practical': len([k for k in PRAC if s['practical'].get(k)]), 'sources': len(s['sources'])} for s in stations}}
json.dump(audit, open(os.path.join(RES, 'attractions_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('count', len(stations), 'errors', len(errs), 'passed', not errs)
for e in errs[:10]: print(' ERR', e)
print('ids', ','.join(s['id'] for s in stations))
