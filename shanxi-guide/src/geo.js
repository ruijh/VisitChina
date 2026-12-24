// 山西省 WGS84 投影与高程场
export const CENTER = { lng: 112.35, lat: 37.55 };
export const SCALE = 16.0;
const COS = Math.cos(CENTER.lat * Math.PI / 180);
export function project(lng,lat){return{x:(lng-CENTER.lng)*COS*SCALE,z:-(lat-CENTER.lat)*SCALE};}
export function unproject(x,z){return{lng:x/(COS*SCALE)+CENTER.lng,lat:-z/SCALE+CENTER.lat};}
export const BASE_Y=.18;
export function createHeightField(grid,relief){
const{nx,ny,step,lng0,lat0,hmax}=grid,bin=atob(grid.heights),bytes=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)bytes[i]=bin.charCodeAt(i);
const h=new Int16Array(bytes.buffer),k=relief/hmax;
function atGrid(fx,fy){const x0=Math.max(0,Math.min(nx-2,Math.floor(fx))),y0=Math.max(0,Math.min(ny-2,Math.floor(fy))),tx=Math.max(0,Math.min(1,fx-x0)),ty=Math.max(0,Math.min(1,fy-y0)),a=h[y0*nx+x0],b=h[y0*nx+x0+1],c=h[(y0+1)*nx+x0],d=h[(y0+1)*nx+x0+1];return BASE_Y+(tx+ty<=1?a+(b-a)*tx+(c-a)*ty:d+(c-d)*(1-tx)+(b-d)*(1-ty))*k;}
return{sample:(lng,lat)=>atGrid((lng-lng0)/step,(lat-lat0)/step),sampleXZ(x,z){const g=unproject(x,z);return this.sample(g.lng,g.lat);},atGrid,hmax,nx,ny,k};}
