import fs from 'node:fs';process.chdir('E:/3D地图/jiangxi-guide');
let b=fs.readFileSync('scripts/build_data.py','utf8');
const t=b.indexOf('PREF_SEATS ='),z=b.indexOf('places =',t);
b=b.slice(0,t)+"PREF_SEATS = ['南昌', '景德镇', '萍乡', '九江', '新余', '鹰潭', '赣州', '吉安', '宜春', '抚州', '上饶']\nCOUNTY_SEATS = ['庐山', '井冈山', '铅山', '浮梁', '玉山', '婺源', '贵溪', '乐平', '崇义', '宁都', '信丰', '龙南', '永新', '泰和', '遂川', '万安', '吉水', '永丰', '新干', '奉新', '宜丰', '高安', '铜鼓', '靖安', '分宜', '莲花', '芦溪', '万载', '德兴', '鄱阳', '余干', '万年', '弋阳', '德安', '修水', '武宁', '都昌', '湖口', '彭泽', '瑞昌', '金溪', '南城', '黎川', '南丰', '乐安', '资溪']\n\n"+b.slice(z);
b=b.replace("for it in json.load(open(fp, encoding='utf-8')):","for it in json.load(open(fp, encoding='utf-8')).get('items', []):");
b=b.replace('for fn in ('facts_huangshan.json', 'facts_wannan.json', 'facts_hefei.json'):','for fn in ('research/facts.json',):');
fs.writeFileSync('scripts/build_data.py',b);console.log('facts',b.includes('research/facts.json'),'photoPath',b.includes('photos/final'));
for(const f of ['scripts/build.mjs','scripts/verify.mjs']){let s=fs.readFileSync(f,'utf8');console.log(f,s.match(/APP = .*/g),s.match(/FILE = .*/g)?.slice(0,1));};