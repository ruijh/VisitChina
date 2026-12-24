# -*- coding: utf-8 -*-
import os, json, urllib.request, urllib.parse
RES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'research')
q = '[out:json][timeout:40];(nwr["name"~"东郊椰林|椰林|东寨港|红树林"](18.1,108.5,20.3,111.3););out center tags 80;'
for host in ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']:
    try:
        req = urllib.request.Request(host, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'HainanTravelMapResearch/1.0'})
        with urllib.request.urlopen(req, timeout=70) as r: j = json.loads(r.read().decode('utf-8'))
        json.dump({'url': host, 'query': q, 'elements': j.get('elements', [])}, open(os.path.join(RES, 'overpass_extra.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        for e in j.get('elements', []):
            t = e.get('tags', {}); c = e.get('center') or {'lat': e.get('lat'), 'lon': e.get('lon')}
            print(e['type'], e['id'], t.get('name'), '|', t.get('name:en'), '|', t.get('tourism') or t.get('leisure') or t.get('natural') or t.get('place') or t.get('boundary'), '|', round(c.get('lat', 0), 5), round(c.get('lon', 0), 5))
        break
    except Exception as ex:
        print('FAIL', host, str(ex)[:120])
