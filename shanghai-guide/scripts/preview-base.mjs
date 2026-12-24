// 调试用：把底图数据画成 PNG，检查行政区、黄浦江、苏州河、地铁、道路是否对齐
import fs from 'node:fs';
import sharp from 'sharp';
import { wgs84ToGcj02, project } from './geo.mjs';

const read = (f) => JSON.parse(fs.readFileSync('raw/' + f, 'utf8'));
const districts = read('shanghai_districts.json');
const toPt = (lat, lng, gcj) => project(...(gcj ? [lat, lng] : wgs84ToGcj02(lat, lng)));
function ringsOf(el, gcj) {
  const out = [];
  if (el.geometry) out.push(el.geometry.map((p) => toPt(p.lat, p.lon, gcj)));
  for (const m of el.members || []) if (m.geometry) out.push(m.geometry.map((p) => toPt(p.lat, p.lon, gcj)));
  return out;
}
function render(name, view, size, o = {}) {
  const [minX, minY, maxX, maxY] = view;
  const W = size, H = Math.round((size * (maxY - minY)) / (maxX - minX));
  const sx = (x) => ((x - minX) / (maxX - minX)) * W;
  const sy = (y) => ((y - minY) / (maxY - minY)) * H;
  const path = (pts, close) => 'M' + pts.map((p) => sx(p[0]).toFixed(1) + ',' + sy(p[1]).toFixed(1)).join('L') + (close ? 'Z' : '');
  let svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '"><rect width="100%" height="100%" fill="#0b1a2e"/>';
  const hues = ['#24406a', '#2a4a78', '#203a60', '#2f5488', '#274472', '#32598f'];
  districts.features.forEach((f, i) => {
    const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
    for (const poly of polys) for (const ring of poly) svg += '<path d="' + path(ring.map((c) => project(c[1], c[0])), true) + '" fill="' + hues[i % hues.length] + '" stroke="#6f9bd8" stroke-width="0.6"/>';
  });
  for (const f of ['osm_lakes.json']) for (const el of read(f).elements) for (const r of ringsOf(el, false)) svg += '<path d="' + path(r, true) + '" fill="#0e3b66" stroke="#39c0ff" stroke-width="0.6"/>';
  if (o.roads) {
    for (const f of ['osm_primary.json', 'osm_trunk_core.json', 'osm_motorway.json']) {
      if (!fs.existsSync('raw/' + f)) continue;
      for (const el of read(f).elements) if (el.geometry) svg += '<path d="' + path(el.geometry.map((p) => toPt(p.lat, p.lon, false)), false) + '" fill="none" stroke="' + (f.includes('motorway') ? '#e0b060' : '#8fa9d0') + '" stroke-width="' + (f.includes('primary') ? 0.7 : 1.1) + '" opacity="0.75"/>';
    }
  }
  for (const el of read('osm_river_line.json').elements) if (el.geometry) svg += '<path d="' + path(el.geometry.map((p) => toPt(p.lat, p.lon, false)), false) + '" fill="none" stroke="#39c0ff" stroke-width="' + (o.river || 6) + '" stroke-linejoin="round" stroke-linecap="round"/>';
  for (const el of read('osm_suzhou.json').elements) for (const r of ringsOf(el, false)) svg += '<path d="' + path(r, false) + '" fill="none" stroke="#7fd8ff" stroke-width="' + (o.suzhou || 2) + '" stroke-linejoin="round"/>';
  if (o.metro) for (const el of read('osm_metro.json').elements) for (const m of el.members || []) if (m.geometry) svg += '<path d="' + path(m.geometry.map((p) => toPt(p.lat, p.lon, false)), false) + '" fill="none" stroke="' + (el.tags?.colour || '#ffcc00') + '" stroke-width="1.2" opacity="0.9"/>';
  svg += '</svg>';
  return sharp(Buffer.from(svg)).png().toFile('raw/preview_' + name + '.png').then(() => console.log('wrote raw/preview_' + name + '.png', W, H));
}
await render('core2', [-22, -20, 22, 20], 1500, { river: 7, suzhou: 3, roads: true, metro: false });
