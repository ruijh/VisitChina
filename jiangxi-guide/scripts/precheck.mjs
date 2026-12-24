const fs=require('fs');process.chdir('E:/3D地图/jiangxi-guide');
let b=fs.readFileSync('scripts/build_data.py','utf8');
b=b.replaceAll('anhui-map','jiangxi-guide');
fs.writeFileSync('scripts/build_data.py',b);
const all=JSON.parse(fs.readFileSync('photos/candidates.json','utf8'));
console.log('candidates',Object.keys(all).length);
Py=undefined;