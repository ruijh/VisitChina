//江西构建地名配置：此脚本修改独立项目自身，不读写其它地图
import fs from 'node:fs';
process.chdir('E:/3D地图/jiangxi-guide');
let b=fs.readFileSync('scripts/build_data.py','utf8');
b=b.replaceAll('安徽','江西').replaceAll('anhui-map','jiangxi-guide');
b=b.replace("for fn in ('facts_huangshan.json', 'facts_wannan.json', 'facts_hefei.json'):","for fn in ('research/facts.json',):");
b=b.replace("for it in json.load(open(fp, encoding='utf-8')):","for it in json.load(open(fp, encoding='utf-8')).get('items', []):");
b=b.replace("src = os.path.join(ROOT, 'assets', 'raw', ph['file'])","src = os.path.join(ROOT, 'photos', 'final', ph['file'])");
b=b.replace("    1: ['长江', '淮河', '新安江'],","    1: ['长江', '赣江', '信江'],");
b=b.replace("    2: ['滁河', '青弋江', '水阳江', '淠河', '史河', '杭埠河', '华阳河', '池河', '涡河', '沙颍河', '浍河', '皖河', '秋浦河', '洪河', '泉河', '裕溪河', '茨淮新河', '西淝河', '黄河故道'],","    2: ['抚河', '信江', '修水', '饶河', '锦江', '禾水', '遂川江', '恩江', '昌江', '白塔河', '潦河', '乐安河'],");
b=b.replace("    3: ['率水', '横江', '练江', '黄湓河', '尧渡河', '大沙河', '长河', '潜水', '皖水', '丰乐河', '扬之河', '濉河', '沱河', '澥河', '北淝河', '东淝河', '南淝河', '汲河', '漫水河', '清水河', '西河', '漳河', '孤峰河'],","    3: ['梅江', '桃江', '贡水', '贡江', '章水', '章江', '袁河', '秀水', '莲塘河', '琴江', '平江', '泸水'],");
const a=b.indexOf('FAMOUS = ['),z=b.indexOf('near_prov =',a);
b=b.slice(0,a)+'FAMOUS = [\n    (\'庐山 · 汉阳峰\', \'汉阳峰\', 1474), (\'三清山 · 玉京峰\', \'玉京峰\', 1819),\n    (\'井冈山 · 五指峰\', \'五指峰\', 1586), (\'武功山 · 金顶\', \'金顶\', 1918),\n    (\'龙虎山\', \'龙虎山\', 1300)\n]\n'+b.slice(z);
b=b.replace("PREF_SEATS = ['合肥', '芜湖', '蚌埠', '淮南', '马鞍山', '淮北', '铜陵', '安庆', '黄山', '滁州', '阜阳', '宿州', '六安', '亳州', '池州', '宣城']","PREF_SEATS = ['南昌', '景德镇', '萍乡', '九江', '新余', '鹰潭', '赣州', '吉安', '宜春', '抚州', '上饶']");
b=b.replace("for nm in COUNTY_SEATS:", "COUNTY_SEATS = ['庐山', '井冈山', '铅山', '浮梁', '玉山', '婺源', '贵溪', '乐平', '上犹', '崇义', '兴国', '于都', '大余', '定南', '宁都', '会昌', '寻乌', '石城', '信丰', '龙南', '永新', '泰和', '遂川', '万安', '吉水', '永丰', '新干', '奉新', '宜丰', '上高', '高安', '铜鼓', '靖安', '分宜', '莲花', '芦溪', '湘东', '万载', '德兴', '广丰', '广信', '上饶县', '鄱阳', '余干', '万年', '弋阳', '德安', '修水', '武宁', '都昌', '湖口', '彭泽', '瑞昌', '金溪', '东乡', '南城', '黎川', '南丰', '崇仁', '宜黄', '乐安', '资溪']\nfor nm in COUNTY_SEATS:");
b=b.replace("'preview_south.jpg': (117.2, 29.55, 119.2, 30.95), 'preview_center.jpg': (116.6, 31.0, 118.3, 32.3)","'preview_south.jpg': (114.2, 25.5, 117.6, 28.1), 'preview_center.jpg': (114.7, 27.4, 117.6, 29.5)");
fs.writeFileSync('scripts/build_data.py',b);
console.log('local names done');
