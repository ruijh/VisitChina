import { readFile, mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { root, regions, dir, digest, packageMap, verifyGuide } from './guides.mjs';

const base = path.resolve(process.env.VISIT_DIST_ROOT || path.join(root, '..'));
const ids = process.env.SYNC_GUIDES?.split(',').map(id => id.trim());
const selected = ids ? regions.filter(r => ids.includes(r.id)) : regions;
if (ids && selected.length !== new Set(ids).size) throw Error('Unknown guide in SYNC_GUIDES');

async function load(r) {
  const data = await readFile(path.join(base, r.output));
  if (digest(data) !== r.sha256) throw Error('Source differs from approved build: ' + r.output);
  return data;
}

// Check every input before updating any of the published pages.
for (const r of selected) await load(r);
for (const r of selected) {
  const files = packageMap(r.id, await load(r));
  await mkdir(dir(r.id), {recursive:true});
  for (const [name, data] of Object.entries(files)) {
    if (Buffer.byteLength(data) >= 50 * 1024 * 1024) throw Error('Oversize file: ' + r.id + '/' + name);
    await writeFile(path.join(dir(r.id), name), data);
  }
  console.log('Verified', r.id, await verifyGuide(r, {assemble:true}));
}
