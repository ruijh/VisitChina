import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

export const root = fileURLToPath(new URL('../', import.meta.url));
export const out = path.join(root, 'public');
export const regions = JSON.parse(await readFile(path.join(root, 'site/regions.json'), 'utf8'));
export const digest = data => createHash('sha256').update(data).digest('hex');
export const dir = id => path.join(out, 'guide', id);

// Keep both terrain scripts below 50 MiB. The original application reads the
// template synchronously, so the two scripts must run in document order.
const marker = '<template id="taiwan-terrain">';
const chunks = ['terrain-1.js', 'terrain-2.js'];
const scripts = chunks.map(file => '<script src="' + file + '"></script>').join('');
const prefix = 'document.getElementById("taiwan-terrain").content.append("';
const suffix = '");\n';

export function packageMap(id, source) {
  if (id !== 'taiwan-guide') return { 'map.html': source };
  const html = source.toString('utf8');
  const start = html.indexOf(marker) + marker.length;
  const end = html.indexOf('</template>', start);
  if (start < marker.length || end <= start) throw Error('Missing terrain template');
  const terrain = html.slice(start, end);
  if (/[^A-Za-z0-9+/=]/.test(terrain)) throw Error('Unexpected terrain encoding');
  const mid = Math.ceil(terrain.length / 8) * 4;
  return {
    'map.html': html.slice(0, start) + '</template>' + scripts + html.slice(end + '</template>'.length),
    [chunks[0]]: prefix + terrain.slice(0, mid) + suffix,
    [chunks[1]]: prefix + terrain.slice(mid) + suffix
  };
}

// Some releases infer a bottom drawer from the viewport width alone. Use the
// same media query as the side panels for their camera offsets, without
// changing the mobile navigation logic. Only these exact edits are reversible.
const landscapeCSS = await readFile(path.join(root,'site/map-landscape.css'),'utf8');
const query = landscapeCSS.match(/^@media (.+) \{$/m)[1];
const landscape = 'matchMedia(' + JSON.stringify(query) + ').matches';
function cameraRule(id) {
  if (['yunnan-guide','xinjiang-guide','xizang-guide'].includes(id)) {
    const before = 'w<=700,';
    return [before, 'w<=700&&!'+landscape+','];
  }
  if (['macau-guide','liaoning-guide','jilin-guide','heilongjiang-guide'].includes(id)) {
    const before = '.setViewOffset(innerWidth,innerHeight,(t-i)/2,e/2,innerWidth,innerHeight)';
    const offset = '(document.getElementById("panel").offsetWidth-document.getElementById("directory").offsetWidth)/2';
    return [before, before.replace('(t-i)/2,e/2',landscape+'?'+offset+':(t-i)/2,'+landscape+'?0:e/2')];
  }
  if (id === 'hongkong-guide') {
    const before = 't?0:((se.panelOpen?365:0)-(n?320:0))/2,t?((se.panelOpen?.45:n?.33:0)*innerHeight+50)/2:0';
    const offset = '(se.panelOpen?document.getElementById("panel").offsetWidth:n?-document.getElementById("directory").offsetWidth:0)/2';
    const [x,y] = before.split(',');
    return [before, landscape+'?'+offset+':'+x+','+landscape+'?0:'+y];
  }
}

// Keep the page fix inline for file:// use.
const start = '<!--VisitChina:layout-start-->', end = '<!--VisitChina:layout-end-->';
const layout = start + '\n<style id="vc-map-layout">\n' +
  await readFile(path.join(root,'site/map-layout.css'),'utf8') +
  landscapeCSS +
  '</style>\n<script id="vc-map-placement">\n' +
  await readFile(path.join(root,'site/map-layout.js'),'utf8') +
  '</script>\n' + end;

export async function verifyGuide(r, {assemble = false} = {}) {
  const folder = dir(r.id);
  const file = path.join(folder, 'map.html');
  const page = await readFile(file,'utf8');
  const close = page.lastIndexOf('</body>');
  const layoutStart = page.lastIndexOf(start,close);
  const hasLayout = layoutStart >= 0;
  if (close < 0 || (hasLayout && !page.endsWith(end,close))) throw Error('Invalid layout wrapper: ' + r.id);
  const split = hasLayout ? layoutStart : close;
  const current = page.slice(split,close) === layout;
  let clean = page.slice(0,split) + page.slice(close);
  const rule = cameraRule(r.id);
  if (rule) {
    const [before,after] = rule;
    const applied = clean.includes(after);
    if (!applied && !assemble) throw Error('Missing landscape camera: '+r.id);
    if (applied) clean = clean.replace(after, () => before);
    if (!clean.includes(before) || clean.indexOf(before) !== clean.lastIndexOf(before)) {
      throw Error('Unexpected camera code: '+r.id);
    }
  }
  let data = Buffer.from(clean);
  if (r.id === 'taiwan-guide') {
    const terrain = [];
    for (const file of chunks) {
      const js = await readFile(path.join(folder, file), 'utf8');
      if (!js.startsWith(prefix) || !js.endsWith(suffix)) throw Error('Invalid ' + file);
      terrain.push(js.slice(prefix.length, -suffix.length));
    }
    data = Buffer.from(data.toString('utf8').replace(marker + '</template>' + scripts,
      () => marker + terrain.join('') + '</template>'));
  }
  if (digest(data) !== r.sha256) throw Error('Unverified release: ' + r.id);
  const original = rule ? clean.replace(rule[0], () => rule[1]) : clean;
  if (!current || (rule && !page.includes(rule[1]))) {
    if (!assemble) throw Error('Missing or outdated map layout: ' + r.id);
    const bodyEnd = original.lastIndexOf('</body>');
    await writeFile(file, original.slice(0,bodyEnd) + layout + original.slice(bodyEnd));
  }
  return data.length;
}
