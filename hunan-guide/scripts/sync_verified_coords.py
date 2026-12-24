import json, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT,'data','attractions.json'),encoding='utf-8') as f:c=json.load(f)
with open(os.path.join(ROOT,'research','coords.json'),encoding='utf-8') as f:rows=json.load(f)
coords={x['id']:x for x in rows}
assert set(coords)==set(c['order'])
for a in c['attractions']:
 r=coords[a['id']]
 assert str(r.get('coordSource','')).startswith(('http://','https://'))
 a['lat']=r['lat'];a['lng']=r['lng'];a['coordSource']=r['coordSource'];a['coordNotes']=r.get('coordNotes') or r['notes']
path=os.path.join(ROOT,'data','attractions.json')
with open(path,'w',encoding='utf-8',newline='\r\n') as f:json.dump(c,f,ensure_ascii=False,indent=2)
print('wrote',path,'正式覆盖20站，来源与精度说明同步')
