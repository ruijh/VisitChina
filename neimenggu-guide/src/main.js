import * as THREE from 'three';
import {buildWorld} from './world.js';
import {createControls} from './controls.js';
import {createUI} from './ui.js';
import {project} from './geo.js';
const DATA=window.__NEIMENGGU_DATA__,OVERVIEW={theta:-.30,phi:.76};
function fail(msg){console.error(msg);const el=document.getElementById('toast');el.textContent=msg;el.classList.add('show');}
function gpu(){try{const c=document.createElement('canvas'),g=c.getContext('webgl2')||c.getContext('webgl'),d=g.getExtension('WEBGL_debug_renderer_info'),x=d?g.getParameter(d.UNMASKED_RENDERER_WEBGL):'';g.getExtension('WEBGL_lose_context')?.loseContext();return x;}catch{return '';}}
async function boot(){
 const canvas=document.getElementById('gl'),labelRoot=document.getElementById('labels'),panelEl=document.getElementById('panel'),graphics=gpu(),soft=/llvmpipe|SwiftShader|Software/i.test(graphics);let renderer;
 try{renderer=new THREE.WebGLRenderer({canvas,antialias:!soft,powerPreference:'high-performance',preserveDrawingBuffer:true});}catch(e){fail(e.message);return;}
 renderer.setPixelRatio(soft?1:Math.min(devicePixelRatio||1,1.6));renderer.outputColorSpace=THREE.SRGBColorSpace;
 const scene=new THREE.Scene();scene.background=new THREE.Color(0x0f2429);scene.fog=new THREE.FogExp2(0x153232,.0035);const camera=new THREE.PerspectiveCamera(38,1,1,1000);
 scene.add(new THREE.HemisphereLight(0xe1eddf,0x172b2a,1.4));const sun=new THREE.DirectionalLight(0xffefd2,1.3);sun.position.set(-70,100,-50);scene.add(sun);
 const loader=new THREE.TextureLoader(),maxAniso=renderer.capabilities.getMaxAnisotropy();
 function load(url,srgb){return new Promise(resolve=>loader.load(url,t=>{t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=Math.min(maxAniso,8);resolve(t);},undefined,()=>resolve(null)));}
 const textures=await Promise.all([load(DATA.assets.terrain,true),load(DATA.assets.normal,false),load(DATA.assets.mask,false)]);if(textures.some(t=>!t)){fail('实际高程/省界纹理解码失败');return;}
 const world=buildWorld(scene,DATA,{terrainTex:textures[0],normalTex:textures[1],maskTex:textures[2]},labelRoot,{quality:soft?'low':'high',onSelect:select});
 let W=0,H=0,userMoved=false;
 const motion=matchMedia('(prefers-reduced-motion: reduce)'),reduceMotion=()=>motion?.matches;
 const tour={on:false,paused:false,index:0,phase:'idle',t:0,fly:1.8,dwell:5.5};
 const fitCam=camera.clone(),testV=new THREE.Vector3();
 function fit(){fitCam.copy(camera);const narrow=innerWidth<=860,availW=narrow?W:W-(ui.panelOpen?panelEl.offsetWidth:0),availH=narrow&&ui.panelOpen?H-panelEl.offsetHeight-70:H-80,top=narrow?90:40,target=new THREE.Vector3(0,1,0);
 function place(d){fitCam.position.set(target.x+d*Math.sin(OVERVIEW.phi)*Math.sin(OVERVIEW.theta),target.y+d*Math.cos(OVERVIEW.phi),target.z+d*Math.sin(OVERVIEW.phi)*Math.cos(OVERVIEW.theta));fitCam.lookAt(target);fitCam.updateMatrixWorld();}
 function ok(d){place(d);for(const p of world.boundsPoints()){testV.copy(p).project(fitCam);const x=(testV.x*.5+.5)*W,y=(-testV.y*.5+.5)*H;if(testV.z<=-1||testV.z>=1||x<20||x>availW-20||y<top||y>availH)return false;}return true;}
 let lo=60,hi=500;for(let i=0;i<20;i++){const mid=(lo+hi)/2;if(ok(mid))hi=mid;else lo=mid;}return {target,dist:hi,phi:OVERVIEW.phi,theta:OVERVIEW.theta};}
 function sync(){ui.setTourState({...tour,total:ui.stops.length});}
 function focusStation(index){tour.index=Math.max(0,Math.min(ui.stops.length-1,index));const s=ui.stops[tour.index],p=world.pinById(s.id);if(!p)return;world.setActive(s.id);ui.renderDetail(s);ui.setTab('detail');tour.t=0;tour.phase='fly';sync();controls.setGoal({target:new THREE.Vector3(p.x,p.y0+p.cfg.h*.4,p.z),dist:s.tier==='S'?42:s.tier==='A'?39:36,phi:1.02,theta:controls.cur.theta+.28});}
 function select(id){const i=ui.indexOf(id);if(i<0)return;if(tour.on&&!tour.paused)tour.paused=true;focusStation(i);}
 function play(){if(!tour.on){if(tour.phase==='done')tour.index=0;tour.on=true;tour.paused=false;focusStation(tour.index);}else{tour.paused=!tour.paused;if(!tour.paused){tour.phase='dwell';tour.t=0;focusStation(tour.index);}sync();}}
 function step(d){focusStation(tour.index+d);}
 function tick(dt){if(!tour.on||tour.paused)return;tour.t+=Math.min(.12,dt);if(tour.phase==='fly'){if(tour.t>=tour.fly){tour.phase='dwell';tour.t=0;}ui.setProgress(0);}else{if(!reduceMotion())controls.rotateBy(-dt*.22,0);ui.setProgress(tour.t/tour.dwell);if(tour.t>=tour.dwell){if(tour.index===ui.stops.length-1){tour.on=false;tour.paused=false;tour.phase='done';tour.t=tour.dwell;controls.snap();sync();ui.toast('全部20站导览完成，停在居延海');}else focusStation(tour.index+1);}}}
 const controls=createControls(camera,canvas,{onUserInput(){userMoved=true;if(tour.on&&!tour.paused){tour.paused=true;sync();ui.toast('导览已暂停');}},onHover(cx,cy){setHover(cx<0?null:pickAt(cx,cy));},onClick(cx,cy){const id=pickAt(cx,cy);if(id)select(id);}});
 let hoverId=null;function setHover(id){if(hoverId===id)return;hoverId=id;world.setHover(id);canvas.style.cursor=id?'pointer':'grab';}
 const ray=new THREE.Raycaster(),ndc=new THREE.Vector2(),worldPos=new THREE.Vector3();
 function pickAt(cx,cy){const b=canvas.getBoundingClientRect();if(cx<b.left||cx>b.right||cy<b.top||cy>b.bottom)return null;ndc.set((cx-b.left)/b.width*2-1,-(cy-b.top)/b.height*2+1);ray.setFromCamera(ndc,camera);scene.updateMatrixWorld(true);for(const mesh of world.hitMeshes)mesh.updateWorldMatrix(true,false);const hits=ray.intersectObjects(world.hitMeshes,false).filter(h=>h.distance>Math.SQRT2*camera.near);if(hits.length)return hits[0].object.userData.id;
 const candidates=[],f=H/(2*Math.tan(THREE.MathUtils.degToRad(camera.fov/2)));for(const p of world.pins){if(!p.sh.ok||!p.sb.ok)continue;worldPos.copy(p.headWorld).applyMatrix4(camera.matrixWorldInverse);if(worldPos.z>=-camera.near)continue;const depth=-worldPos.z,hd=Math.hypot(cx-p.sh.x,cy-p.sh.y),rad=Math.max(2,f*p.cfg.r*p.head.scale.x/depth),dx=p.sb.x-p.sh.x,dy=p.sb.y-p.sh.y,len=dx*dx+dy*dy,t=len?Math.max(0,Math.min(1,((cx-p.sh.x)*dx+(cy-p.sh.y)*dy)/len)):0,ds=Math.hypot(cx-p.sh.x-t*dx,cy-p.sh.y-t*dy),sr=1+f*p.cfg.r*.26/depth;if(hd<=rad)candidates.push({id:p.id,d:hd,part:0});else if(ds<=sr)candidates.push({id:p.id,d:ds,part:1});}return candidates.sort((a,b)=>a.d-b.d||a.part-b.part)[0]?.id||null;}
 const ui=createUI(DATA,DATA.order,{onPick:select,onStep:step,onTogglePlay:play,onZoom:dir=>controls.zoomBy(dir<0?.8:1.25),onReset(){userMoved=false;tour.on=false;tour.paused=false;tour.phase='idle';sync();controls.setGoal(fit());},onPanelToggle(){refit();},onLayer:(n,on)=>world.setLayer(n,on)});
 function refit(){if(!userMoved&&!tour.on)controls.setGoal(fit());}
 function resize(){const r=canvas.getBoundingClientRect(),w=Math.round(r.width),h=Math.round(r.height);if(!w||!h||(w===W&&h===H))return;W=w;H=h;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();world.resize(w,h);world.measure();refit();}
 addEventListener('resize',resize);if(window.ResizeObserver)new ResizeObserver(resize).observe(canvas);resize();controls.snapTo(fit());world.setActive(DATA.order[0]);ui.renderDetail(ui.stops[0]);sync();
 let animOn=!reduceMotion(),previous=performance.now(),frames=0,fx=0,rafId=0;world.setAnim(animOn);document.getElementById('app').classList.toggle('frozen',!animOn);
 function draw(now){rafId=requestAnimationFrame(draw);const dt=Math.min(.12,Math.max(0,(now-previous)/1000));previous=now;resize();controls.update(dt);tick(dt);if(animOn)fx+=dt;world.update(dt,fx,camera,controls.cur.dist);scene.updateMatrixWorld(true);renderer.render(scene,camera);frames++;}
 document.getElementById('btn-zoom-in').onclick=()=>{controls.zoomBy(.8);userMoved=true;};document.getElementById('btn-zoom-out').onclick=()=>{controls.zoomBy(1.25);userMoved=true;};document.getElementById('btn-reset').onclick=()=>ui.reset();document.getElementById('bt-anim').onclick=()=>window.__neimenggu.setAnim(!animOn);
 function freeze(v){animOn=!v;world.setAnim(animOn);document.getElementById('app').classList.toggle('frozen',v);document.getElementById('bt-anim').classList.toggle('off',v);}rafId=requestAnimationFrame(draw);
 window.__neimenggu={ready:true,graphics,gpu,quality:soft?'low':'high',stats(){return world.stats();},stops:ui.stops.map(s=>({id:s.id,name:s.name,lng:s.lng,lat:s.lat,tier:s.tier,source:s.source,photo:!!s.photo?.src,page:s.photo?.page,license:s.photo?.license})),state(){return{activeId:world.activeId,hoverId:world.hoverId,tour:{...tour},frames,W,H,raf:rafId,cam:controls.state(),panelOpen:ui.panelOpen,animOn,frozen:!animOn,selectedPhoto:ui.photoState()};},pin(id){const p=world.pinById(id),b=canvas.getBoundingClientRect();return p?{id:p.id,x:p.x,z:p.z,ground:p.y0,height:p.cfg.h,radius:p.cfg.r,screen:p.sh.ok?{x:p.sh.x+b.left,y:p.sh.y+b.top}:null,baseScreen:p.sb.ok?{x:p.sb.x+b.left,y:p.sb.y+b.top}:null}:null;},labels(){return [...document.querySelectorAll('.plabel')].filter(e=>e.style.opacity==='1').map(e=>{const r=e.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height,id:e.querySelector('span').textContent};});},project,pickAt,freeze,setAnim(v){freeze(!v);},goto(i){focusStation(i);},play,pause(){if(tour.on){tour.paused=true;sync();}},setPanelOpen(v){ui.setPanelOpen(v);},setLayer(n,v){ui.setLayer(n,v);},photo(){return ui.photoState();},flyDuration(n){tour.dwell=n;},setCamera(o){controls.setGoal(o);controls.snap();}};
}
boot().catch(e=>fail(e.stack||e.message||String(e)));
