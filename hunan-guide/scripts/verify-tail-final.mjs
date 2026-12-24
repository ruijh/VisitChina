import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import sharp from 'sharp';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const province = path.basename(root).replace('-guide', '');
if (!['hunan', 'zhejiang'].includes(province)) throw new Error('此脚本只能运行在湖南或浙江独立目录');
const key = '__' + province + 'Map';
const targetId = province === 'hunan' ? 'hunan_museum' : 'west_lake';
const targetName = province === 'hunan' ? '湖南博物院' : '西湖';
const target = path.join(root, 'dist', province + '-3d-travel-map.html');
const out = path.join(root, 'verify');
const reportPath = path.join(out, 'verification-tail-final.json');
const tempPath = path.join(out, 'verification-tail-final.next.json');
const overview = { target: { x: 0, y: 0.6, z: 2 }, dist: 120, theta: -0.3, phi: 0.9 };
const report = {
  schema: 'tail-final-v1',
  province,
  target,
  targetId,
  targetName,
  scope: '离线成品末段：冻结、关闭侧栏后真实鼠标控制、指定图钉真实鼠标拾取',
  overview,
  phases: {},
  screenshots: {},
  checks: {},
  sourceChange: {
    scope: '两省相同的一处重叠针柱拾取消歧；未改图钉、冻结、站点或图片数据',
    reason: '修复前真实鼠标点击曾把 hunan_museum 跳到 yuelu、west_lake 跳到 lingyin；屏幕候选与圆柱射线在相邻针柱间不一致。',
    candidateFirst: true
  },
  originalFullRun: { executedByThisScript: false, status: 'not-rerun' },
  denied: [],
  errors: [],
  issues: [],
  pass: false
};
let browser;
let page;

const wait = (p, fn, arg = null, timeout = 90000) =>
  p.waitForFunction(fn, { timeout, polling: 'raf' }, arg);
const fail = message => {
  report.issues.push(message);
  console.error('未通过：' + message);
};
async function save(phase, extra = {}) {
  report.phase = phase;
  report.updatedAt = new Date().toISOString();
  Object.assign(report, extra);
  await fs.mkdir(out, { recursive: true });
  await fs.writeFile(tempPath, JSON.stringify(report, null, 2), 'utf8');
  await fs.rename(tempPath, reportPath);
}
async function shot(name) {
  const file = path.join(out, name);
  await page.screenshot({ path: file, type: 'png', timeout: 90000 });
  return file;
}
async function readOriginalFullRun() {
  const file = path.join(out, 'report.json');
  try {
    const original = JSON.parse(await fs.readFile(file, 'utf8'));
    report.originalFullRun = {
      executedByThisScript: false,
      file,
      date: original.date || null,
      pass: original.pass === true,
      issues: Array.isArray(original.issues) ? original.issues : [],
      errors: Array.isArray(original.errors) ? original.errors : [],
      stillPixel: original.checks?.stillPixel ?? null,
      clickTarget: original.checks?.clickTarget ?? null,
      clickSelected: original.checks?.clickSelected ?? null,
      note: '这是既有长流程原始结果；本脚本只独立复验末段，不重跑、不覆盖原报告，也不把原失败改成通过。即使末段复验通过，也不能替代全量长流程重跑。'
    };
  } catch (error) {
    report.originalFullRun = {
      executedByThisScript: false,
      file,
      readError: error.message,
      note: '未取得既有长流程报告；本脚本不是全量验收，不能推断全量通过。'
    };
  }
}
async function stableFrames(count = 5) {
  const start = await page.evaluate(k => window[k].state().frames, key);
  await wait(page, ({ k, start, count }) => {
    const s = window[k].state();
    return s.settled === true && s.frames >= start + count;
  }, { k: key, start, count });
  await page.evaluate(() => new Promise(resolve =>
    requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(resolve)))
  ));
  return page.evaluate(k => window[k].state(), key);
}
async function measure(id) {
  return page.evaluate(({ k, id }) => {
    const app = window[k];
    const canvas = document.getElementById('gl');
    const bounds = canvas.getBoundingClientRect();
    const pins = app.stops.map(s => {
      const p = app.pin(s.id);
      if (!p?.screen || !p?.baseScreen) return { id: s.id, visible: false, pin: p };
      const localX = (p.screen.x + p.baseScreen.x) / 2;
      const localY = (p.screen.y + p.baseScreen.y) / 2;
      const x = bounds.left + localX;
      const y = bounds.top + localY;
      const element = document.elementFromPoint(x, y);
      return {
        id: s.id,
        visible: x > 15 && x < innerWidth - 15 && y > 15 && y < innerHeight - 65 && element === canvas,
        x, y, topElement: element?.id || element?.className || element?.tagName || null,
        pin: p
      };
    });
    const firstVisible = pins.find(p => p.visible) || null;
    return { state: app.state(), pins, firstVisible, chosen: pins.find(p => p.id === id) || null };
  }, { k: key, id });
}
function conciseState(s) {
  return { activeId: s.activeId, hoverId: s.hoverId, panelOpen: s.panelOpen, settled: s.settled, frames: s.frames, cam: s.cam, viewOffset: s.viewOffset };
}
async function compareStill() {
  const beforePath = await shot('tail-final-still-a.png');
  const before = await page.evaluate(k => window[k].state(), key);
  report.screenshots.stillA = beforePath;
  await save('freeze-first-capture');
  const afterPath = await shot('tail-final-still-b.png');
  const after = await page.evaluate(k => window[k].state(), key);
  report.screenshots.stillB = afterPath;
  const [a, b] = await Promise.all([
    sharp(beforePath).raw().toBuffer({ resolveWithObject: true }),
    sharp(afterPath).raw().toBuffer({ resolveWithObject: true })
  ]);
  if (a.info.width !== b.info.width || a.info.height !== b.info.height || a.info.channels !== b.info.channels)
    throw new Error('冻结截图的尺寸或通道不一致，无法作逐像素比较');
  let changed = 0;
  let bounds = null;
  for (let i = 0; i < a.data.length; i += a.info.channels) {
    const different = Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i + 1] - b.data[i + 1]) + Math.abs(a.data[i + 2] - b.data[i + 2]) > 30;
    if (!different) continue;
    changed++;
    const x = (i / a.info.channels) % a.info.width;
    const y = Math.floor(i / a.info.channels / a.info.width);
    bounds = bounds ? [Math.min(bounds[0], x), Math.min(bounds[1], y), Math.max(bounds[2], x), Math.max(bounds[3], y)] : [x, y, x, y];
  }
  report.phases.freeze = {
    before: conciseState(before), after: conciseState(after),
    frameDelta: after.frames - before.frames,
    width: a.info.width, height: a.info.height,
    rgbThreshold: 30, stillPixel: changed, bounds,
    screenshots: [beforePath, afterPath]
  };
  console.log('冻结比较：明显变化像素=' + changed + '，帧差=' + (after.frames - before.frames) + '，截图=' + beforePath + '；' + afterPath);
  if (changed !== 0) fail('指定目标站、同一总览且冻结稳定后仍有 ' + changed + ' 个明显变化像素');
  await save('freeze-compared');
}

