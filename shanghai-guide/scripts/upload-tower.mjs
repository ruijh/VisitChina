import sharp from 'sharp';
import { execFileSync } from 'node:child_process';
process.chdir('E:/3D地图/shanghai-guide');
const buf = await sharp('shots/station_23.png').resize(1152,720).jpeg({quality:86}).toBuffer();
import fs from 'node:fs'; fs.writeFileSync('shots/tower-review.jpg',buf);
const txt = execFileSync('mcode-tools',['upload-temp-url','shots/tower-review.jpg'],{encoding:'utf8', shell:true});
const m = txt.match(/\{[\s\S]*\}/); if(m){const j=JSON.parse(m[0]);fs.writeFileSync('shots/tower-url.json',JSON.stringify(j));console.log(JSON.stringify(j));}