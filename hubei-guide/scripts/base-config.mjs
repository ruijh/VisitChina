import fs from 'node:fs';process.chdir('E:/3D地图/hubei-guide');
let s=fs.readFileSync('scripts/build_data.py','utf8')
.replace('RELIEF = 12.5', 'RELIEF = 12.0')
.replace("BBOX = dict(lng0=113.4, lng1=118.7, lat0=24.25, lat1=30.15)","BBOX = dict(lng0=108.35, lng1=116.15, lat0=28.9, lat1=33.45)")
.replace('CENTER_LAT, SCALE = 27.0, 16.0','CENTER_LAT, SCALE = 31.05, 19.0')
.replaceAll('jiangxi-guide','hubei-guide').replaceAll('江西','湖北').replaceAll('jiangxi_full','hubei_full').replaceAll('jiangxi_outline','hubei_outline')
.replaceAll("for fn in ('facts_huangshan.json', 'facts_wannan.json', 'facts_hefei.json'):","for fn in ('research/facts.json',):");
const a=s.indexOf('PREF_SEATS ='),b=s.indexOf('facts = {}',a);if(a>=0){s=s.slice(0,a)+"PREF_SEATS=['武汉','黄石','十堰','宜昌','襄阳','鄂州','荆门','孝感','荆州','黄冈','咸宁','随州','恩施']\nCOUNTY_SEATS=['房县','钟祥', '枝江','宜都','赤壁','麻城','大冶','英山','利川','巴东','秭归','建始','丹江口','竹山','竹溪','郧西','来凤','咸丰','宣恩','鹤峰']\nfor nm in COUNTY_SEATS:\n    rows = [x for suf in ('县', '市') for x in places.get(nm + suf, []) if x[1] in ('city', 'town') and prov.contains(Point(x[2], x[3]))]\n    rows.sort(key=lambda x: (x[0] != 6, x[1] != 'city'))\n    if rows:\n        cities.append({'name': nm, 'lng': round(rows[0][2], 5), 'lat': round(rows[0][3], 5), 'level': 2})\n\n# 景点\n"+s.slice(b)}
s=s.replace("'practical': f.get('practical', {})","'practical': f.get('practical', {'ticket':f.get('ticket',''),'hours':f.get('hours',''),'transport':f.get('transport',''),'bestSeason':f.get('best_time',''),'duration':f.get('duration','')})")
fs.writeFileSync('scripts/build_data.py',s);if(!fs.existsSync('data/geo/hubei_full.json'))throw new Error('missing hubei geo');