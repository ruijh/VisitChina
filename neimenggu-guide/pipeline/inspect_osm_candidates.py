from pathlib import Path
import json
root=Path('E:/3D地图/neimenggu-guide')
a=json.loads((root/'research/raw/candidate-research.json').read_text(encoding='utf-8'))
for r in a['items']:
 print(r['id'], [ (e['osmId'],e['center'],e['tags'].get('name'),e['tags'].get('tourism') or e['tags'].get('natural') or e['tags'].get('historic') or e['tags'].get('waterway')) for e in r['osm'].get('elements',[])])
print('expanded_relevant')
b=json.loads((root/'research/raw/commons-expanded-search.json').read_text(encoding='utf-8'))
for r in b['items']:
 print(r['id'],r['query'], 'ERROR' if 'error' in r else '', [v['title'] for v in r['search'] if not any(x in v['title'].lower() for x in ['.pdf','.djvu','.svg','.webm','.png'])])
