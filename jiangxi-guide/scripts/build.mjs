import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const b64=async(f,m)=>"data:"+m+";base64,"+(await fs.readFile(f)).toString("base64");
const data=JSON.parse(await fs.readFile(path.join(ROOT,"build/data.json"),"utf8"));
for(const k of ["terrain.jpg","normal.jpg","mask.png"]) if(!(await fs.stat(path.join(ROOT,"build",k))).size)throw Error("空贴图:"+k);
data.assets={terrain:await b64(path.join(ROOT,"build/terrain.jpg"),"image/jpeg"),normal:await b64(path.join(ROOT,"build/normal.jpg"),"image/jpeg"),mask:await b64(path.join(ROOT,"build/mask.png"),"image/png")};
if(data.attractions.length!==19||new Set(data.attractions.map(a=>a.id)).size!==19)throw Error("江西站数不是19");
let photos=0;
for(const a of data.attractions){
 if(!a.photo?.page || !a.photo.artist || !a.photo.license || !a.coordSource || !a.coordNotes || a.highlights.length<3 || a.tips.length<3)throw Error("资料缺项:"+a.id);
 a.photo.src=await b64(path.join(ROOT,"build",a.photo.file),"image/jpeg"); photos++;
}
const res=await build({entryPoints:[path.join(ROOT,"src/main.js")],bundle:true,format:"iife",minify:true,legalComments:"eof",target:["es2020"],write:false,logLevel:"warning"});
const css=await fs.readFile(path.join(ROOT,"src/style.css"),"utf8");
const tpl=await fs.readFile(path.join(ROOT,"src/index.template.html"),"utf8");
const html=tpl.replace("/*__CSS__*/",()=>css).replace("/*__DATA__*/",()=>JSON.stringify(data).replace(/<\//g,"<\\/")).replace("/*__APP__*/",()=>res.outputFiles[0].text.replace(/<\/script/gi,"<\\/script"));
await fs.mkdir(path.join(ROOT,"dist"),{recursive:true});
const out=path.join(ROOT,"dist/jiangxi-3d-travel-map.html");await fs.writeFile(out,html);
console.log("BUILT",out,(Buffer.byteLength(html)/1048576).toFixed(2)+"MB","PHOTOS",photos);