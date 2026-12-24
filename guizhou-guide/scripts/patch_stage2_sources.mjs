import fs from 'fs';
const R='E:/3D地图/guizhou-guide/research/';
function patch(file,id,fn){const p=R+file;const arr=JSON.parse(fs.readFileSync(p,'utf8'));const s=arr.find(x=>x.id===id);if(!s) throw new Error('missing '+id);fn(s);fs.writeFileSync(p,JSON.stringify(arr,null,1));}
patch('stations_01_04.json','tianhetan-scenic-area',s=>{s.sources.push({title:'石头有语，花溪有请！网络达人组团走进天河潭、夜郎谷、青岩古镇',publisher:'花溪区人民政府',url:'https://www.huaxi.gov.cn/xwzx/hxyw/202602/t20260211_89496258.html',type:'government'});});
patch('stations_13_16.json','loushanguan-pass',s=>{s.sources.push({title:'央视关注娄山关：《四渡》出奇兵，胜利娄山关',publisher:'遵义市汇川区人民政府门户网站',url:'https://zyhc.gov.cn/hmzc/rwhc/lyjd/202606/t20260612_90518263.html?isMobile=true',type:'government'});});
patch('stations_09_12.json','dajiucaiping',s=>{s.summary=s.summary.replace('注意它与六盘水小韭菜坪（约2900米）是不同山峰。','注意：小韭菜坪（海拔2900.6米）位于赫章县珠市乡，与大韭菜坪不是同一山峰，两者常被混淆。').replace('构成贵州屋脊景观','构成乌蒙山巅的高山花海景观');s.highlights[0].detail=s.highlights[0].detail.replace('山脊与草甸染成紫蓝色','山脊与草甸染成紫蓝色');s.sources.push({title:'赫章——藏着十万亩紫色花海世界级奇观！',publisher:'赫章县人民政府网',url:'https://www.gzhezhang.gov.cn/xzjd/xfx/gzdt_5773201/202510/t20251017_88704600.html',type:'government'});s.sources.push({title:'天眼影像｜赫章县韭菜坪：云端花海迎客来',publisher:'贵州省人民政府',url:'https://www.guizhou.gov.cn/ztzl/lgzscs/tj/202608/t20260825_90776882.html',type:'government'});});
console.log('patched');
