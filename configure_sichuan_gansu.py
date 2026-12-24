# -*- coding: utf-8 -*-
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent / (sys.argv[1] + '-guide')
PROVINCE = ROOT.name.removesuffix('-guide')
if PROVINCE not in ('sichuan', 'gansu'):
    raise SystemExit('只接受 sichuan-guide / gansu-guide')

def load(rel):
    with (ROOT / rel).open(encoding='utf-8-sig') as f:
        return json.load(f)

def dump(rel, value):
    with (ROOT / rel).open('w', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)

sites = load('research/site-requirements.json')['sites' if PROVINCE == 'sichuan' else 'items']
fact_rows = {r['id']: r for r in load('research/facts.json')['items']}
rows = []
for site in sites:
    sid = site['id']
    fact = fact_rows[sid]
    row = {'id': sid, 'name': site.get('name_zh') or fact.get('name_zh'),
        'tier': fact.get('tier') or 'B', 'city': fact.get('city', ''),
        'lat': fact.get('lat'), 'lng': fact.get('lng')}
    rows.append(row)
if len(rows) != 20 or len({r['id'] for r in rows}) != 20 or any(not r['name'] for r in rows):
    raise SystemExit('站点主配置不完整，终止')
tiers = {
    'S': {'label': '世界级景观', 'desc': '四川名片' if PROVINCE == 'sichuan' else '丝路名片', 'color': '#ffc84e'},
    'A': {'label': '山水与人文', 'desc': '重点推荐', 'color': '#51c8ff'},
    'B': {'label': '深度探访', 'desc': '在地文化', 'color': '#ff80be'},
}
if PROVINCE == 'sichuan':
    for row in rows:
        if row['id'] in {'jiuzhai', 'emei', 'dujiangyan', 'yading', 'huanglong', 'leshan', 'sanxingdui', 'siguniang'}: row['tier'] = 'S'
        elif row['id'] in {'qingcheng', 'panda', 'wuhou', 'lugu', 'gongga', 'rergai', 'eer'}: row['tier'] = 'A'
        else: row['tier'] = 'B'
else:
    for row in rows:
        if row['id'] in {'mogao', 'mingsha', 'yadan', 'jiayuguan', 'zhangye', 'bingling', 'maiji'}: row['tier'] = 'S'
        elif row['id'] in {'yangguan', 'yumen', 'mati', 'wuwei_leitai', 'yellow_stone', 'gansu_museum', 'kongtong', 'labrang', 'zhagana'}: row['tier'] = 'A'
        else: row['tier'] = 'B'
dump('data/attractions.json', {'attractions': rows, 'order': [r['id'] for r in rows], 'tiers': tiers})
print(PROVINCE, '配置', len(rows), '站；正式构建仍要求 coords.json 覆盖代表点并核验。')
