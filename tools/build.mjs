// 打包单文件 HTML：esbuild 打包 three.js 与应用代码，内联样式、数据、纹理与照片
// 用法：node tools/build.mjs
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const APP = path.join(ROOT, 'anhui-map');
const SRC = path.join(APP, 'src');
const BUILD = path.join(APP, 'build');
const DIST = path.join(APP, 'dist');

const b64 = async (file, mime) => `data:${mime};base64,${(await fs.readFile(file)).toString('base64')}`;

const data = JSON.parse(await fs.readFile(path.join(BUILD, 'data.json'), 'utf8'));
data.assets = {
  terrain: await b64(path.join(BUILD, 'terrain.jpg'), 'image/jpeg'),   // 纯色底图
  normal: await b64(path.join(BUILD, 'normal.jpg'), 'image/jpeg'),     // R/G 法线 x/z，B 大尺度阴影
  mask: await b64(path.join(BUILD, 'mask.png'), 'image/png')           // R 省域，G 水面
};

let photos = 0;
for (const a of data.attractions) {
  if (!a.photo) continue;
  const f = path.join(BUILD, a.photo.file);
  try {
    a.photo.src = await b64(f, 'image/jpeg');
    photos++;
  } catch (e) {
    console.warn('照片缺失', a.id, e.message);
    a.photo = null;
  }
}

const css = await fs.readFile(path.join(SRC, 'style.css'), 'utf8');
const tpl = await fs.readFile(path.join(SRC, 'index.template.html'), 'utf8');

const res = await build({
  entryPoints: [path.join(SRC, 'main.js')],
  bundle: true,
  format: 'iife',
  minify: true,
  target: ['es2020'],
  write: false,
  legalComments: 'none',
  logLevel: 'warning'
});
const js = res.outputFiles[0].text;

const safeJson = JSON.stringify(data).replace(/<\//g, '<\\/');
const safeJs = js.replace(/<\/script/gi, '<\\/script');

const html = tpl
  .replace('/*__CSS__*/', () => css)
  .replace('/*__DATA__*/', () => safeJson)
  .replace('/*__APP__*/', () => safeJs);

await fs.mkdir(DIST, { recursive: true });
const out = path.join(DIST, 'anhui-3d-travel-map.html');
await fs.writeFile(out, html, 'utf8');

const kb = (n) => (n / 1024).toFixed(0) + ' KB';
console.log('输出', out);
console.log('大小', kb(Buffer.byteLength(html)), '| 应用脚本', kb(js.length), '| 照片', photos, '/', data.attractions.length);
