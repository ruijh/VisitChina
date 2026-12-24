import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const publicDir = path.join(root, 'public');
const manifest = JSON.parse(await fs.readFile(path.join(publicDir, 'deployment-manifest.json'), 'utf8'));
const errors = [];
let totalBytes = 0;
const check = (condition, message) => { if (!condition) errors.push(message); };
const exists = async file => !!(await fs.stat(file).catch(() => null));
const home = await fs.readFile(path.join(publicDir, 'index.html'), 'utf8');
check((home.match(/<article class="province /g) || []).length === 25, 'Expected 25 destination cards');
check((home.match(/<article class="province is-published"/g) || []).length === 16, 'Expected 16 working guide links');
check(!home.includes('{{'), 'Unrendered homepage placeholder');
for (const id of manifest.published) {
  const outFile = path.join(publicDir, 'guide', id, 'index.html');
  const output = await fs.readFile(outFile, 'utf8');
  const prefix = '<!doctype html>\n<meta name="visit-china-id" content="' + id + '">\n<link rel="stylesheet" href="/VisitChina/vc-guide.css">\n<script src="/VisitChina/guide-shell.js" defer></script>';
  const original = output.slice(prefix.length).replace('</body><!--VC-PUBLISHER-->', '</body>');
  check(output.startsWith(prefix) && output.indexOf('<!--VC-PUBLISHER-->') === output.lastIndexOf('<!--VC-PUBLISHER-->') && output.includes('</body><!--VC-PUBLISHER-->'), 'Unexpected host navigation: ' + id);
  check(original.includes('<canvas') && /<html[\s>]/i.test(original) && /<\/html>\s*$/i.test(original), 'Incomplete original guide: ' + id);
  // The auxiliary links and marker must be the only additions to the original build.
  const sourceDir = path.join(root, id, 'dist');
  const sourceName = (await fs.readdir(sourceDir).catch(() => [])).find(name => name.endsWith('.html'));
  if (sourceName) {
    const source = await fs.readFile(path.join(sourceDir, sourceName), 'utf8');
    check(output === source.replace(/<!doctype html>/i, prefix).replace('</body>', '</body><!--VC-PUBLISHER-->'), 'Published guide differs from its source: ' + id);
  } else check(false, 'Source build not available for comparison: ' + id);
  totalBytes += Buffer.byteLength(output);
}
for (const id of manifest.pending) {
  check(!await exists(path.join(publicDir, 'guide', id)), 'Pending guide exposed: ' + id);
  const start = home.indexOf('<article class="province pending" id="' + id + '"');
  const end = home.indexOf('</article>', start);
  check(start >= 0 && end > start && !home.slice(start, end).includes('href="guide/' + id), 'Invalid pending card: ' + id);
}
for (const name of ['style.css', 'app.js', 'favicon.svg', 'vc-guide.css', 'guide-shell.js', '.nojekyll', 'LICENSE.txt']) check(await exists(path.join(publicDir, name)), 'Missing public file: ' + name);
for (const match of home.matchAll(/<img[^>]*\ssrc="([^"]+)"/g)) {
  check(await exists(path.join(publicDir, match[1].replace(/^\.\//, ''))), 'Missing cover: ' + match[1]);
}
const credits = JSON.parse(await fs.readFile(path.join(publicDir, 'photo-credits.json'), 'utf8'));
for (const credit of credits) check(credit.artist && credit.license && credit.page && await exists(path.join(publicDir, credit.cover)), 'Incomplete cover attribution: ' + credit.province);
console.log(JSON.stringify({ok: !errors.length, published: manifest.published.length, pending: manifest.pending.length, coverCredits: credits.length, totalGuideBytes: totalBytes, errors}));
if (errors.length) process.exit(1);
