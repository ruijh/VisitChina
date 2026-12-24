import fs from 'node:fs';
const html = fs.readFileSync('E:/3D地图/jiangsu-guide/dist/jiangsu-3d-travel-map.html', 'utf8');
const marker = 'window.__JIANGSU_DATA__ = ';
const start = html.indexOf(marker);
console.log('start', start, 'marker count', html.split(marker).length - 1);
const semi = html.indexOf(';</script>', start);
const close = html.indexOf('</script>', start);
console.log('semi', semi, 'close', close, 'diff', semi - start, close - start);
console.log('around close:', JSON.stringify(html.slice(close - 40, close + 20)));
const jsonSlice = html.slice(start + marker.length, semi);
console.log('json len', jsonSlice.length, 'start', jsonSlice.slice(0, 40), 'end', JSON.stringify(jsonSlice.slice(-80)));
try { const o = JSON.parse(jsonSlice); console.log('parsed OK keys', Object.keys(o).length); } catch (e) { console.log('parse err', e.message); const m = /position (\d+)/.exec(e.message); if (m) { const p = +m[1]; console.log('at', p, JSON.stringify(jsonSlice.slice(p - 120, p + 120))); } }
