import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import sharp from 'sharp';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const listing=[
'anhui-guide|安徽|Anhui|皖|华东|118.2|30.6|黄山 · 宏村 · 九华山|群山与徽韵交织，在古村落与奇松云海间，读一卷山水人文。',
'beijing-guide|北京|Beijing|京|华北|116.4|39.9||从红墙金瓦到长城雄关，古都的厚重与城市的活力在此相遇。',
'chongqing-guide|重庆|Chongqing|渝|西南|107.8|29.8||穿越山城立体街巷，在江流、灯火与火锅之间认识重庆。',
'fujian-guide|福建|Fujian|闽|华东|118.2|26|武夷山 · 鼓浪屿 · 福建土楼|山海相拥，土楼人家的烟火与鼓浪屿的涛声一路相伴。',
'gansu-guide|甘肃|Gansu|甘|西北|102.8|37.3|莫高窟 · 鸣沙山月牙泉 · 七彩丹霞|沿河西走廊向西，在石窟、戈壁与雄关之间重走丝路。',
'guangdong-guide|广东|Guangdong|粤|华南|113.3|23|广州塔 · 丹霞山 · 开平碉楼|岭南山海相逢，从丹霞奇观到岭南园林，品一城烟火。',
'guangxi-guide|广西|Guangxi|桂|华南|108.5|23.7||碧水绕青山，行走于喀斯特画卷，寻访梯田与边境古迹。',
'henan-guide|河南|Henan|豫|华中|113.7|34||从华夏古都出发，走近中原大地的文明源流与山川。',
'hebei-guide|河北|Hebei|冀|华北|114.8|38.3|避暑山庄 · 金山岭长城 · 北戴河|长城内外，山海相接，一览燕赵大地的历史与辽阔。',
'hubei-guide|湖北|Hubei|鄂|华中|112.3|31.1|黄鹤楼 · 神农架 · 三峡大坝|大江大湖交汇，在荆楚古迹与三峡山川之间寻找诗意。',
'hunan-guide|湖南|Hunan|湘|华中|111.8|27.2|张家界 · 岳麓山 · 凤凰古城|奇峰秀水与烟火古城，沿着湘韵走进湖湘山水。',
'jiangsu-guide|江苏|Jiangsu|苏|华东|119.2|33.1|拙政园 · 瘦西湖 · 中山陵|园林深处听江南，运河两岸品读水乡的温婉与人文。',
'jiangxi-guide|江西|Jiangxi|赣|华东|115.8|27.4|庐山 · 三清山 · 婺源|登名山、访古窑，在赣鄱大地的山水画卷中慢慢行走。',
'neimenggu-guide|内蒙古|Inner Mongolia|蒙|华北|114.3|43|呼伦贝尔草原 · 额尔古纳湿地 · 阿尔山|天地辽阔，从草原牧歌到大漠星河，走进北方的原野。',
'shandong-guide|山东|Shandong|鲁|华东|118.3|36.2|泰山 · 曲阜三孔 · 崂山|登泰山而小天下，沿齐鲁山海寻访千年文脉。',
'shanghai-guide|上海|Shanghai|沪|华东|121.47|31.23||沿着黄浦江，感受历史建筑、先锋艺术与都会生活。',
'shanxi-guide|山西|Shanxi|晋|华北|112|37.3|云冈石窟 · 平遥古城 · 五台山|在古建与石窟之间，触摸表里山河的千年时光。',
'sichuan-guide|四川|Sichuan|川|西南|103|30.2|九寨沟 · 峨眉山 · 都江堰|雪山、峡谷与烟火街巷，收藏天府之国的多样风景。',
'tianjin-guide|天津|Tianjin|津|华北|117.25|39.3|五大道 · 天津之眼 · 古文化街|从海河到五大道，在万国建筑与市井生活里看天津。',
'zhejiang-guide|浙江|Zhejiang|浙|华东|120.1|29.2|西湖 · 乌镇 · 雁荡山|从西湖烟雨到东海潮声，行走于江南的诗画之间。',
'guizhou-guide|贵州|Guizhou|黔|西南|106.8|26.7||瀑布、苗寨与喀斯特秘境，解锁黔地的山水与风情。',
'hainan-guide|海南|Hainan|琼|华南|110.1|19.2||椰风海韵与热带雨林，在岛屿怀抱中放慢脚步。',
'shaanxi-guide|陕西|Shaanxi|陕|西北|108.4|35.2||从秦俑汉陵到黄土高原，读一部立体的中国历史。',
'taiwan-guide|台湾|Taiwan|台|华东|121|24||穿过山海与街巷，发现岛屿的多元风景与人文。',
'yunnan-guide|云南|Yunnan|滇|西南|100.3|24.5||从雪山到古城，在多彩云南邂逅一路繁花。']
.map(v=>v.split('|')).map(([id,name,latin,short,region,lng,lat,picks,description])=>({id,name,latin,short,region,lng:+lng,lat:+lat,picks,description}));
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function photo(r){let p;const dir=path.join(root,r.id);
if(r.id==='shandong-guide'){const a=JSON.parse(await fs.readFile(path.join(dir,'data/photos/final/taishan.json'),'utf8'));p={...a,page:a.pageUrl,file:path.join(dir,'data/photos/final/taishan.jpg')};}
else if(r.id==='guangdong-guide'){const all=JSON.parse(await fs.readFile(path.join(dir,'data/photos/final/metadata.json'),'utf8'));const a=all.find(v=>v.id==='gztower');p={...a,artist:a.artistDisplay,page:a.pageUrl,file:path.join(dir,'data/photos/final/gztower.jpg')};}
else if(r.id==='neimenggu-guide'){const all=JSON.parse(await fs.readFile(path.join(dir,'data/runtime-evidence.json'),'utf8'));p=Object.values(all.photos).filter(v=>v?.src&&v?.artist&&v?.license&&v.licenceConfirmed).map(v=>({...v,full:v.src}))[0];}
else if(r.id==='guangxi-guide'){try{p=JSON.parse(await fs.readFile(path.join(dir,'data/photos-final.json'),'utf8'));if(!Array.isArray(p))p=p.items||p.selected||Object.values(p).find(Array.isArray);p=p?.find(v=>v.file&&!v.licenseUnconfirmed);if(p&&p.file&&!p.file.includes('/'))p.file=path.join(dir,'photos',path.basename(p.file));}catch{p=null;}}
else {try {const all=JSON.parse(await fs.readFile(path.join(dir,'photos/selected.json'),'utf8'));const rows=Array.isArray(all)?all:(Array.isArray(all.items)?all.items:[]);p=rows.find(v=>v.file&&!v.licenseUnconfirmed);if(p)p.file=path.join(dir,'photos/final',path.basename(p.file));}catch{p=null;}if(!p)try{const all=JSON.parse(await fs.readFile(path.join(dir,'src/generated/data.json'),'utf8'));const a=all.stops.find(v=>v.photo?.full&&!v.photoMeta?.unconfirmedLicence&&!v.photo?.licenseUnconfirmed);p=a?.photo;if(a)p={...a.photo,...a.photoMeta};}catch{p=null;}}
const builtFile=path.join(dir,'build/data.json');
if(await fs.stat(builtFile).catch(()=>false)){const built=JSON.parse(await fs.readFile(builtFile,'utf8'));const a=built.attractions?.find(x=>x.photo?.artist&&x.photo?.page&&!x.photo.licenseUnconfirmed&&!String(x.photo.licenseWarning||'').includes('未确认'));if(a) {p=a.photo;p.file = p.file.startsWith('build/')?path.join(dir,p.file):path.join(dir,'build',p.file);if(!(await fs.stat(p.file).catch(()=>false)))p.file=path.join(dir,'photos/final',path.basename(p.file));}}
if(!p)return null;const artist=p.artist||p.author||p.authorName,license=p.license||p.licence,page=p.page||p.sourcePage||p.source||p.sourceUrl;if(!artist||!license||!/^https:\/\//.test(page||''))return null;
if(!p.full&&!p.file)return null;let image;try{image=p.full?Buffer.from(p.full.split(',')[1],'base64'):await fs.readFile(p.file);}catch{return null;}await sharp(image).rotate().resize({width:1100,withoutEnlargement:true}).webp({quality:84}).toFile(path.join(root,'public/images/'+r.id+'.webp'));
console.log('Photo ready:',r.id,artist,license,page);let licenseUrl=p.licenseUrl||p.licenceUrl||(p.license.startsWith('CC BY 3.0')?'https://creativecommons.org/licenses/by/3.0/':p.license.startsWith('CC BY-SA 4.0')?'https://creativecommons.org/licenses/by-sa/4.0/':p.license.startsWith('CC BY-SA 3.0')?'https://creativecommons.org/licenses/by-sa/3.0/':p.license.startsWith('CC BY-SA 2.0')?'https://creativecommons.org/licenses/by-sa/2.0/':p.license.startsWith('CC BY 2.0')?'https://creativecommons.org/licenses/by/2.0/':'');if(!licenseUrl)licenseUrl=license==='Public domain'?'https://creativecommons.org/publicdomain/mark/1.0/':'';
return {cover:'/images/'+r.id+'.webp',title:esc(p.title),artist:esc(artist),license:esc(license),page:esc(page),licenseUrl:esc(licenseUrl)};}
await fs.mkdir(path.join(root,'public/images'),{recursive:true});
const sourceJs=await fs.readFile(path.join(root,'site/guide-shell.js'),'utf8'),sourceCss=await fs.readFile(path.join(root,'site/guide-shell.css'),'utf8');
await fs.writeFile(path.join(root,'public/guide-shell.js'),sourceJs);await fs.writeFile(path.join(root,'public/vc-guide.css'),sourceCss);
const credits=[],ready=[],pending=[];
for(const r of listing){const dir=path.join(root,r.id,'dist'),dest=path.join(root,'public/guide',r.id);const fsIn=await fs.readdir(dir).catch(()=>[]);const file=fsIn.find(f=>f==r.id.replace('-guide','')+'-3d-travel-map.html')||fsIn.find(f=>f.endsWith('.html'));const html=file?await fs.readFile(path.join(dir,file),'utf8').catch(()=>''):'';if(html.length>10000&&html.includes('<canvas')&&html.includes('</html>')){const header='<!doctype html>\n<meta name="visit-china-id" content="'+r.id+'">\n<link rel="stylesheet" href="/VisitChina/vc-guide.css">\n<script src="/VisitChina/guide-shell.js" defer></script>';await fs.mkdir(dest,{recursive:true});await fs.writeFile(path.join(dest,'index.html'),html.replace(/<!doctype html>/i,header).replace('</body>','</body><!--VC-PUBLISHER-->'));r.bytes=Buffer.byteLength(html);ready.push(r);}else pending.push(r);const photoMeta=await photo(r);if(photoMeta){r.cover=photoMeta.cover;credits.push({...photoMeta,province:r.name});}console.log((r.bytes?'READY ':'PENDING '),r.id,!!r.cover);}
if(ready.length!==16)throw Error('Expected 16 checked original builds, got '+ready.length);
const all=[...ready,...pending],template=await fs.readFile(path.join(root,'tools/site/index.html'),'utf8');
const card=r=>'<article class="province '+(r.bytes?'is-published':'pending')+'" id="'+r.id+'" data-region="'+r.region+'" data-name="'+r.name+'"><a class="province-body" href="'+(r.bytes?'guide/'+r.id+'/':'#destinations')+'"><span class="province-rank">'+r.short+'</span><div class="province-content"><div class="province-picture">'+(r.cover?'<img src=".'+r.cover+'" alt="'+r.name+'目的地实景" width="1100" height="611" loading="lazy">':'<span class="province-placeholder">'+r.short+'</span>')+'<span class="province-pin">◉</span></div><div class="province-meta">'+r.region+' / '+(r.bytes?'三维导览':'待完善')+'</div><div class="province-id"><h3>'+r.name+'</h3><span class="province-latin">'+r.latin+'</span><span class="condition">'+(r.bytes?'VIEW →':'建设中')+'</span></div><p>'+r.description+'</p><div class="province-foot">'+(r.bytes?r.picks:'资料正持续完善')+'</div><span class="enter">'+(r.bytes?'探索导览 ↗':'敬请期待')+'</span></div></a></article>';
const point=r=>'<a class="atlas-dot '+(r.bytes?'':'pending')+'" href="'+(r.bytes?'guide/'+r.id+'/':'#destinations')+'" title="'+r.name+'" style="left:'+(6+(r.lng-73)/62*88)+'%;bottom:'+((53-r.lat)/40*100)+'%">'+r.short+'<span>'+r.name+'</span></a>';
const credit=c=>'<div class="photo-credit"><strong>'+c.province+'</strong><a href="'+c.page+'" target="_blank" rel="noopener noreferrer">'+(c.title||'原始照片')+'</a><br>摄影：'+c.artist+' · '+c.license+(c.licenseUrl?' · <a href="'+c.licenseUrl+'" target="_blank" rel="noopener noreferrer">许可</a>':'')+'<br><small>首页外观调整：裁剪 / WebP 压缩。</small></div>';
const hero=credits.find(c=>c.province==='安徽');if(!hero)throw Error('No hero');
const index=template.replace('<!--REGIONS-->',all.map(card).join('\n')).replace('<!--MAP_POINTS-->',all.map(point).join('\n')).replace('<!--CREDITS-->',credits.map(credit).join('\n')).replaceAll('{{PUBLISHED_COUNT}}','16').replaceAll('{{PENDING_COUNT}}',String(pending.length)).replaceAll('{{TOTAL_COUNT}}',String(all.length)).replaceAll('{{HERO_IMAGE}}',hero.cover).replaceAll('{{HERO_TITLE}}',hero.title.replace(/^File:/,'')).replaceAll('{{HERO_ARTIST}}',hero.artist).replaceAll('{{HERO_LICENSE}}',hero.license).replaceAll('{{HERO_PAGE}}',hero.page);
for(const [src,dst] of [['tools/site/index.html',null],['site/style.css','style.css'],['site/app.js','app.js'],['site/favicon.svg','favicon.svg']])if(dst)await fs.copyFile(path.join(root,src),path.join(root,'public',dst));await fs.copyFile(path.join(root,'LICENSE'),path.join(root,'public/LICENSE.txt'));await fs.writeFile(path.join(root,'public/index.html'),index);await fs.writeFile(path.join(root,'public/.nojekyll'),'');
await fs.writeFile(path.join(root,'public/deployment-manifest.json'),JSON.stringify({published:ready.map(r=>r.id),pending:pending.map(r=>r.id),criteria:'Original complete HTML builds; see browser verification.'},null,2));await fs.writeFile(path.join(root,'public/photo-credits.json'),JSON.stringify(credits,null,2));console.log('COMPLETE',credits.length+' cover credits.');