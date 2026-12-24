# -*- coding: utf-8 -*-
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda *p: os.path.join(ROOT, *p)
pe = json.load(open(R('research', 'peitian.json'), encoding='utf-8'))
# facts
fp = R('research', 'facts.json'); facts = json.load(open(fp, encoding='utf-8'))
items = [x for x in facts['items'] if x['id'] != 'jiulihu']
if not any(x['id'] == 'peitian' for x in items):
    items.append({k: pe[k] for k in ['id','name','city','county','tier','objectKind','level','summary','highlights','tips','practical','sources','lat','lng','coordSource','coordNotes']})
# keep order: replace jiulihu position with peitian
order_ids = [x['id'] for x in facts['items']]
new_ids = ['peitian' if i == 'jiulihu' else i for i in order_ids]
by = {x['id']: x for x in items}
facts['items'] = [by[i] for i in new_ids]
json.dump(facts, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# attractions
ap = R('data', 'attractions.json'); attr = json.load(open(ap, encoding='utf-8'))
attr['attractions'] = [x for x in attr['attractions'] if x['id'] not in ('jiulihu', 'peitian')]
attr['attractions'].append({'id':'peitian','name':pe['name'],'tier':pe['tier'],'city':pe['city'] + ' ' + pe['county'],'lng':pe['lng'],'lat':pe['lat'],'coordSource':pe['coordSource'],'coordNotes':pe['coordNotes'],'objectKind':pe['objectKind']})
attr['order'] = ['peitian' if i == 'jiulihu' else i for i in attr['order']]
json.dump(attr, open(ap, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
# coords
cp = R('research', 'coords.json'); coords = json.load(open(cp, encoding='utf-8'))
coords = [c for c in coords if c['id'] not in ('jiulihu', 'peitian')]
coords.append({'id':'peitian','lat':pe['lat'],'lng':pe['lng'],'coordSource':pe['coordSource'],'coordNotes':pe['coordNotes']})
json.dump(coords, open(cp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# station-plan record
sp = R('research', 'station-plan.json'); plan = json.load(open(sp, encoding='utf-8'))
if not any(s['id'] == 'peitian' for s in plan['stations']):
    for s in plan['stations']:
        if s['id'] == 'jiulihu':
            s['id'] = 'peitian'; s['name'] = '培田古村'; s['cats'] = ['Peitian']; s['wiki'] = ['培田村']; s['kw'] = ['培田','peitian']
    plan['replacedStations'] = [{'id':'jiulihu','name':'仙游九鲤湖','reason':'Commons 仅有的标注“九鲤湖”文件经多模态看图核验实为太姥山/九鲤溪（张冠李戴）；其余候选均为仙游县城无关街景，无可用真实实景照片，故替换为已有优质开放许可实景的培田古村。淘汰记录见 photos/candidates/jiulihu 与 photos/vision-evidence.json。'}]
json.dump(plan, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('APPLIED', [x['id'] for x in facts['items']][-5:], len(facts['items']), len(attr['order']), len(coords))