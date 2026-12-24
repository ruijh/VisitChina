
import urllib.request, json
def fetch(u, n=100000):
    req = urllib.request.Request(u, headers={'User-Agent':'henan-guide-research/1.0'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read(n)
tj = json.loads(fetch('https://tiles.openfreemap.org/planet', 200000))
print('TILEJSON keys:', list(tj.keys()))
print('tiles:', tj.get('tiles'))
print('maxzoom:', tj.get('maxzoom'), 'minzoom:', tj.get('minzoom'), 'bounds:', tj.get('bounds'))
print('vector_layers:', [l.get('id') for l in tj.get('vector_layers', [])])
d = json.loads(fetch('https://geo.datav.aliyun.com/areas_v3/bound/410000_full.json', 3000000))
print('410000_full type:', d.get('type'), 'features:', len(d['features']))
for f in d['features']:
    p = f['properties']
    g = f['geometry']
    print(' ', p.get('adcode'), p.get('name'), g['type'], p.get('childrenNum'), 'center', p.get('center'))
