// 打包：esbuild 把 src/main.js 打成一个 IIFE，内联进 src/index.html，输出单文件 HTML
import { build } from 'esbuild';
import fs from 'node:fs';
import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname, '..'));

const res = await build({
  entryPoints: ['src/main.js'],
  bundle: true,
  minify: true,
  format: 'iife',
  target: ['es2020'],
  write: false,
  legalComments: 'eof',
  logLevel: 'warning'
});
let js = res.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const tpl = fs.readFileSync('src/index.html', 'utf8');
if (!tpl.includes('/*__BUNDLE__*/')) throw new Error('模板缺少占位符');
const html = tpl.replace('/*__BUNDLE__*/', () => js);
fs.mkdirSync('dist', { recursive: true });
fs.writeFileSync('dist/shanghai-3d-guide.html', html);
fs.copyFileSync('dist/shanghai-3d-guide.html', '上海3D旅行导览地图.html');
console.log('built', (html.length / 1024 / 1024).toFixed(2) + ' MB', 'js', (js.length / 1024).toFixed(0) + ' KB');
