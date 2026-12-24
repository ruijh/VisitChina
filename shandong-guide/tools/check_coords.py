# -*- coding: utf-8 -*-
# 用 OSM Photon 交叉核验各景点坐标（与调研数据给出的 WGS84 坐标比对）
import json, math, os, time, urllib.parse, urllib.request

ROOT = r'E:\3D地图\shandong-guide'
UA = 'Shandong3DGuide/1.0 (offline travel guide build; python-urllib)'


def km(a, b):
    R = 6371.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def photon(q, lat, lon):
    params = urllib.parse.urlencode({'q': q, 'lat': lat, 'lon': lon, 'limit': 6})
    url = 'https://photon.komoot.io/api/?' + params
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception:
            time.sleep(2 * (i + 1))
    return None


def main():
    stops = []
    for fn in ('attractions_a.json', 'attractions_b.json'):
        stops += json.load(open(os.path.join(ROOT, 'research', fn), encoding='utf-8'))
    out = []
    for s in stops:
        best = None
        queries = [s['name'], s.get('nameEn') or s['name'], s['name'] + ' ' + s['city'].replace('市', '')]
        for q in queries:
            d = photon(q, s['lat'], s['lon'])
            time.sleep(1.0)
            feats = (d or {}).get('features') or []
            for feat in feats:
                c = feat['geometry']['coordinates']
                dist = km((s['lat'], s['lon']), (c[1], c[0]))
                if best is None or dist < best[0]:
                    props = feat['properties']
                    best = (dist, c[1], c[0], props.get('name'), props.get('osm_value'))
            if best and best[0] < 1.5:
                break
        row = {'id': s['id'], 'name': s['name'], 'lat': s['lat'], 'lon': s['lon'], 'city': s['city'], 'district': s['district']}
        if best:
            row['osm_km'] = round(best[0], 2)
            row['osm_lat'] = round(best[1], 5)
            row['osm_lon'] = round(best[2], 5)
            row['osm_name'] = best[3]
            row['osm_type'] = best[4]
        out.append(row)
        print(s['id'], s['name'], '->', (round(best[0], 2) if best else None), 'km', (best[3] if best else ''), flush=True)
    path = os.path.join(ROOT, 'data', 'coords_check.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
