// This file was rewritten for Inner Mongolia; unrelated province limits and sample points are not inherited.
export const CENTER={lng:111.6,lat:45.35};
const COS=Math.cos(CENTER.lat*Math.PI/180);
export function project(lng,lat){return {x:(lng-CENTER.lng)*COS*13.7,z:-(lat-CENTER.lat)*13.7};}
export function unproject(x,z){return {lng:x/(COS*13.7)+CENTER.lng,lat:-z/13.7+CENTER.lat};}
export const BASE_Y=.18;
export function createHeightField(grid,relief){
 const b=atob(grid.heights),bytes=new Uint8Array(b.length);for(let i=0;i<b.length;i++)bytes[i]=b.charCodeAt(i);
 const h=new Int16Array(bytes.buffer),{nx,ny,step,lng0,lat0,hmax}=grid,k=relief/hmax;
 function atGrid(fx,fy){const x0=Math.max(0,Math.min(nx-2,Math.floor(fx))),y0=Math.max(0,Math.min(ny-2,Math.floor(fy)));const tx=Math.max(0,Math.min(1,fx-x0)),ty=Math.max(0,Math.min(1,fy-y0));const a=h[y0*nx+x0],b=h[y0*nx+x0+1],c=h[(y0+1)*nx+x0],d=h[(y0+1)*nx+x0+1];return BASE_Y+(tx+ty<=1?a+(b-a)*tx+(c-a)*ty:d+(c-d)*(1-tx)+(b-d)*(1-ty))*k;}
 function sample(lng,lat){return atGrid((lng-lng0)/step,(lat-lat0)/step);}
 return {sample,sampleXZ(x,z){const g=unproject(x,z);return sample(g.lng,g.lat);},atGrid,hmax,nx,ny,k};
}
