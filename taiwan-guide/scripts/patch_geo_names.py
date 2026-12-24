from pathlib import Path
p=Path(__file__).with_name('prepare_geo.py')
s=p.read_text(encoding='utf-8')
s=s.replace('def wgs(lon,lat):\n    wlon,wlat=lon,lat', 'def wgs(lon,lat):\n    wlon,wlat=lon,lat')
s=s.replace('for c in city_candidates:\n    is_taipei=any(n in ("臺北","台北","Taipei") for n in c["names"])\n    ok=(121.3<c["lon"]<121.8 and 24.8<c["lat"]<25.3) if is_taipei else True\n    checks.append({**c,"pass":ok})',
'''for target,(lo0,lo1,la0,la1) in {"台北":(121.3,121.8,24.8,25.3),"高雄":(120.1,120.6,22.4,22.9),"台中":(120.3,120.9,23.9,24.4)}.items():
    candidates=[c for c in city_candidates if target in c["names"] and c["class"] in ("city","town")]
    assert candidates,("OSM city missing",target,city_candidates)
    for c in candidates:
        c["pass"]=lo0<c["lon"]<lo1 and la0<c["lat"]<la1 and p.buffer(1e-8).contains(shape(next(f["geometry"] for f in layers["place"] if f["properties"].get("name")==target and f["geometry"]["type"]=="Point")))
        checks.append({"target":target,**c})''')
s=s.replace('pr[f"names"]=list(dict.fromkeys([pr.get(k) for k in ("name","name:zh","name:en","name:zh-Hant") if pr.get(k)]))', '')
p.write_text(s,encoding='utf-8',newline='\n')
