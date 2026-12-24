# -*- coding: utf-8 -*-
"""Fail on missing, changed or syntactically invalid inputs; never infer pass from counts."""
from pathlib import Path
from PIL import Image
import json,hashlib
root=Path(__file__).resolve().parents[1]
def load(path):return json.loads((root/path).read_text(encoding='utf-8'))
def digest(path):return hashlib.sha256((root/path).read_bytes()).hexdigest()
ids=set(load('data/attractions.json')['order'])
coords=load('research/coords.json')['items'];photos=load('photos/selected.json')['items']
assert len(ids)==len(coords)==len(photos)==20
assert ids=={p['id'] for p in coords}=={p['id'] for p in photos}
for uid in sorted(ids):
    c=next(x for x in coords if x['id']==uid)
    p=next(x for x in photos if x['id']==uid)
    assert c['coordSource'].startswith('https://') and c.get('type') and c.get('notes')
    assert c['checked'] and 110.1<=c['lng']<=114.6 and 34.4<=c['lat']<=40.7
    assert p['checked'] and p['source_verified'] and p['page'].startswith('https://')
    assert p['artist'] and p['license'] and '<a ' not in p['artist']
    assert p['license_url'] or '未证实' in p['license']
    assert p['file']==uid+'.jpg' and not p.get('source_bad')
    with Image.open(root/'photos/final'/p['file']) as im:
        assert im.format=='JPEG';assert list(im.size)==p['decoded_size'];im.load()
    assert digest('photos/final/'+p['file'])==p['sha256']
    if uid=='shanxi_09':
        assert p['title']=='File:20250605 Tianxian Men.jpg' and p['artist']=='Yumeto'
        assert '20250605_Tianxian_Men.jpg' in p['file_url']
        assert p['sha256']=='0eaa3b9b45e7bc642a4e08e1fdaa16240340271667e693224719c112f913a32a'
    if uid=='shanxi_16':assert '未证实' in p['license'] and '未证实' in p['note']
dem=load('data/dem/tiles.json')
assert dem['complete'] and dem['zoom']==9 and len(dem['tiles'])==dem['expected']==84
assert {t['x'] for t in dem['tiles']}==set(range(412,419))
assert {t['y'] for t in dem['tiles']}==set(range(192,204))
for t in dem['tiles']:
    path=Path('data/dem')/t['file']
    with Image.open(root/path) as im:
        assert im.format=='PNG' and im.size==(256,256);im.load()
    assert digest(path)==t['sha256']
ofm=load('research/osm-decode-validation.json')
assert ofm['complete'] and ofm['count']==ofm['expected']==299
assert ofm['bounds']=={'x0':825,'x1':837,'y0':385,'y1':407} and ofm['zoom']==10
index=load('data/geo/osm/tiles.json')
assert len(index['tiles'])==index['expected']==299 and index['complete']
for t in index['tiles']:
    assert t['z']==10 and (root/'data/geo/osm'/t['file']).is_file()
    assert digest(Path('data/geo/osm')/t['file'])==t['sha256']
mf=load('data/geo/datav_original_manifest.json')
assert mf['adcode']==140000 and mf['datum'].startswith('GCJ-02')
assert len(mf['features'])==11 and all(x['feature_count']>0 for x in mf['features'])
for key in ('shanxi_full.json','shanxi_outline.json'):
    assert digest('data/geo/'+key)==mf[key]['sha256']
for pref in mf['features']:
    path=Path('data/geo')/('pref_'+str(pref['adcode'])+'.json')
    assert digest(path)==pref['sha256']
    data=load(path)
    assert len(data['features'])==pref['feature_count']
    for f in data['features']:assert f['properties']['adcode']!=140000
assert load('build/data.json')['attractions'][8]['photo']['title']=='File:20250605 Tianxian Men.jpg'
report={'pass':True,'province':'山西省','adcode':140000,'validated':{'station_coordinates':len(ids),'unique_real_JPEG':20,'Mapzen_z9':84,'OpenFreeMap_z10':299,'DataV_prefectures':11,'original_hashes':'verified','exact_Tianxian_Men':True,'Baquan_license_unverified':True},'coord_sources':[{'id':p['id'],'type':p['type'],'source':p['coordSource']} for p in coords]}
(root/'research/input-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report['validated'],ensure_ascii=False,indent=2))
