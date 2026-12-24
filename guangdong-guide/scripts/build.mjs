// 构建广东单文件离线 HTML：esbuild 打包 JS，内联 CSS、内联数据包（JSON）与全部素材
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { build } from 'esbuild';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const P = (p) => path.join(ROOT, p);
const OUT_NAME = 'guangdong-3d-travel-map.html';

const t0 = Date.now();
const dataText = fs.readFileSync(P('src/generated/data.json'), 'utf8');
const dataObj = JSON.parse(dataText);
if (dataObj.stops.length !== 20 || Object.keys(dataObj.photos).length !== 20) throw new Error('data package is not the 20-stop Guangdong build');
// 内联 JSON 不能提前闭合 <script>：把 JSON 字符串里的 < 全部转成 \u003c（JSON 语义完全不变）
const dataInline = dataText.replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');

const bundle = await build({
  entryPoints: [P('src/main.js')],
  bundle: true,
  format: 'iife',
  minify: true,
  target: ['es2020'],
  write: false,
  legalComments: 'none',
  logLevel: 'warning',
  absWorkingDir: ROOT,
});
const js = bundle.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const css = fs.readFileSync(P('src/style.css'), 'utf8');
let html = fs.readFileSync(P('src/index.html'), 'utf8');
html = html.replace('/*__CSS__*/', () => css);
html = html.replace('/*__DATA__*/', () => dataInline);
html = html.replace('/*__JS__*/', () => js);
if (html.includes('/*__CSS__*/') || html.includes('/*__DATA__*/') || html.includes('/*__JS__*/')) throw new Error('placeholder not replaced');

fs.mkdirSync(P('build'), { recursive: true });
fs.mkdirSync(P('dist'), { recursive: true });
const rawPath = P('build/' + OUT_NAME);
fs.writeFileSync(rawPath, html);
const distPath = P('dist/' + OUT_NAME);
fs.writeFileSync(distPath, html);
const digest = crypto.createHash('sha256').update(html).digest('hex');
const manifest = {
  builtAt: new Date().toISOString(),
  province: '广东',
  project: 'guangdong-guide',
  input: ['src/main.js', 'src/config.js', 'src/controls.js', 'src/scene.js', 'src/tour.js', 'src/ui.js', 'src/index.html', 'src/style.css', 'src/generated/data.json'],
  output: 'dist/' + OUT_NAME,
  bytes: Buffer.byteLength(html),
  sha256: digest,
  bundle: { jsBytes: Buffer.byteLength(js), cssBytes: Buffer.byteLength(css), dataBytes: Buffer.byteLength(dataText), bundleMs: Date.now() - t0 },
  data: {
    stops: dataObj.stops.length,
    photos: Object.keys(dataObj.photos).length,
    unconfirmedLicencePhotos: dataObj.meta.counts.unconfirmedLicencePhotos,
    geo: dataObj.meta.counts,
  },
  externalRuntimeRequests: 0,
  note: '单文件离线 HTML：JS / CSS / JSON 数据 / 贴图 / 20 张照片与缩略图全部内联；无任何运行时外部 HTTP(S) 资源请求。',
};
fs.writeFileSync(P('build/build-manifest.json'), JSON.stringify(manifest, null, 2));
console.log(JSON.stringify({ bytes: manifest.bytes, sha256: digest, bundleMs: manifest.bundle.bundleMs, jsKB: Math.round(manifest.bundle.jsBytes / 1024), dataMB: +(manifest.bundle.dataBytes / 1048576).toFixed(2) }));
