import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const R=path.dirname(path.dirname(fileURLToPath(import.meta.url))),V=path.join(R,'verify'),H=path.join(V,'failed-history');fs.mkdirSync(H,{recursive:true});
const htmlPath=path.join(R,'dist/neimenggu-3d-travel-map.html'),sha=crypto.createHash('sha256').update(fs.readFileSync(htmlPath)).digest('hex');
const run=spawnSync(process.execPath,[path.join(R,'scripts/verify.mjs')],{cwd:R,encoding:'utf8',timeout:295000,maxBuffer:64*1024*1024});
let report={html:htmlPath,sha256:sha,pass:false,checks:{},jsErrors:[],externalRequests:[],failures:[],contentLimitations:[]};
if(run.stdout)try{report=JSON.parse(run.stdout)}catch{};if(fs.existsSync(path.join(V,'report.json'))&&JSON.parse(fs.readFileSync(path.join(V,'report.json'),'utf8')).sha256===sha)report=JSON.parse(fs.readFileSync(path.join(V,'report.json'),'utf8'));
const out={...report,html:htmlPath,sha256:sha,stdout:run.stdout,stderr:run.stderr,exitCode:run.status,signal:run.signal,error:run.error?.message||null,timedOut:!!run.error&&run.error.code==='ETIMEDOUT'};
out.conservativeFailure=!report.pass||run.status!==0;
fs.writeFileSync(path.join(V,'verification-summary.json'),JSON.stringify(out,null,2));
if(out.conservativeFailure){const f=path.join(H,'critical-'+Date.now()+'.json');fs.writeFileSync(f,JSON.stringify(out,null,2));out.criticalHistory=f;}
console.log(JSON.stringify(out,null,2));process.exitCode=out.conservativeFailure?1:0;
