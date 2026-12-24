import * as THREE from 'three';
import {Line2} from 'three/addons/lines/Line2.js';
import {LineSegments2} from 'three/addons/lines/LineSegments2.js';
import {LineMaterial} from 'three/addons/lines/LineMaterial.js';
import {LineSegmentsGeometry} from 'three/addons/lines/LineSegmentsGeometry.js';
import {LineGeometry} from 'three/addons/lines/LineGeometry.js';
import {project,createHeightField} from './geo.js';
const TIER={S:{h:5.7,r:.53,order:0},A:{h:4.0,r:0.4,order:1},B:{h:3,r:.33,order:2}};
const HUD=['#brand','#tools','#layers','#tourbar','#panel','#reopen','#credits','#toast'];
function radial(size,stops){const c=document.createElement('canvas');c.width=c.height=size;const g=c.getContext('2d'),gr=g.createRadialGradient(size/2,size/2,0,size/2,size/2,size/2);for(const [p,col] of stops)gr.addColorStop(p,col);g.fillStyle=gr;g.fillRect(0,0,size,size);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.NoColorSpace;return t;}
const VERT='varying vec2 vUv;varying float vDepth;void main(){vUv=uv;vec4 mv=modelViewMatrix*vec4(position,1.0);vDepth=-mv.z;gl_Position=projectionMatrix*mv;}';
const FRAG=`uniform sampler2D uColor;uniform sampler2D uNormal;uniform sampler2D uMask;uniform vec3 uLight;uniform float uDensity;varying vec2 vUv;varying float vDepth;void main(){if(texture2D(uMask,vUv).r<.5)discard;vec3 c=texture2D(uColor,vUv).rgb;vec3 n=texture2D(uNormal,vUv).rgb;vec2 nrm=n.rg*2.-1.;float lit=.62+max(dot(normalize(vec3(nrm.x,1.,nrm.y)),uLight),0.)*.63;float water=texture2D(uMask,vUv).g;c=mix(c*lit,vec3(.24,.6,.7),water);float fog=1.-exp(-uDensity*uDensity*vDepth*vDepth);gl_FragColor=vec4(mix(c,vec3(.059,.136,.135),fog),1.);
#include <colorspace_fragment>
}`;
export function buildWorld(scene,data,assets,labelRoot,opts={}){
 const height=createHeightField(data.grid,data.relief),root=new THREE.Group();scene.add(root);let W=innerWidth,H=innerHeight;const lineMats=[];
 const {nx,ny,step,lng0,lat0}=data.grid,bbox=data.bbox;
 const ppos=new Float32Array(nx*ny*3),uv=new Float32Array(nx*ny*2);
 for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const lng=lng0+i*step,lat=lat0+j*step,p=project(lng,lat),k=j*nx+i;ppos.set([p.x,height.atGrid(i,j),p.z],k*3);uv.set([(lng-bbox.lng0)/(bbox.lng1-bbox.lng0),(lat-bbox.lat0)/(bbox.lat1-bbox.lat0)],k*2);}
 const idx=new Uint32Array((nx-1)*(ny-1)*6);let ii=0;for(let j=0;j<ny-1;j++)for(let i=0;i<nx-1;i++){const a=j*nx+i,b=a+1,c=a+nx,d=c+1;idx.set([a,b,c,b,d,c],ii);ii+=6;}
 const tg=new THREE.BufferGeometry();tg.setAttribute('position',new THREE.BufferAttribute(ppos,3));tg.setAttribute('uv',new THREE.BufferAttribute(uv,2));tg.setIndex(new THREE.BufferAttribute(idx,1));
 const tm=new THREE.ShaderMaterial({uniforms:{uColor:{value:assets.terrainTex},uNormal:{value:assets.normalTex},uMask:{value:assets.maskTex},uLight:{value:new THREE.Vector3(-.5,1,-.5).normalize()},uDensity:{value:.0045}},vertexShader:VERT,fragmentShader:FRAG});
 const terrain=new THREE.Mesh(tg,tm);terrain.frustumCulled=false;root.add(terrain);
 const P=[],C=[],I=[];let base=0;
 for(const ring of data.province){const vs=[];for(let i=0;i+1<ring.length;i++){const a=project(...ring[i]),b=project(...ring[i+1]),m=Math.max(1,Math.ceil(Math.hypot(a.x-b.x,a.z-b.z)/step*6));for(let k=0;k<m;k++){const q=k/m;vs.push([a.x+(b.x-a.x)*q,a.z+(b.z-a.z)*q,ring[i][0]+(ring[i+1][0]-ring[i][0])*q,ring[i][1]+(ring[i+1][1]-ring[i][1])*q]);}}for(const [x,z,lng,lat] of vs){P.push(x,height.sample(lng,lat),z,x,-2,z);C.push(.25,.44,.38,.045,.10,.10);}for(let i=0;i<vs.length-1;i++){const a=base+i*2;I.push(a,a+1,a+2,a+2,a+1,a+3);}base+=vs.length*2;}
 const sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.Float32BufferAttribute(P,3));sg.setAttribute('color',new THREE.Float32BufferAttribute(C,3));sg.setIndex(I);sg.computeVertexNormals();root.add(new THREE.Mesh(sg,new THREE.MeshLambertMaterial({vertexColors:true,side:THREE.DoubleSide})));
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(320,300),new THREE.MeshBasicMaterial({map:radial(128,[[0,'rgba(58,113,105,.38)'],[.45,'rgba(45,85,86,.25)'],[1,'rgba(0,0,0,0)']]),transparent:true,depthWrite:false}));floor.rotation.x=-Math.PI/2;floor.position.y=-2.1;root.add(floor);
 function drape(lines,{color,width,opacity=1,order=3}){const pts=[];for(const line of lines){for(let i=0;i+1<line.length;i++){const a=project(...line[i]),b=project(...line[i+1]);const seg=Math.hypot(a.x-b.x,a.z-b.z);if(Math.abs(line[i][0]-line[i+1][0])>1.0)continue;const n=Math.max(1,Math.ceil(seg/.14));for(let k=0;k<n;k++){const q=k/n,r=(k+1)/n,x=a.x+(b.x-a.x)*q,z=a.z+(b.z-a.z)*q,xx=a.x+(b.x-a.x)*r,zz=a.z+(b.z-a.z)*r;pts.push(x,height.sampleXZ(x,z)+.055,z,xx,height.sampleXZ(xx,zz)+.055,zz);}}}if(!pts.length)return null;const g=new LineSegmentsGeometry();g.setPositions(pts);const m=new LineMaterial({color,linewidth:width,transparent:true,opacity,depthWrite:false});lineMats.push(m);const l=new LineSegments2(g,m);l.frustumCulled=false;l.renderOrder=order;root.add(l);return l;}
 const layers={borders:true,cities:true,places:true};
 const borders=data.prefectures.map(p=>drape(p.rings,{color:0xd6ddd0,width:.75,opacity:.23})).filter(Boolean);
 const prov=drape(data.province,{color:0xf1e4bc,width:1.7,opacity:.88,order:5});
 const rivers=data.rivers.map(r=>drape(r.lines,{color:0x79b9ca,width:r.tier===1?1.8:1.1,opacity:r.tier===1?.85:.3,order:4})).filter(Boolean);
 const app=labelRoot.parentNode,svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.classList.add('leaders');app.insertBefore(svg,labelRoot);
 const glow=radial(64,[[0,'rgba(255,235,181,.92)'],[.22,'rgba(242,210,133,.52)'],[1,'rgba(255,232,174,0)']]);
 const pins=[],hitMeshes=[],places=[],elPlaces=document.createElement('div');elPlaces.className='places';labelRoot.appendChild(elPlaces);
 const geos={};for(const [k,c] of Object.entries(TIER)){geos[k]={stem:new THREE.CylinderGeometry(c.r*.12,c.r*.28,c.h,12),head:new THREE.SphereGeometry(c.r,22,16)};geos[k].stem.translate(0,c.h/2,0);}
 for(const a of data.attractions){const cfg=TIER[a.tier],color=new THREE.Color(data.tiers[a.tier].color),p=project(a.lng,a.lat),y0=height.sample(a.lng,a.lat),group=new THREE.Group();group.position.set(p.x,y0,p.z);
 const stem=new THREE.Mesh(geos[a.tier].stem,new THREE.MeshStandardMaterial({color,emissive:color,emissiveIntensity:.17,roughness:.3,metalness:.15}));
 const head=new THREE.Mesh(geos[a.tier].head,new THREE.MeshStandardMaterial({color,emissive:color,emissiveIntensity:.2,roughness:.2}));head.position.y=cfg.h;group.add(stem,head);
 const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:glow,color,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,opacity:.25}));sprite.position.y=cfg.h;group.add(sprite);
 const ring=new THREE.Mesh(new THREE.TorusGeometry(cfg.r*1.75,.025,6,40),new THREE.MeshBasicMaterial({color,transparent:true,opacity:.45,depthWrite:false}));ring.rotation.x=Math.PI/2;ring.position.y=.07;group.add(ring);
 const hit=new THREE.Mesh(new THREE.CylinderGeometry(cfg.r,cfg.r,cfg.h+cfg.r*2,10),new THREE.MeshBasicMaterial({visible:false}));hit.position.y=cfg.h/2;hit.userData.id=a.id;group.add(hit);hitMeshes.push(hit);root.add(group);
 const label=document.createElement('button');label.className='plabel tier-'+a.tier;label.type='button';label.innerHTML='<i class="pl-dot"></i><span></span><b>'+a.tier+'</b>';label.querySelector('span').textContent=a.name;label.style.opacity='0';label.style.pointerEvents='none';label.addEventListener('click',e=>{e.stopPropagation();opts.onSelect?.(a.id)});label.addEventListener('pointerenter',()=>opts.onHover?.(a.id));label.addEventListener('pointerleave',()=>opts.onHover?.(null));labelRoot.appendChild(label);
 const leader=document.createElementNS('http://www.w3.org/2000/svg','path');leader.setAttribute('class','leader');svg.appendChild(leader);
 const headWorld=new THREE.Vector3(p.x ,y0+cfg.h,p.z),baseWorld=new THREE.Vector3(p.x,y0,p.z);
 pins.push({id:a.id,tier:a.tier,order:cfg.order,cfg,color,group,stem,head,halo:sprite,ring,hit,label,leader,x:p.x,z:p.z,y0,headWorld,baseWorld,sh:{x:0,y:0,ok:false},sb:{x:0,y:0,ok:false},sl:{x:0,y:0,ok:false},labelShown:false,_want:false,_placed:false,act:0,actTarget:0,hovered:false,hover:0,lw:0,lh:0});
 }
 for(const c of data.cities)addPlace(c.name,c.lng,c.lat,c.level===1?'city':'county',{});for(const p of data.peaks)addPlace(p.name,p.lng,p.lat,'peak',{sub:p.ele?String(p.ele)+'m':''});for(const [i,l] of data.lakes.entries())addPlace(l.name,l.lng,l.lat,'lake',{rank:i});for(const r of data.riverLabels||[])addPlace(r.text,r.lng,r.lat,'river',{tier:r.tier});
 function addPlace(text,lng,lat,cls,extra){const e=document.createElement('div');e.className='place '+cls;e.textContent=text;if(extra.sub){const em=document.createElement('em');em.textContent=extra.sub;e.appendChild(em);}elPlaces.appendChild(e);const p=project(lng,lat);places.push({el:e,world:new THREE.Vector3(p.x,height.sample(lng,lat)+.18,p.z),s:{x:0,y:0,ok:false},lw:0,lh:0,shown:false,cls,...extra});}
 const order={city:0,peak:1,lake:2,river:3,county:4};places.sort((a,b)=>(order[a.cls]-order[b.cls])||((a.rank||0)-(b.rank||0)));
 const pinById=id=>pins.find(p=>p.id===id)||null;let activeId=null,hoverId=null,animOn=true,camera;
 const v=new THREE.Vector3();function proj(w,o){v.copy(w).project(camera);o.x=(v.x*.5+.5)*W;o.y=(-v.y*.5+.5)*H;o.ok=v.z>-1&&v.z<1&&Math.abs(v.x)<1.18&&Math.abs(v.y)<1.18;return o;}
 function overlap(r,o,g){return r.x<o.x+o.w+g&&r.x+r.w+g>o.x&&r.y<o.y+o.h+g&&r.y+r.h+g>o.y;}
 function hudRects(){const sr=app.getBoundingClientRect(),out=[];for(const sel of HUD){const el=document.querySelector(sel);if(!el||el.closest('.closed')||el.hidden||el.offsetParent===null||(sel==='#reopen'||sel==='#toast')&&!el.classList.contains('show'))continue;const r=el.getBoundingClientRect();out.push({x:r.left-sr.left-4,y:r.top-sr.top-4,w:r.width+8,h:r.height+8,hud:true});}return out;}
 function layoutPinLabels(placed){const shown=pins.filter(p=>p._want).sort((a,b)=>(b.actTarget-a.actTarget)||(b.hovered-a.hovered)||(a.order-b.order)||(b.sl.y-a.sl.y));for(const p of pins){p._placed=false;if(p._want&&!p.lw){p.lw=p.label.offsetWidth||100;p.lh=p.label.offsetHeight||30;}}
 for(const p of shown){const w=p.lw,h=p.lh,rX=w/2+15,cands=[[0,0],[-rX,0],[rX,0],[0,-h-9],[-rX,-h-7],[rX,-h-7],[0,h+7],[-rX,h+7],[rX,h+7],[0,-h*2-16]];let best=null,score=1e12;
 for(const [dx,dy] of cands){const x=Math.max(7,Math.min(W-w-7,p.sl.x+dx-w/2)),y=Math.max(90,Math.min(H-h-8,p.sl.y+dy-h));const r={x,y,w,h};let s=placed.reduce((q,o)=>q+(overlap(r,o,3)?(o.hud?30:3):0),0);if(s===0){best=r;break;}if(s<score){score=s;best=r;}}
 if(!best)best={x:Math.max(4,Math.min(W-w-4,p.sl.x-w/2)),y:Math.max(4,Math.min(H-h-4,p.sl.y-h)),w,h};p._placed=true;p._lx=best.x;p._ly=best.y;placed.push(best);
 if(Math.abs(best.x-p.sl.x+w/2)>9||Math.abs(best.y-p.sl.y+h)>9){let y=Math.max(best.y,Math.min(best.y+best.h,p.sl.y));p.leader.setAttribute('d','M'+(best.x+best.w/2)+' '+y+'L'+p.sl.x+' '+p.sl.y);p.leader.style.opacity='.55';}else p.leader.style.opacity='0';}
 for(const p of pins){const vis=p._want&&p._placed;p.labelShown=vis;p.label.style.opacity=vis?'1':'0';p.label.style.pointerEvents=vis?'auto':'none';if(vis)p.label.style.transform='translate3d('+p._lx+'px,'+p._ly+'px,0)';}
 }
 function layoutPlaces(placed){for(const q of places){proj(q.world,q.s);let want=layers.cities&&(q.cls==='city'||q.cls==='county')||(layers.places&&(q.cls==='peak'||q.cls==='river'||q.cls==='lake'));if(q.cls==='county')want=want&&camera.position.distanceTo(q.world)<80;if(q.cls==='lake')want=want&&(q.rank||0)<5;q._want=q.s.ok&&want;if(!q.lw){q.lw=q.el.offsetWidth||60;q.lh=q.el.offsetHeight||15;}const r={x:q.s.x-q.lw/2,y:q.s.y-q.lh/2,w:q.lw,h:q.lh};const show=q._want&&!placed.some(o=>overlap(r,o,2))&&r.x>0&&r.x+r.w<W&&r.y>80&&r.y+r.h<H;q.shown=show;q.el.style.opacity=show?'1':'0';if(show){q.el.style.transform='translate3d('+q.s.x+'px,'+q.s.y+'px,0) translate(-50%,-50%)';placed.push(r);}}}
 function update(dt,time,cam,camDist){camera=cam;for(const p of pins){const k=animOn?1-Math.exp(-dt*8):1;p.act+=(p.actTarget-p.act)*k;p.hover+=((p.hovered?1:0)-p.hover)*k;if(Math.abs(p.actTarget-p.act)<.002)p.act=p.actTarget;
 const pulse=animOn?Math.sin(time*2.8):0;p.head.material.emissiveIntensity=.18+p.act*.6;p.head.scale.setScalar(1+p.act*.16+p.hover*.1);p.stem.material.emissiveIntensity=.12+p.act*.12;p.halo.scale.setScalar(p.cfg.r*(2.2+p.act*.6));p.halo.material.opacity=.25+p.act*.25;p.ring.rotation.z+=animOn?dt*.2:0;p.ring.scale.setScalar(1+p.act*.12+pulse*.015*p.act);proj(p.headWorld,p.sh);proj(p.baseWorld,p.sb);proj(p.headWorld,p.sl);}
 for(const p of pins){const inView=p.sl.x>0&&p.sl.x<W&&p.sl.y>74&&p.sl.y<H;p._want=p.sl.ok&&(p.actTarget>.5||p.hovered||(inView&& (camDist<82?p.order<=2:camDist<125?p.order<=1:p.order===0)));}
 const used=hudRects();layoutPinLabels(used);layoutPlaces(used);
 }
 return {root,height,pins,hitMeshes,places,layers,pinById,update,stats(){return {meshes:root.children.length,pins:pins.length,hitMeshes:hitMeshes.length,riverPaths:rivers.length,cityCount:places.filter(p=>p.cls==='city').length,lakeCount:places.filter(p=>p.cls==='lake').length};},
 resize(w,h){W=w;H=h;for(const m of lineMats)m.resolution.set(w,h);},measure(){for(const p of pins)p.lw=0; for(const p of places)p.lw=0;},
 setActive(id){activeId=id;for(const p of pins){p.actTarget=p.id===id?1:0;p.label.classList.toggle('is-active',p.id===id);p.lw=0;}},
 setHover(id){hoverId=id;for(const p of pins)p.hovered=p.id===id;},setAnim(v){animOn=v;},
 setLayer(n,on){layers[n]=on;if(n==='borders')for(const l of borders)l.visible=on;if(n==='places')for(const l of rivers)l.visible=on;},boundsPoints(){const out=[];for(const r of data.province)for(let i=0;i<r.length;i+=Math.max(1,Math.floor(r.length/80))){const p=project(...r[i]);out.push(new THREE.Vector3(p.x,height.sample(...r[i]),p.z));}for(const p of pins)out.push(p.headWorld);return out;},
 get activeId(){return activeId},get hoverId(){return hoverId}};
}
