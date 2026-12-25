import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const source=path.resolve(root,'..');
const ids=(process.env.SYNC_GUIDES||'anhui-guide,fujian-guide,guangdong-guide,guangxi-guide,hebei-guide,jiangsu-guide,neimenggu-guide,shandong-guide,shanxi-guide,tianjin-guide').split(',');
const manifest=JSON.parse(await fs.readFile(path.join(root,'public/deployment-manifest.json'),'utf8'));
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
const prefix=id=>'<!doctype html>\n<meta name="visit-china-id" content="'+id+'">\n<link rel="stylesheet" href="/VisitChina/vc-guide.css">\n<script src="/VisitChina/guide-shell.js" defer></script>';
const rows=[];
for(const id of ids){
 if(!manifest.published.includes(id))throw Error('Only already curated published guides may sync: '+id);
 const name=id.slice(0,-6)+'-3d-travel-map.html';
 const from=path.join(source,id,'dist',name);
 const target=path.join(root,id,'dist',name);
 const original=await fs.readFile(from,'utf8');
 if(original.length<10000||!original.includes('<canvas')||!original.includes('</html>'))throw Error('Incomplete original build: '+id);
 const before=await fs.readFile(target,'utf8');
 if(original===before){rows.push({id,status:'unchanged',hash:hash(original)});continue;}
 await fs.writeFile(target,original);
 const expected=original.replace(/<!doctype html>/i,prefix(id)).replace('</body>','</body><!--VC-PUBLISHER-->');
 await fs.writeFile(path.join(root,'public/guide',id,'index.html'),expected);
 rows.push({id,status:'updated',bytes:Buffer.byteLength(original),oldHash:hash(before),hash:hash(original),marker:original.includes('id="visit-interaction"')});
 if(rows.at(-1).bytes!==(await fs.stat(from)).size)throw Error('Copy size mismatch: '+id);
}
console.log(JSON.stringify(rows,null,2));
