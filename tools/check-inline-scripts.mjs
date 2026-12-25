import fs from 'node:fs';
import vm from 'node:vm';
const dir=new URL('../public/',import.meta.url);
const files=['index.html',...fs.readdirSync(new URL('guide/',dir)).flatMap(id=>['guide/'+id+'/index.html','guide/'+id+'/map.html'])];
let count=0;
for(const id of files){
 const html=fs.readFileSync(new URL(id,dir),'utf8');
 for(const match of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)){
   if(/\bsrc=/i.test(match[1])||!match[2].trim()||/\btype=['"](?:application\/json|importmap)/i.test(match[1]))continue;
   try{new vm.Script(match[2]);count++;}catch(e){console.error(id,e.message);process.exitCode=1;}
 }
}
console.log('Inline JavaScript blocks parsed:',count);