try {
  console.log('启动真实 Chrome：' + target);
  await save('started');
  await readOriginalFullRun();
  browser = await puppeteer.launch({
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true, timeout: 90000,
    args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist']
  });
  page = await browser.newPage();
  page.setDefaultTimeout(90000);
  await page.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  page.on('pageerror', error => report.errors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') report.errors.push(message.text()); });
  await page.setRequestInterception(true);
  page.on('request', request => {
    if (/^https?:/i.test(request.url())) {
      report.denied.push(request.url());
      request.abort().catch(error => report.errors.push(error.message));
    } else request.continue().catch(error => report.errors.push(error.message));
  });
  await page.goto(pathToFileURL(target).href, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await wait(page, k => window[k]?.ready === true, key);
  console.log('真实列表点击着陆：' + targetName + '（' + targetId + '）');
  await page.click('#panel [data-tab="list"]', { timeout: 90000 });
  await page.click('#view-list .item[data-id="' + targetId + '"]', { timeout: 90000 });
  await wait(page, ({ k, id }) => window[k].state().activeId === id, { k: key, id: targetId });
  await wait(page, () => document.querySelector('#ph-img')?.complete && document.querySelector('#ph-img').naturalWidth >= 400);
  report.phases.landing = {
    selectedViaRealListClick: true,
    state: conciseState(await page.evaluate(k => window[k].state(), key)),
    stop: await page.evaluate(({ k, id }) => window[k].stops.find(s => s.id === id), { k: key, id: targetId })
  };
  await save('landed');
  await page.evaluate(({ k, camera }) => {
    window[k].setAnim(false);
    window[k].setCamera(camera);
  }, { k: key, camera: overview });
  report.phases.freezeStableState = conciseState(await stableFrames());
  await compareStill();

  await page.click('#btn-close', { timeout: 90000 });
  await wait(page, k => window[k].state().panelOpen === false, key);
  const before = await stableFrames();
  report.phases.beforeInteraction = conciseState(before);

  console.log('关闭侧栏后执行真实左键平移。');
  await page.mouse.move(460, 410);
  await page.mouse.down();
  await page.mouse.move(610, 465, { steps: 8 });
  await page.mouse.up();
  const afterDrag = await stableFrames();

  console.log('关闭侧栏后执行真实滚轮缩放。');
  await page.mouse.move(610, 465);
  await page.mouse.wheel({ deltaY: -500 });
  const afterZoom = await stableFrames();

  console.log('关闭侧栏后执行真实右键旋转。');
  await page.mouse.move(550, 420);
  await page.mouse.down({ button: 'right' });
  await page.mouse.move(670, 475, { steps: 8 });
  await page.mouse.up({ button: 'right' });
  const afterRotate = await stableFrames();
  report.phases.controls = {
    before: conciseState(before),
    afterDrag: conciseState(afterDrag),
    afterZoom: conciseState(afterZoom),
    afterRotate: conciseState(afterRotate),
    pan: Math.hypot(afterDrag.cam.target[0] - before.cam.target[0], afterDrag.cam.target[2] - before.cam.target[2]),
    zoomBefore: afterDrag.cam.dist,
    zoomAfter: afterZoom.cam.dist,
    rotationBefore: afterZoom.cam.theta,
    rotationAfter: afterRotate.cam.theta
  };
  if (report.phases.controls.pan < 1) fail('关闭侧栏后真实左键拖拽未有效平移');
  if (afterZoom.cam.dist >= afterDrag.cam.dist) fail('关闭侧栏后真实滚轮未有效缩小相机距离');
  if (Math.abs(afterRotate.cam.theta - afterZoom.cam.theta) < 0.02) fail('关闭侧栏后真实右键拖拽未有效旋转');
  await save('controls-measured');

  const measured = await measure(targetId);
  report.phases.visiblePins = measured;
  console.log('拾取前可见首个针=' + (measured.firstVisible?.id || '无') + '；指定针=' + targetId + '；坐标=' + (measured.chosen ? measured.chosen.x.toFixed(3) + ',' + measured.chosen.y.toFixed(3) : '无'));
  const chosen = measured.chosen;
  if (!chosen?.visible) fail('指定图钉在真实鼠标操作后不是可见且未被界面遮挡的中部针柱：' + targetId);
  const beforePinPath = await shot('tail-final-before-pin.png');
  report.screenshots.beforePin = beforePinPath;
  report.phases.beforePin = { clicked: chosen, state: measured.state, screenshot: beforePinPath };
  await save('pin-before-click');

  if (chosen?.visible) {
    await page.mouse.move(chosen.x, chosen.y);
    await page.mouse.click(chosen.x, chosen.y, { delay: 40 });
    await wait(page, ({ k, id }) => window[k].state().activeId === id, { k: key, id: targetId }).catch(() => {});
    // 点击已选中的同站不会改变 activeId；仍需真实渲染帧收敛相机并重算可见针柱。
    const afterPin = await stableFrames();
    const afterMeasurement = await measure(targetId);
    const afterPinPath = await shot('tail-final-after-pin.png');
    report.screenshots.afterPin = afterPinPath;
    report.phases.afterPin = {
      expectedActiveId: targetId,
      actualActiveId: afterPin.cam && afterPin.activeId,
      state: afterPin,
      chosenAfter: afterMeasurement.chosen,
      screenshot: afterPinPath
    };
    report.checks.clickSelected = afterPin.activeId;
    console.log('真实针柱点击：期望=' + targetId + '，实际=' + afterPin.activeId + '，截图=' + beforePinPath + '；' + afterPinPath);
    if (afterPin.activeId !== targetId) fail('真实鼠标点击指定针柱后 activeId 不一致：' + targetId + ' -> ' + afterPin.activeId);
  }
  report.checks.stillPixel = report.phases.freeze.stillPixel;
  report.checks.noNetworkRequests = report.denied.length === 0;
  report.checks.noBrowserErrors = report.errors.length === 0;
  if (report.denied.length) fail('离线验收出现外部请求：' + report.denied.length + ' 个');
  if (report.errors.length) fail('浏览器捕获脚本或控制台错误：' + report.errors.length + ' 个');
  report.pass = report.issues.length === 0;
  await save('completed', { completedAt: new Date().toISOString() });
} catch (error) {
  report.errors.push(error.stack || error.message);
  report.issues.push('末段验收中止：' + error.message);
  report.pass = false;
  console.error('执行异常：' + (error.stack || error.message));
  try { await save('aborted', { completedAt: new Date().toISOString() }); }
  catch (saveError) { console.error('报告保存失败：' + saveError.message); }
} finally {
  if (browser) {
    // 本机 Chrome 偶发不响应 CDP 关闭；超时仅终止由 Puppeteer 本次创建的进程。
    const timer = setTimeout(() => {
      report.cleanup = { closeTimedOut: true, pid: browser.process()?.pid ?? null };
      console.error('清理警告：Chrome 关闭超过 15 秒，只终止本脚本启动的浏览器进程。');
      try { browser.process()?.kill(); } catch (error) {
        report.cleanup.killError = error.message;
      }
    }, 15000);
    try { await browser.close(); }
    catch (error) { report.cleanup = { ...(report.cleanup || {}), closeError: error.message }; }
    finally { clearTimeout(timer); }
    await save('closed');
  }
  console.log('末段结果=' + (report.pass ? '通过' : '未通过') + '；报告=' + reportPath);
  console.log('原长流程是否本次重跑=否；原问题保留数=' + ((report.originalFullRun.issues?.length || 0) + (report.originalFullRun.errors?.length || 0)));
}
process.exitCode = report.pass ? 0 : 1;
