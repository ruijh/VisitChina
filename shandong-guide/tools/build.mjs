// 打包：esbuild 打包 JS，与 CSS 一起内联进单个 HTML
import { build } from 'esbuild';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const res = await build({
  entryPoints: [path.join(ROOT, 'src', 'main.js')],
  bundle: true,
  format: 'iife',
  minify: true,
  target: ['es2020'],
  write: false,
  legalComments: 'none',
  logLevel: 'warning',
  absWorkingDir: ROOT,
});
let js = res.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const css = fs.readFileSync(path.join(ROOT, 'src', 'style.css'), 'utf8');
let html = fs.readFileSync(path.join(ROOT, 'src', 'index.html'), 'utf8');
html = html.replace('/*__CSS__*/', () => css).replace('/*__JS__*/', () => js);
fs.mkdirSync(path.join(ROOT, 'dist'), { recursive: true });
const out = path.join(ROOT, 'dist', 'shandong-3d-guide.html');
fs.writeFileSync(out, html);
console.log('built', out, (fs.statSync(out).size / 1048576).toFixed(2), 'MB', '| js', (js.length / 1024).toFixed(0), 'KB');
