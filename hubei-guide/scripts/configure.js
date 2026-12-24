const fs=require('fs');process.chdir('E:/3D地图/hubei-guide');
let s=fs.readFileSync('scripts/build_data.py','utf8').replaceAll('江西','湖北').replaceAll('jiangxi-guide','hubei-guide').replaceAll('jiangxi_full','hubei_full').replaceAll('jiangxi_outline','hubei_outline');
s=s.replace('BBOX = dict(lng0=113.4, lng1=118.7, lat0=24.25, lat1=30.15)','BBOX = dict(lng0=108.35, lng1=116.15, lat0=28.9, lat1=33.45)');
s=s.replace('CENTER_LAT, SCALE = 27.0, 16.0','CENTER_LAT, SCALE = 31.05, 19.0');
s=s.replace('RELIEF = 12.5','RELIEF = 12.0').replace('ELEV_MAX = 2158.0','ELEV_MAX=3105.0');
s=s.replace("    1: ['长江', '赣江', '信江'],", "    1: ['长江', '汉江', '清江'],");
s=s.replace("    2: ['抚河', '信江', '修水', '饶河', '锦江', '禾水', '遂川江', '恩江', '昌江', '白塔河', '潦河', '乐安河'],", "    2: ['沮漳河', '漳河', '举水', '倒水', '陆水', '富水', '蕲水', '滠水', '黄潭河', '巴水', '浠水', '东荆河', '沩水', '府澴河', '府河', '环河', '南河', '黄龙河', '香溪河'],");
s=s.replace("    3: ['梅江', '桃江', '贡水', '贡江', '章水', '章江', '袁河', '秀水', '莲塘河', '琴江', '平江', '泸水'],", "    3: ['洪湖内荆河', '丹江', '堵河', '夹河', '绰水', '汉北河', '涢水', '湄水', '童山河'],");
s=s.replace(/PREF_SEATS = [[^]]+]/, "PREF_SEATS = ['武汉', '黄石', '十堰', '宜昌', '襄阳', '鄂州', '荆门', '孝感', '荆州', '黄冈', '咸宁', '随州', '恩施']");
s=s.replace(/COUNTY_SEATS = [[^]]+]/, "COUNTY_SEATS = ['宜都', '当阳', '枝江', '秭归', '巴东', '兴山', '利川', '恩施', '建始', '鹤峰', '宣恩', '咸丰', '来凤', '秭归', '房县', '郧西', '竹山', '竹溪', '丹江口', '钟祥', '大冶', '赤壁', '麻城', '红安', '武穴', '英山', '罗田', '蕲春', '黄梅', '潜江', '天门', '仙桃']");
s=s.replace(/'preview_south.jpg': ([^)]*), 'preview_center.jpg': ([^)]*)/, "'preview_south.jpg': (113.1,29.25,116.1,30.3), 'preview_center.jpg': (109.0,30.5,112.4,31.9)");
fs.writeFileSync('scripts/build_data.py',s);
for(const fn of ['scripts/build.mjs','scripts/verify.mjs','src/geo.js','src/main.js','src/index.template.html']){let t=fs.readFileSync(fn,'utf8').replaceAll('jiangxi-guide','hubei-guide').replaceAll('jiangxi-3d-travel-map','hubei-3d-travel-map').replaceAll('__jiangxiMap','__hubeiMap').replaceAll('__JIANGXI_DATA__','__HUBEI_DATA__');if(fn.includes('/geo.js'))t=t.replace("{ lng: 116.15, lat: 27.0 }", "{ lng: 112.1, lat: 31.05 }").replace('SCALE = 16.0','SCALE = 19.0');if(fn.includes('index.template'))t=t.replaceAll('江西','湖北');fs.writeFileSync(fn,t)}
for(const fn of ['scripts/build_data.py','src/main.js'])fs.writeFileSync(fn,fs.readFileSync(fn,'utf8'));
