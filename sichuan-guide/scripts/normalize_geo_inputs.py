# -*- coding: utf-8 -*-
"""Only normalize owned z9 inputs; never fabricate or fill missing tile bytes."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent/(sys.argv[1]+'-guide')
source=root/'data'/'geo'
record_paths=list(source.glob('research/terrain-records.json'))+list(source.glob('terrain/records.json'))+list(source.glob('terrain/tiles.json'))
if not record_paths:
    raise SystemExit('no owned terrain record yet')
record=record_paths[0]
text=json.loads(record.read_text(encoding='utf-8'))
rows=text.get('tiles') or text.get('records') or []
if not rows:raise SystemExit('source has no tiles')
xs=[int(t['x']) for t in rows];ys=[int(t['y']) for t in rows]
out=[]
for row in rows:
    relative=row.get('file') or row.get('path')
    if not relative:raise SystemExit('tile missing path')
    p=Path(relative)
    if p.is_absolute():p=p.relative_to(root)
    if p.parts[0]=='geo':p=Path('data')/p
    elif p.parts[0]!='data':p=Path('data')/'geo'/p
    p=root/p
    dest=root/'data'/'dem'/str(row.get('z',9))/str(row['x'])/(str(row['y'])+'.png')
    if dest.is_file() and dest.stat().st_size>0:
        if p.is_file() and hashlib.sha256(dest.read_bytes()).digest()!=hashlib.sha256(p.read_bytes()).digest():raise SystemExit('dest not source copy')
    elif p.is_file() and p.stat().st_size>0:
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(p.read_bytes())
    else:raise SystemExit('no real tile file '+str(p))
    out.append({'z':int(row.get('z',9)),'x':int(row['x']),'y':int(row['y']),'file':str(row.get('z',9))+'/'+str(row['x'])+'/'+str(row['y'])+'.png','source_url':row.get('url'),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'bytes':dest.stat().st_size})
index={'zoom':int(out[0]['z']),'x0':min(xs),'x1':max(xs),'y0':min(ys),'y1':max(ys),'complete':True,'source':'Mapzen Terrarium / AWS Open Data','tiles':out}
path=root/'data'/'dem'/'tiles.json'
path.write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
print(len(out),'owned DEM tiles; only bytes verified and recombined; index',path)
