import fs from 'fs';
import crypto from 'crypto';
import sharp from 'sharp';
const ROOT='E:/3D地图/guizhou-guide';
const D=JSON.parse(fs.readFileSync(ROOT+'/data/attractions.json','utf8'));
const M=JSON.parse(fs.readFileSync(ROOT+'/photos/candidates_manifest.json','utf8'));
const S=JSON.parse(fs.readFileSync(ROOT+'/research/photo_selections.json','utf8'));
const E=JSON.parse(fs.readFileSync(ROOT+'/research/photo_visual/visual_evidence.json','utf8'));
const warning=D.meta.photoLicenseWarning;
const rows=[];
for(const st of D.attractions){
 const p=st.photo||{}; let passage={stationId:st.id,stationName:st.name,metadataStatus:p.status||'verified',usageConfirmed:p.usageConfirmed,checked:p.checked};
 if(p.file){
  
  let b=fs.readFileSync(ROOT+'/'+p.file),d=await sharp(b).metadata(),sha=crypto.createHash('sha256').update(b).digest('hex');
  passage={...passage,file:p.file,bytes:b.length,width:d.width,height:d.height,shaMatches:sha===p.sha256,commonsSource:p.sourcePage,author:p.author,caption:p.caption};
  if(d.format!=='jpeg'||d.width<400||sha!==p.sha256)throw Error('DECODE/HASH '+st.id);
 }else{
  const v=M.stations[st.id]?.candidates||[];
  passage.candidateFiles=v.filter(c=>fs.existsSync(ROOT+'/'+c.file)).length;
  passage.reason=st.id==='jiabang-terraces'?'未获得真实加榜梯田 JPEG；现有结果实为外国虎、神庙、比亚迪汽车等，已视觉否决。继续原站检索或资料完整的真实同类替换。':st.id==='chishui-dabao-waterfall'?'未获得赤水大瀑布可核验开放 JPEG；再检索或替换需同步真实丹霞/瀑布景点资料。':'未获得百里杜鹃开放 JPEG；商业图库和RHS植物年鉴不可替代；继续原站或选取毕节同类真实替代。';
  passage.licenseWarning=warning;
 }
 rows.push(passage);
}
const status={generatedAt:new Date().toISOString(),stationCount:D.attractions.length,uniqueIds:new Set(D.attractions.map(s=>s.id)).size,candidateJpegCount:fs.readdirSync(ROOT+'/photos/candidates').reduce((n,id)=>n+fs.readdirSync(ROOT+'/photos/candidates/'+id).filter(f=>f.endsWith('.jpg')).length,0),usableFinalJpegCount:rows.filter(x=>x.checked).length,usageConfirmedCount:rows.filter(x=>x.usageConfirmed).length,uncheckedStationIds:rows.filter(x=>!x.checked).map(x=>x.stationId),replacedStations:[],evidence:{index:'research/photo_visual/visual_evidence.json',backfill:'research/photo_backfill_audit.json',rejections:'research/photo_rejections.json',selections:'research/photo_selections.json',candidatesManifest:'photos/candidates_manifest.json',searches:'research/commons_search/'},scope:'画面、地点、Commons来源/许可元数据核验，不等于分发授权。开放许可图片仍须依据对应CC许可署名、标注来源和遵循附加义务。',stations:rows};
fs.writeFileSync(ROOT+'/research/photo_stage_status.json',JSON.stringify(status,null,2));
console.log(JSON.stringify({stationCount:status.stationCount,uniqueIds:status.uniqueIds,candidates:status.candidateJpegCount,confirmed:status.usableFinalJpegCount,unchecked:status.uncheckedStationIds}));
