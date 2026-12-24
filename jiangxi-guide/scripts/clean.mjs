import fs from 'node:fs';process.chdir('E:/3D地图/jiangxi-guide');let b=fs.readFileSync('scripts/build_data.py','utf8');
console.log(b.match(/for fn in .*/g),b.match(/json.load\(open\(fp.*\n/g));
const pos=b.indexOf('COUNTY_SEATS =');const end=b.indexOf('for nm in COUNTY_SEATS:',pos);
if(pos>=0&&end>pos)b=b.slice(0,pos)+b.slice(end);fs.writeFileSync('scripts/build_data.py',b);