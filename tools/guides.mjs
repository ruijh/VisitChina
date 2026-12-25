import { readFile } from 'node:fs/promises';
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

export async function verifyGuide(r) {
  const folder = dir(r.id);
  let data = await readFile(path.join(folder, 'map.html'));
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
  return data.length;
}
