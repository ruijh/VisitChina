import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const R=path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const h=fs.readFileSync(path.join(R,'dist/neimenggu-3d-travel-map.html'),'utf8');
const list=[...h.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)];
list.forEach((s,i)=>{try{new vm.Script(s[1]);console.log(i,'OK')}catch(e){console.log(i,e.stack);fs.writeFileSync(path.join(R,'verify/failed-history','inline-'+i+'.js'),s[1]);}});
console.log('external assets', [...h.matchAll(/(?:src|href)\s*=\s*['"]([^'"]+)['"]/g)].map(x=>x[1]).filter(x=>!x.startsWith('data:')&&!x.startsWith('#')));
