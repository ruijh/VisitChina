import assert from 'node:assert/strict';
import { readFile, readdir, stat, access } from 'node:fs/promises';
import path from 'node:path';
import { out, regions, dir, verifyGuide } from './guides.mjs';

const get = file => readFile(path.join(out, file), 'utf8');
const home = await get('index.html');
const manifest = JSON.parse(await get('deployment-manifest.json'));
const credits = JSON.parse(await get('photo-credits.json'));
const ids = regions.map(r => r.id);
const totals = { guides:ids.length, stops:0, photos:0, bytes:0 };
assert.equal(new Set(ids).size, 34);
assert.equal(ids.length, 34);
assert.deepEqual(manifest.published, ids);
assert.deepEqual(manifest.pending, []);
assert.deepEqual((await readdir(path.join(out,'guide'))).sort(), [...ids].sort());
assert.equal(credits.length, ids.length);
assert.equal(home.match(/<article class="province is-published"/g)?.length, ids.length);
assert.ok(!home.includes('{{'), 'Unrendered homepage placeholder');
assert.equal(home.match(/<a class="atlas-region\b/g)?.length, ids.length);
assert.equal(home.match(/<path class="land" d="M/g)?.length, ids.length);
assert.ok(home.includes('href="images/atlas-relief.webp"'));
await access(path.join(out,'images/atlas-relief.webp'));

for (const r of regions) {
  const link = 'href="guide/' + r.id + '/"';
  assert.ok(home.includes(link + ' data-guide="' + r.id + '" aria-label="' + r.name + '三维旅行地图"'), 'Incorrect region link: ' + r.id);
  assert.equal(home.split(link).length - 1, 2, 'Missing card or atlas link: ' + r.id);
  const shell = await readFile(path.join(dir(r.id),'index.html'), 'utf8');
  assert.ok(shell.includes('<meta name="visit-china-id" content="' + r.id + '">'));
  assert.ok(shell.includes('<iframe src="map.html"'));
  assert.ok(shell.includes('value="' + r.id + '" selected'));
  assert.deepEqual([...shell.matchAll(/<option value="([^"]+)"/g)].map(match => match[1]), ids);
  const credit = credits.find(c => c.province === r.name);
  assert.ok(credit?.artist && credit.license && credit.page.startsWith('https://'), 'Cover credit: ' + r.id);
  assert.equal(credit.cover, '/images/' + r.id + '.webp');
  await access(path.join(out, credit.cover));
  const files = await readdir(dir(r.id));
  for (const file of files) {
    const info = await stat(path.join(dir(r.id), file));
    assert.ok(info.size < 50 * 1024 * 1024, r.id + '/' + file + ' exceeds 50 MiB');
  }
  totals.bytes += await verifyGuide(r);
  totals.stops += r.stations;
  totals.photos += r.photos;
}
for (const name of ['style.css','app.js','favicon.svg','vc-guide.css','guide-shell.js','.nojekyll','LICENSE.txt']) {
  await access(path.join(out, name));
}
for (const match of home.matchAll(/<img[^>]*\ssrc="([^"]+)"/g)) await access(path.join(out, match[1]));
console.log('Verified all published maps against original SHA-256 digests:', totals);
