import fs from 'node:fs';
fs.copyFileSync('E:/3D地图/hubei-guide/research/coords.json','E:/3D地图/hubei-guide/coords.json');
console.log('研究坐标与构建入口使用完全相同的本省WGS84表');