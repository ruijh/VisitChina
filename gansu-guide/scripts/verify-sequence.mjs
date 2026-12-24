import {spawnSync} from 'node:child_process';
for(const file of ['E:/3D地图/gansu-guide/scripts/verify.mjs','E:/3D地图/gansu-guide/scripts/verify_embed_mobile.mjs']){
 const r=spawnSync(process.execPath,[file],{stdio:'inherit',timeout:1500000});if(r.error||r.status)process.exitCode=r.status||1;if(process.exitCode)break;
}