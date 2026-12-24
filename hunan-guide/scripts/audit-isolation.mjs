import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),"..");
const here=path.basename(root).replace("-guide","");
const dataset="__"+here.toUpperCase()+"_DATA__";
const files=["src/main.js","scripts/build.mjs","scripts/build_data.py","scripts/audit_inputs.py"];
const issues=[];
for(const f of files){
 const s=fs.readFileSync(path.join(root,f),"utf8").replaceAll(dataset,"");
 for(const m of s.matchAll(/(?:jiangxi|hubei|hunan|zhejiang|shanghai)-guide|__[A-Z]+_DATA__/g)){
  if(f==="scripts/build_data.py"&&s.indexOf(m[0])<200)continue;
  issues.push({file:f,reference:m[0]});
 }
 if(/from ["\']\.\.|open\([^\n]*["\']\.\.[\\\/]/g.test(s))issues.push({file:f,issue:"运行时/构建读取省外相对路径"});
}
for(const p of ["node_modules/three","node_modules/esbuild","data/geo","data/dem"])if(!fs.existsSync(path.join(root,p)))issues.push({missing:p});
const report={province:here,root,dataset,scope:"构建、地理与全部单文件输入仅使用本目录；通用无省数据框架可复用，地理素材不跨省复用",files,issues,pass:issues.length===0};
fs.writeFileSync(path.join(root,"research","directory-isolation.json"),JSON.stringify(report,null,2));
console.log(JSON.stringify(report));
process.exitCode=report.pass?0:1;
