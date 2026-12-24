/* 独立化江西数据构建管线：不读其它地图目录 */
import fs from 'node:fs';
process.chdir('E:/3D地图/jiangxi-guide');
const file='scripts/build_data.py';let s=fs.readFileSync(file,'utf8');
s=s.replace("GEO = os.path.join(ROOT, 'assets', 'geo')", "GEO = os.path.join(ROOT, 'data', 'geo')");
s=s.replace("DEM = os.path.join(ROOT, 'assets', 'dem')", "DEM = os.path.join(ROOT, 'data', 'dem')");
const start=s.indexOf("# 景点配置/事实/照片选择所在目录"),a=s.indexOf('BUILD =',start),b=s.indexOf('os.makedirs',a);
s=s.slice(0,start)+"DATA = os.path.join(ROOT, 'data')\n"+s.slice(a,b)+s.slice(b);
s=s.replace("os.path.join(ROOT, 'anhui-map', 'build')", "os.path.join(ROOT, 'build')");
s=s.replace("if DATA is None:\n    sys.exit('找不到景点数据目录（anhui-map/data、data 或 shanghai-guide/data）')\n", '');
s=s.replace("print('数据目录', os.path.relpath(DATA, ROOT))\n", '');
s=s.replace("BBOX = dict(lng0=114.6, lng1=119.9, lat0=29.2, lat1=34.9)", "BBOX = dict(lng0=113.4, lng1=118.7, lat0=24.25, lat1=30.15)");
s=s.replace('CENTER_LAT, SCALE = 32.05, 18.0', 'CENTER_LAT, SCALE = 27.0, 16.0');
s=s.replace('RELIEF = 7.6', 'RELIEF = 12.5');s=s.replace('ELEV_MAX = 1864.0', 'ELEV_MAX = 2158.0');
s=s.replace("load('anhui_full.json')", "load('jiangxi_full.json')");s=s.replace("load('anhui_outline.json')", "load('jiangxi_outline.json')");
fs.writeFileSync(file,s);console.log('done, remaining anhui refs:',s.match(/anhui/g)?.length||0);