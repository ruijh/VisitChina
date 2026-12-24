import fs from 'node:fs';
import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname,'..'));
const html=fs.readFileSync('上海3D旅行导览地图.html','utf8');
const audit={bytes:Buffer.byteLength(html),externalScriptTags:(html.match(/<script[^>]+src=/g)||[]).length,embeddedPhotos:(html.match(/data:image\/jpeg;base64,/g)||[]).length,inlineBundle:!html.includes('/*__BUNDLE__*/'),stringsNeeded:['上海 3D 旅行导览','Wikimedia Commons','自动导览','收起 / 展开侧栏'],ok:false};
audit.stringCheck=audit.stringsNeeded.every(s=>html.includes(s));
audit.ok=audit.bytes>1000000&&audit.externalScriptTags===0&&audit.embeddedPhotos===48&&audit.inlineBundle&&audit.stringCheck;
fs.writeFileSync('data/delivery-audit.json',JSON.stringify(audit,null,1));console.log(JSON.stringify(audit,null,1));