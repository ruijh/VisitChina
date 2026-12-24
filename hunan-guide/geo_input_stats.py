# -*- coding: utf-8 -*-
import json
from pathlib import Path
root=Path(__file__).resolve().parent
s=json.loads((root/'research/geo-sources.json').read_text(encoding='utf-8'))
print('sourceKeys',list(s))
print('commonBbox',s['commonBbox'])
print('boundary',[(k,v['featureCount'],v['bytes'],v['downloadedAt']) for k,v in s['boundaries'].items()])
print('dem',[(k,s['dem'][k]) for k in ('zoom','x0','x1','y0','y1','tileCount','bytes','pixelWidth','pixelHeight','decodedRgbBytes','decodedFloat32MosaicBytes','downloadedAt')])
print('osmLayers',[(k,v['featureCount'],v['bytes']) for k,v in s['osm']['layers'].items()])
print('osmCache',s['osm']['tileCount'],s['osm']['cacheBytes'],s['osm']['downloadedAt'])
print('sixOsmJsonBytes',sum((root/'data/geo'/('osm_'+k+'.json')).stat().st_size for k in s['osm']['layers']))
print('coreFiles',sum(1 for p in (root/'data/geo').rglob('*') if p.is_file()),sum(1 for p in (root/'data/dem').rglob('*') if p.is_file()))
print('coreBytes',sum(p.stat().st_size for root2 in (root/'data/geo',root/'data/dem') for p in root2.rglob('*') if p.is_file()))
print('negativeProvinceSamples',s['dem']['validation']['belowZero'],s['dem']['validation']['belowMinus100'])
