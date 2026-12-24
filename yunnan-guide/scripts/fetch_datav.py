# -*- coding: utf-8 -*-
"""Fetch Yunnan DataV boundaries (raw GCJ-02 bytes untouched) + manifest."""
import os, json, time, hashlib, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo')
RAW = os.path.join(GEO, 'raw')
CRAW = os.path.join(GEO, 'cities_raw')
for d in (GEO, RAW, CRAW): os.makedirs(d, exist_ok=True)
UA = 'YunnanTravelMapResearch/1.0 (independent local research)'

def fetch(url, tries=5, timeout=45):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                b = r.read(); ct = r.headers.get('Content-Type','')
            json.loads(b.decode('utf-8'))
            if len(b) < 200: raise ValueError('too small %d' % len(b))
            return b
        except Exception as e:
            last = e; time.sleep(1.2*(k+1))
    raise RuntimeError('fetch failed %s :: %s' % (url, last))

def sha(b): return hashlib.sha256(b).hexdigest()
def get(url, fp, rel):
    if os.path.exists(fp) and os.path.getsize(fp) > 200:
        b = open(fp,'rb').read(); via='cache'
    else:
        b = fetch(url); open(fp,'wb').write(b); via='download'
    return b, {'file': rel, 'url': url, 'bytes': len(b), 'sha256': sha(b), 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'via': via, 'coordSys': 'GCJ-02 raw bytes untouched'}

man = {'source':'https://geo.datav.aliyun.com/areas_v3/bound/', 'province':'云南省', 'adcode':'530000', 'items':[]}
for name in ('530000.json','530000_full.json'):
    b, rec = get('https://geo.datav.aliyun.com/areas_v3/bound/'+name, os.path.join(RAW,name), 'raw/'+name)
    man['items'].append(rec); print('province', name, len(b), rec['via'])
full = json.load(open(os.path.join(RAW,'530000_full.json'), encoding='utf-8'))
cities = [(str(f['properties'].get('adcode')), f['properties'].get('name')) for f in full['features']]
print('prefectures', len(cities), [c[1] for c in cities])
for ad, nm in cities:
    name = ad + '_full.json'; url = 'https://geo.datav.aliyun.com/areas_v3/bound/' + name
    try:
        b, rec = get(url, os.path.join(CRAW,name), 'cities_raw/'+name)
        rec.update({'adcode':ad,'name':nm}); man['items'].append(rec); print('  city', ad, nm, len(b), rec['via'])
    except Exception as e:
        man['items'].append({'file':'cities_raw/'+name,'adcode':ad,'name':nm,'url':url,'error':str(e)}); print('  FAIL', ad, nm, e)
man['fetchedAt'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
json.dump(man, open(os.path.join(GEO,'datav_manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('manifest items', len(man['items']))
