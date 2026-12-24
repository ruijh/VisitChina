import json
from pathlib import Path
from collections import Counter
p=Path(r'E:\3D地图\gansu-guide\data\geo\osm_water.json')
fs=json.loads(p.read_text(encoding='utf8'))['features']
def shape(g):
    if not isinstance(g,list):return 0
    n=0
    for v in g:
        if isinstance(v,list) and len(v)>=2 and isinstance(v[0],(int,float)):n+=1
        elif isinstance(v,list):n+=shape(v)
    return n
invalid=[]
for index,f in enumerate(fs):
    r=f.get('rings')
    total=shape(r) if isinstance(r,list) else 0
    if not r or any(isinstance(v,list) and len(v)==0 for v in r):invalid.append((index,f['type'],total,str(r)[:500],str(f.get('geometry'))[:250]))
print('bad_elements',len(invalid));print(*invalid,sep='\n')