import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'), records=[];
const rels=['scripts/audit_inputs.py','scripts/build_data.py','scripts/download_geo.py','scripts/emit_facts.py','scripts/finalize_photos.py','scripts/research_sources.py'];
for(const dir of ['src','scripts'])for(const f of fs.readdirSync(path.join(root,dir)))if(f.endsWith('.mjs'))rels.push(dir+'/'+f);
for(const dir of ['src','scripts'])for(const f of fs.readdirSync(path.join(root,dir)))if(f.endsWith('.js'))rels.push(dir+'/'+f);
for(const rel of [...new Set(rels)]){
 const file=path.join(root,rel);const ext=path.extname(rel);
 const r=ext==='.py'?spawnSync('python',['-m','py_compile',file],{encoding:'utf8'}):spawnSync(process.execPath,['--check',file],{encoding:'utf8'});
 records.push({file:rel,pass:r.status===0,...(r.status===0?{}:{stderr:r.stderr,stdout:r.stdout})});
 console.log((r.status===0?'PASS ':'FAIL ')+rel);
}
const report={pass:records.every(x=>x.pass),count:records.length,records};
fs.writeFileSync(path.join(root,'research','source-syntax-report.json'),JSON.stringify(report,null,2));
if(!report.pass)process.exitCode=1;
