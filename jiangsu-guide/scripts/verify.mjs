import puppeteer from "puppeteer-core";
import fs from "node:fs";
import fsp from "node:fs/promises";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath, pathToFileURL } from "node:url";
import sharp from "sharp";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const P = (...p) => path.join(ROOT, ...p);
const TARGET = P("dist", "jiangsu-3d-travel-map.html");
const URL_ = pathToFileURL(TARGET).href;
const OUT = P("verify");
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const KEY = "__jiangsuMap";
const DATASET = "__JIANGSU_DATA__";
const WARN = "授权未确认：公开再利用前须先获得权利人许可。本图仅用于地点示意，页面与数据保留来源记录。";
const UNAUTH = ["qinhu", "redcrown", "xiangwang"];
const sha256 = (buf) => crypto.createHash("sha256").update(buf).digest("hex");
const wait = (page, fn, arg = null, timeout = 90000) => page.waitForFunction(fn, { timeout, polling: 200 }, arg);
const pause = (ms) => new Promise((r) => setTimeout(r, ms));

await fsp.mkdir(OUT, { recursive: true });

// 旧失败报告移入 failed-history 保留
let archived = null;
const oldReport = path.join(OUT, "report.json");
if (fs.existsSync(oldReport)) {
  try {
    const old = JSON.parse(await fsp.readFile(oldReport, "utf8"));
    if (old.pass !== true) {
      const dir = path.join(OUT, "failed-history", new Date().toISOString().replace(/[:.]/g, "-"));
      await fsp.mkdir(dir, { recursive: true });
      await fsp.rename(oldReport, path.join(dir, "report.json"));
      for (const name of ["verification-summary.json"]) {
        if (fs.existsSync(path.join(OUT, name))) await fsp.rename(path.join(OUT, name), path.join(dir, name));
      }
      if (fs.existsSync(path.join(OUT, "data-audit.json"))) await fsp.copyFile(path.join(OUT, "data-audit.json"), path.join(dir, "data-audit.json"));
      for (const name of fs.readdirSync(OUT)) {
        if (/^(station_|overview|collapsed|iframe|mobile|smoke)/.test(name)) {
          const src = path.join(OUT, name);
          if (fs.statSync(src).isFile()) await fsp.rename(src, path.join(dir, name));
        }
      }
      archived = path.relative(ROOT, dir);
      console.log("旧失败报告已归档到", archived);
    }
  } catch (e) {
    console.warn("归档旧报告失败（继续执行）：", e.message);
  }
}

const htmlBufStart = fs.readFileSync(TARGET);
const report = {
  province: "jiangsu",
  target: TARGET,
  generatedAt: new Date().toISOString(),
  htmlSha256: null, htmlSha256End: null, htmlBytes: null, htmlUnchanged: false,
  archivedPreviousFailure: archived,
  data: [], ids: [], tierRendering: [],
  checks: {}, stations: [], denied: [], errors: [], issues: [], pass: false
};
report.htmlSha256 = sha256(htmlBufStart);
report.htmlBytes = htmlBufStart.length;
const fail = (message) => { report.issues.push(message); console.error("ISSUE", message); };
async function save() {
  await fsp.writeFile(path.join(OUT, "report.json"), JSON.stringify(report, null, 2));
  const summary = {
    pass: !!report.pass, province: "jiangsu", generatedAt: report.generatedAt,
    htmlPath: path.relative(ROOT, TARGET), htmlBytes: report.htmlBytes, htmlSha256: report.htmlSha256,
    htmlSha256End: report.htmlSha256End, htmlUnchanged: report.htmlUnchanged,
    stations: report.stations.length,
    errors: report.errors, issues: report.issues, denied: report.denied,
    checks: report.checks,
    dataAudit: { pass: report.checks.dataAudit?.pass, sha256: report.checks.dataAudit?.sha256, issues: report.checks.dataAudit?.issues }
  };
  await fsp.writeFile(path.join(OUT, "verification-summary.json"), JSON.stringify(summary, null, 2));
}
let browser;
async function setupPage(page, intercept = false) {
  page.setDefaultTimeout(120000);
  page.on("pageerror", (e) => report.errors.push("pageerror: " + e.message));
  page.on("console", (m) => { if (m.type() === "error") report.errors.push("console: " + m.text()); });
  if (intercept) await page.setRequestInterception(true);
  page.on("request", (req) => {
    if (/^https?:/i.test(req.url())) {
      report.denied.push(req.url());
      if (intercept) req.abort().catch(() => {});
      else req.continue().catch(() => {});
    } else if (intercept) req.continue().catch(() => {});
  });
}
const camWait = (page, arg = null, timeout = 20000) => page.waitForFunction(
  (k) => { const s = window[k].state(); return s.cam.settled && s.viewOffset[0] === 0 && s.viewOffset[1] === 0; }, { timeout, polling: 150 }, KEY
);

try {
  browser = await puppeteer.launch({
    executablePath: CHROME, headless: true, timeout: 90000,
    args: ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setupPage(page, true);
  await page.goto(URL_, { waitUntil: "domcontentloaded", timeout: 120000 });
  await wait(page, (k) => window[k]?.ready === true, KEY, 120000);
  console.log("页面就绪");

  // ---------------- A. 数据集、内联资源、初始 UI ----------------
  report.data = await page.evaluate((D) => window[D].attractions.map((a) => ({
    id: a.id, name: a.name, tier: a.tier, city: a.city, county: a.county, lat: a.lat, lng: a.lng,
    objectKind: a.objectKind, coordSource: a.coordSource, coordNotes: a.coordNotes, coordAccuracy: a.coordAccuracy, level: a.level,
    start: a.summary, highlights: a.highlights, tips: a.tips, practical: a.practical, sources: a.sources,
    photo: { title: a.photo.title, artist: a.photo.artist, license: a.photo.license, licenseStatus: a.photo.licenseStatus, licenseWarning: a.photo.licenseWarning, page: a.photo.page, sourceType: a.photo.sourceType, checked: a.photo.checked, w: a.photo.w, h: a.photo.h, finalSha256: a.photo.finalSha256, inline: String(a.photo.src || "").startsWith("data:image/jpeg;base64,") }
  })), DATASET);
  report.ids = await page.evaluate((k) => window[k].stops.map((s) => s.id), KEY);
  const dataChecks = {
    stationCount20: report.data.length === 20,
    uniqueIds20: new Set(report.ids).size === 20,
    orderMatches: JSON.stringify(report.ids) === JSON.stringify(report.data.map((a) => a.id)),
    allPhotosInlineJpeg: report.data.every((a) => a.photo.inline),
    allChecked: report.data.every((a) => a.photo.checked === true),
    highlights5: report.data.every((a) => a.highlights.length >= 5),
    tips3: report.data.every((a) => a.tips.length >= 3),
    practical6: report.data.every((a) => ["ticket", "booking", "hours", "transport", "bestSeason", "duration"].every((x) => typeof a.practical[x] === "string" && a.practical[x].length > 4)),
    practicalOfficial: report.data.every((a) => JSON.stringify(a.practical).includes("官方")),
    repPointInfo: report.data.every((a) => a.objectKind && a.coordNotes && a.coordAccuracy && /^https?:\/\//.test(a.coordSource)),
    unconfirmedList: JSON.stringify(report.data.filter((a) => a.photo.licenseStatus === "unconfirmed").map((a) => a.id).sort()) === JSON.stringify(UNAUTH.slice().sort()),
    confirmedOpen17: report.data.filter((a) => a.photo.licenseStatus === "confirmed-open").length === 17,
    unconfirmedWarningExact: report.data.filter((a) => a.photo.licenseStatus === "unconfirmed").every((a) => a.photo.licenseWarning === WARN),
    allSourcesHttp: report.data.every((a) => /^https?:\/\//.test(a.photo.page) && a.sources.every((u) => /^https?:\/\//.test(u)))
  };
  const failedData = Object.entries(dataChecks).filter(([, ok]) => !ok).map(([k]) => k);
  if (failedData.length) fail("数据集检查失败：" + failedData.join(","));
  report.checks.dataChecks = dataChecks;

  report.tierRendering = await page.evaluate(({ k, D }) => window[k].stops.map((s) => {
    const pin = window[k].pin(s.id), tier = window[D].tiers[s.tier];
    return { id: s.id, tier: s.tier, color: pin.ringColor, expectedColor: tier.color, height: pin.height, radius: pin.radius };
  }), { k: KEY, D: DATASET });
  const tierHeights = { S: 6.6, A: 4.7, B: 3.3 };
  report.checks.tierRendering = {
    allMatch: report.tierRendering.every((x) => x.color.toLowerCase() === x.expectedColor.toLowerCase() && x.height === tierHeights[x.tier] && x.height > 0),
    heights: tierHeights
  };
  if (!report.checks.tierRendering.allMatch) fail("图钉颜色或高度与等级配置不一致");

  // 全局许可警示 UI（桌面横幅 + 目录提示 + 页脚）
  report.checks.licenseUi = await page.evaluate((warn) => {
    const banner = document.getElementById("license-banner");
    const note = document.getElementById("license-note");
    const credits = document.getElementById("credits");
    const names = { qinhu: "溱湖", redcrown: "盐城丹顶鹤湿地", xiangwang: "项王故里" };
    const bannerText = banner ? banner.textContent : "";
    const noteText = note ? note.textContent : "";
    const creditsText = credits ? credits.textContent : "";
    return {
      bannerVisible: !!banner && banner.getBoundingClientRect().width > 100 && banner.getBoundingClientRect().height > 10,
      bannerHasWarning: bannerText.includes(warn), bannerHasAllNames: Object.values(names).every((n) => bannerText.includes(n)),
      listNoteHasWarning: noteText.includes(warn), listNoteHasAllNames: Object.values(names).every((n) => noteText.includes(n)),
      creditsHasWarning: creditsText.includes(warn), creditsHasSources: creditsText.includes("OpenStreetMap") && creditsText.includes("Mapzen") && creditsText.includes("DataV"),
      bannerText, noteText: noteText.slice(0, 220), creditsText: creditsText.slice(0, 320)
    };
  }, WARN);
  const licFailed = Object.entries(report.checks.licenseUi).filter(([k, v]) => typeof v === "boolean" && (k.startsWith("banner") || k.startsWith("listNote") || k.startsWith("creditsHas")) && v !== true).map(([k]) => k);
  if (licFailed.length) fail("全局许可警示 UI 检查失败：" + licFailed.join(","));

  await wait(page, () => document.querySelector("#ph-img")?.complete && document.querySelector("#ph-img").naturalWidth >= 400);
  await page.screenshot({ path: path.join(OUT, "overview.png") });
  report.checks.initial = await page.evaluate((k) => ({
    activeId: window[k].state().activeId, tourText: document.getElementById("t-st").textContent,
    panelOpen: window[k].state().panelOpen, title: document.querySelector("#view-detail h2")?.textContent,
    photo: window[k].photo().w
  }), KEY);
  if (!report.checks.initial.tourText.includes("共 20 站") || report.checks.initial.photo < 400) fail("初始导览条或详情照片异常");

  // 图层开关真实点击
  await page.click('#layers button[data-layer="places"]');
  const layerOff = await page.evaluate(() => document.querySelector('#layers button[data-layer="places"]').getAttribute("aria-pressed"));
  await page.click('#layers button[data-layer="places"]');
  const layerOn = await page.evaluate(() => document.querySelector('#layers button[data-layer="places"]').getAttribute("aria-pressed"));
  report.checks.layerToggle = { off: layerOff, on: layerOn, ok: layerOff === "false" && layerOn === "true" };
  if (!report.checks.layerToggle.ok) fail("图层开关真实点击无效");

  // ---------------- B. 自动导览：推进 / 暂停冻结 / 继续推进 ----------------
  console.log("检测自动导览推进与暂停");
  await page.click("#t-play");
  await wait(page, (k) => window[k].state().tour.index >= 1, KEY, 90000);
  report.checks.autoProgress = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId, tourText: document.getElementById("t-st").textContent }), KEY);
  if (report.checks.autoProgress.tour.index < 1 || !report.checks.autoProgress.tour.on) fail("自动导览未推进到下一站");
  await page.click("#t-play");
  const pausedBefore = await page.evaluate((k) => window[k].state().tour, KEY);
  await pause(900);
  const pausedAfter = await page.evaluate((k) => window[k].state().tour, KEY);
  report.checks.pause = { state: pausedAfter, before: pausedBefore };
  if (!pausedAfter.paused || !pausedAfter.on || pausedAfter.phase !== pausedBefore.phase || pausedAfter.t !== pausedBefore.t) fail("暂停没有冻结导览计时");
  await page.click("#t-play");
  await wait(page, (k) => window[k].state().tour.paused === false, KEY, 15000);
  await wait(page, (k) => window[k].state().tour.index >= 2, KEY, 90000);
  report.checks.resume = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId }), KEY);
  if (report.checks.resume.tour.index < 2) fail("继续导览后未继续推进");
  await page.click("#btn-reset");
  await wait(page, (k) => window[k].state().tour.on === false, KEY, 15000);

  // ---------------- C. 20 站列表逐一真实点击 ----------------
  console.log("逐一点击列表 20 站");
  const PRACT = ["ticket", "booking", "hours", "bestSeason", "transport", "duration"];
  const PRACT_KEYS = PRACT;
  for (let i = 0; i < report.ids.length; i++) {
    const id = report.ids[i];
    console.log("站点", i + 1, "/", report.ids.length, id);
    await page.click('#panel [data-tab="list"]');
    await page.click('#view-list .item[data-id="' + id + '"]');
    await wait(page, ({ k, id }) => window[k].state().activeId === id && window[k].pin(id)?.glow > 0.995, { k: KEY, id }, 30000);
    await wait(page, () => document.querySelector("#ph-img")?.complete && document.querySelector("#ph-img").naturalWidth >= 400, null, 20000);
    const row = await page.evaluate(({ k, D, id }) => {
      const app = window[k], a = window[D].attractions.find((x) => x.id === id), pin = app.pin(id), xy = app.project(a.lng, a.lat);
      const img = document.querySelector("#ph-img"), cap = document.querySelector("#view-detail figcaption");
      const info = app.photo();
      const dds = [...document.querySelectorAll("#view-detail dl.prac.info dd")].map((el) => el.textContent.trim());
      const dts = [...document.querySelectorAll("#view-detail dl.prac.info dt")].map((el) => el.textContent.trim());
      const repDds = [...document.querySelectorAll("#view-detail dl.prac.rep dd")].map((el) => el.textContent.trim());
      return {
        id, title: document.querySelector("#view-detail h2")?.textContent, expected: app.stops.find((x) => x.id === id).name,
        active: app.state().activeId,
        pin: { x: Math.round(pin.x * 1000) / 1000, z: Math.round(pin.z * 1000) / 1000, glow: +pin.glow.toFixed(3), light: +pin.emissive.toFixed(2), halo: +pin.haloOpacity.toFixed(2), beam: pin.beam, activeLabel: pin.labelOn },
        xy: { x: Math.round(xy.x * 1000) / 1000, z: Math.round(xy.z * 1000) / 1000 },
        image: { width: img?.naturalWidth || 0, height: img?.naturalHeight || 0, inline: String(img?.currentSrc || img?.src || "").startsWith("data:image/"), caption: cap?.textContent || "" },
        photo: { page: a.photo.page, artist: a.photo.artist, license: a.photo.license, status: a.photo.licenseStatus },
        coord: a.coordSource, objectKind: a.objectKind, coordAccuracy: a.coordAccuracy, coordNotes: a.coordNotes,
        counts: [document.querySelectorAll("#view-detail .sec:not(.tips):not(.rep) li").length, document.querySelectorAll("#view-detail .sec.tips li").length],
        practical: { dts, dds, expected: a.practical },
        repDds,
        text: info.detailText,
        hasWarn: info.hasWarn, warnText: info.warnText,
        licenseStatusAttr: info.licenseStatus
      };
    }, { k: KEY, D: DATASET, id });
    const checks = {
      title: row.title === row.expected,
      active: row.active === id,
      coord: Math.hypot(row.pin.x - row.xy.x, row.pin.z - row.xy.z) < 0.005,
      glow: row.pin.glow > 0.995 && row.pin.light > 1.2 && row.pin.halo > 0.7 && row.pin.beam === true && row.pin.activeLabel === true,
      photo: row.image.width >= 400 && row.image.inline,
      attribution: row.image.caption.includes("图片来源") && row.image.caption.includes("·") && row.image.caption.includes(row.photo.artist) && row.image.caption.includes(row.photo.license),
      sources: /^https?:\/\//.test(row.photo.page) && /^https?:\/\//.test(row.coord),
      content: row.counts[0] === 5 && row.counts[1] === 3,
      practical6: row.practical.dds.length === 6 && !!(row.practical.dts.includes("门票") && row.practical.dts.includes("预约") && row.practical.dts.includes("开放时间") && row.practical.dts.includes("最佳季节") && row.practical.dts.includes("交通") && row.practical.dts.includes("建议时长")) && row.practical.dds.every((v, j) => v === row.practical.expected[PRACT_KEYS[j]]),
      dynamicDisclaimer: row.text.includes("以官方当日公告为准"),
      repPoint: row.text.includes("代表点说明") && row.repDds.length === 2 && row.repDds[0] === row.objectKind && row.repDds[1] === row.coordAccuracy && row.text.includes(row.coordNotes),
      licenseUi: row.photo.status === "unconfirmed"
        ? (row.hasWarn === true && row.warnText.includes(WARN) && row.text.includes("授权未确认") && row.licenseStatusAttr === "unconfirmed")
        : (row.hasWarn === false && row.text.includes("开放许可") && row.text.includes(row.photo.license) && row.image.caption.includes(row.photo.license))
    };
    report.stations.push({ ...row, checks });
    const bad = Object.entries(checks).filter(([, ok]) => !ok).map(([k]) => k);
    if (bad.length) fail(id + " 站点检查失败：" + bad.join(","));
    await page.screenshot({ path: path.join(OUT, "station_" + String(i).padStart(2, "0") + "_" + id + ".jpg"), type: "jpeg", quality: 82 });
  }

  // ---------------- D. 末站导览真实按钮启动并保持完成态 ----------------
  console.log("检测末站导览完成态");
  await page.click("#btn-reset");
  await wait(page, (k) => window[k].state().tour.on === false, KEY, 15000);
  const lastId = report.ids[report.ids.length - 1];
  await page.click('#panel [data-tab="list"]');
  await page.click('#view-list .item[data-id="' + lastId + '"]');
  await wait(page, ({ k, id }) => window[k].state().activeId === id && window[k].pin(id)?.glow > 0.995, { k: KEY, id: lastId }, 30000);
  await page.click("#t-play");
  await wait(page, (k) => window[k].state().tour.phase === "done", KEY, 90000);
  const done1 = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId }), KEY);
  await pause(3200);
  const done2 = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId }), KEY);
  report.checks.completeTour = { first: done1, after3s: done2, firstId: report.ids[0], lastId };
  const keep = done2.tour.phase === "done" && done2.tour.on === false && done2.tour.paused === false && done2.tour.index === report.ids.length - 1 && done2.activeId === lastId && done2.activeId !== report.ids[0];
  report.checks.completeTour.kept = keep;
  if (!keep) fail("末站导览完成后没有保持停止状态或回到了首站");
  await save();

  // ---------------- E. 侧栏收起 / 展开 ----------------
  console.log("检测侧栏收起与展开");
  await page.click("#btn-close");
  await wait(page, (k) => window[k].state().panelOpen === false, KEY, 10000);
  await pause(900);
  const closed1 = await page.evaluate((k) => ({ panelOpen: window[k].state().panelOpen, reopenShown: document.getElementById("reopen").classList.contains("show") }), KEY);
  await page.click("#reopen");
  await wait(page, (k) => window[k].state().panelOpen === true, KEY, 10000);
  await pause(900);
  const reopened = await page.evaluate((k) => ({ panelOpen: window[k].state().panelOpen, reopenShown: document.getElementById("reopen").classList.contains("show") }), KEY);
  await page.click("#btn-close");
  await wait(page, (k) => window[k].state().panelOpen === false, KEY, 10000);
  report.checks.panelToggle = { closed: closed1, reopened, ok: closed1.panelOpen === false && closed1.reopenShown === true && reopened.panelOpen === true && reopened.reopenShown === false };
  if (!report.checks.panelToggle.ok) fail("侧栏收起/展开异常");
  await camWait(page, null, 25000);

  // ---------------- F. 冻结动画：连拍像素差分 ----------------
  console.log("检测动画冻结像素差分");
  await page.evaluate((k) => { window[k].setCamera({ target: { x: 0, y: 0.6, z: 0 }, dist: 160, theta: -0.3, phi: 0.86 }); }, KEY);
  await camWait(page, null, 25000);
  await wait(page, () => document.querySelectorAll("#labels .place").length > 0, null, 15000);
  await pause(1000);
  const diffCount = async () => {
    const a = await sharp(await page.screenshot()).raw().toBuffer({ resolveWithObject: true });
    await pause(420);
    const b = await sharp(await page.screenshot()).raw().toBuffer({ resolveWithObject: true });
    let changed = 0;
    for (let i = 0; i < a.data.length; i += a.info.channels) {
      if (Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i + 1] - b.data[i + 1]) + Math.abs(a.data[i + 2] - b.data[i + 2]) > 30) changed++;
    }
    return changed;
  };
  report.checks.animationLiveBeforeFreeze = await diffCount();
  await page.evaluate((k) => window[k].setAnim(false), KEY);
  await wait(page, (k) => window[k].state().settled === true, KEY, 25000);
  await pause(900);
  const still = await diffCount();
  report.checks.stillPixel = still;
  if (still !== 0) fail("静止画面有 " + still + " 个明显变化像素");

  // ---------------- G. 真实鼠标命中图钉 ----------------
  console.log("检测真实鼠标命中图钉");
  const clickTarget = await page.evaluate((k) => {
    const app = window[k], canvas = document.getElementById("gl"), active = app.state().activeId;
    const pins = app.stops.map((s) => { const p = app.pin(s.id); return p && p.screen && p.baseScreen ? { id: s.id, sx: p.screen.x, sy: p.screen.y, bx: p.baseScreen.x, by: p.baseScreen.y } : null; }).filter(Boolean);
    const segDist = (x, y, p) => { const dx = p.bx - p.sx, dy = p.by - p.sy, l2 = dx * dx + dy * dy; const t = l2 ? Math.max(0, Math.min(1, ((x - p.sx) * dx + (y - p.sy) * dy) / l2)) : 0; return Math.hypot(x - (p.sx + t * dx), y - (p.sy + t * dy)); };
    let best = null;
    for (const p of pins) {
      if (p.id === active) continue;
      if (p.sx < 20 || p.sx > innerWidth - 20 || p.sy < 20 || p.sy > innerHeight - 80) continue;
      const x = p.sx, y = (p.sy + p.by) / 2;
      if (x < 20 || x > innerWidth - 20 || y < 20 || y > innerHeight - 60) continue;
      if (document.elementFromPoint(x, y) !== canvas) continue;
      const clearance = Math.min(...pins.filter((q) => q.id !== p.id).map((q) => segDist(x, y, q)));
      if (!best || clearance > best.clearance) best = { id: p.id, x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, clearance: Math.round(clearance * 10) / 10, activeBefore: active };
    }
    return best;
  }, KEY);
  report.checks.clickTarget = clickTarget;
  if (!clickTarget) fail("收起侧栏后没有可点击的可见图钉");
  else {
    if (clickTarget.activeBefore === clickTarget.id) fail("图钉点击前 activeId 已是目标站");
    await page.mouse.move(clickTarget.x, clickTarget.y);
    await pause(120);
    const hoverId = await page.evaluate((k) => window[k].state().hoverId, KEY);
    await page.mouse.click(clickTarget.x, clickTarget.y);
    const hitOk = await page.waitForFunction(({ k, id }) => window[k].state().activeId === id, { timeout: 8000, polling: 100 }, { k: KEY, id: clickTarget.id }).then(() => true).catch(() => false);
    report.checks.pinClick = { target: clickTarget, hoverId, selected: await page.evaluate((k) => window[k].state().activeId, KEY), hit: hitOk };
    if (!hitOk || report.checks.pinClick.selected !== clickTarget.id) fail("真实鼠标点击图钉未命中 " + clickTarget.id + "，实际=" + report.checks.pinClick.selected);
  }

  // ---------------- H. 收起侧栏后真实鼠标平移 / 滚轮缩放 / 右键旋转 ----------------
  console.log("检测收起侧栏后的平移缩放旋转");
  await page.click("#btn-reset");
  await wait(page, (k) => window[k].state().settled === true, KEY, 25000);
  const before = await page.evaluate((k) => window[k].state(), KEY);
  const dragStart = await page.evaluate((k) => {
    const canvas = document.getElementById("gl");
    const pins = window[k].stops.map((s) => window[k].pin(s.id)).filter((p) => p && p.screen);
    for (const y of [430, 470, 510, 390, 550, 350, 590]) {
      for (const x of [520, 460, 580, 400, 620, 340, 660, 280]) {
        if (document.elementFromPoint(x, y) !== canvas) continue;
        if (pins.some((p) => Math.hypot(p.screen.x - x, p.screen.y - y) < 45)) continue;
        return { x, y };
      }
    }
    return { x: 200, y: 600 };
  }, KEY);
  report.checks.dragStart = dragStart;
  await page.mouse.move(dragStart.x, dragStart.y);
  await page.mouse.down();
  await page.mouse.move(dragStart.x + 150, dragStart.y + 55, { steps: 8 });
  await page.mouse.up();
  await camWait(page, null, 20000);
  const drag = await page.evaluate((k) => window[k].state(), KEY);
  await page.mouse.wheel({ deltaY: -500 });
  await camWait(page, null, 20000);
  const zoom = await page.evaluate((k) => window[k].state(), KEY);
  await page.mouse.move(550, 420);
  await page.mouse.down({ button: "right" });
  await page.mouse.move(670, 475, { steps: 8 });
  await page.mouse.up({ button: "right" });
  await camWait(page, null, 20000);
  const rot = await page.evaluate((k) => window[k].state(), KEY);
  report.checks.collapsed = {
    closed: before.panelOpen === false,
    pan: +Math.hypot(drag.cam.target[0] - before.cam.target[0], drag.cam.target[2] - before.cam.target[2]).toFixed(3),
    zoomBefore: +drag.cam.dist.toFixed(2), zoomAfter: +zoom.cam.dist.toFixed(2),
    thetaBefore: +zoom.cam.theta.toFixed(4), thetaAfter: +rot.cam.theta.toFixed(4),
    phiBefore: +zoom.cam.phi.toFixed(4), phiAfter: +rot.cam.phi.toFixed(4)
  };
  if (before.panelOpen || report.checks.collapsed.pan < 1 || zoom.cam.dist >= drag.cam.dist || Math.abs(rot.cam.theta - zoom.cam.theta) < 0.02) fail("侧栏收起后地图控制失败");
  await page.screenshot({ path: path.join(OUT, "collapsed.png") });
  await page.close();
  await save();

  // ---------------- I. iframe 内真实交互 ----------------
  console.log("检测 iframe 内交互");
  const iframeHtml = '<!doctype html><meta charset="utf-8"><body style="margin:0"><iframe id="f" src="' + URL_ + '" style="border:0;width:100%;height:760px"></iframe></body>';
  await fsp.writeFile(path.join(OUT, "iframe-test.html"), iframeHtml);
  const framePage = await browser.newPage();
  await framePage.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setupPage(framePage, true);
  await framePage.goto(pathToFileURL(path.join(OUT, "iframe-test.html")).href, { waitUntil: "domcontentloaded", timeout: 120000 });
  const child = framePage.frames().find((f) => f.url() === URL_);
  if (!child) fail("iframe 子框架不存在");
  else {
    await wait(child, (k) => window[k]?.ready === true, KEY, 120000);
    await child.click('#panel [data-tab="list"]');
    const iframeStation = report.ids[3];
    await child.click('#view-list .item[data-id="' + iframeStation + '"]');
    await wait(child, ({ k, id }) => window[k].state().activeId === id, { k: KEY, id: iframeStation }, 20000);
    await child.waitForFunction(() => document.querySelector("#ph-img")?.complete && document.querySelector("#ph-img").naturalWidth >= 400, { timeout: 20000, polling: 150 });
    const beforeIframe = await child.evaluate((k) => window[k].state(), KEY);
    const iframeDragStart = await child.evaluate(() => {
      const canvas = document.getElementById("gl");
      for (const y of [520, 560, 460, 600, 420, 640]) {
        for (const x of [220, 180, 260, 140, 300, 100, 340]) {
          if (document.elementFromPoint(x, y) === canvas) return { x, y };
        }
      }
      return { x: 180, y: 600 };
    });
    await framePage.mouse.move(iframeDragStart.x, iframeDragStart.y);
    await framePage.mouse.down();
    await framePage.mouse.move(iframeDragStart.x + 130, iframeDragStart.y + 40, { steps: 8 });
    await framePage.mouse.up();
    await pause(1200);
    const afterIframe = await child.evaluate((k) => window[k].state(), KEY);
    report.checks.iframe = await child.evaluate(({ k, id, before, after }) => ({
      ready: true, station: window[k].state().activeId, expected: id,
      canvasWidth: document.getElementById("gl").clientWidth, canvasHeight: document.getElementById("gl").clientHeight,
      photo: document.querySelector("#ph-img").naturalWidth,
      dragPan: +Math.hypot(after.cam.target[0] - before.cam.target[0], after.cam.target[2] - before.cam.target[2]).toFixed(3),
      panelOpen: window[k].state().panelOpen
    }), { k: KEY, id: iframeStation, before: beforeIframe, after: afterIframe });
    const iframeOk = report.checks.iframe.station === iframeStation && report.checks.iframe.canvasWidth >= 800 && report.checks.iframe.photo >= 400 && report.checks.iframe.dragPan > 0.5;
    report.checks.iframe.ok = iframeOk;
    if (!iframeOk) fail("iframe 内初始化/列表点击/照片/拖拽交互失败");
    await child.evaluate((k) => window[k].setAnim(false), KEY);
  }
  await framePage.screenshot({ path: path.join(OUT, "iframe.png") });
  await framePage.close();

  // ---------------- J. 390px 移动端真实触控 ----------------
  console.log("检测 390px 移动端触控");
  const mobile = await browser.newPage();
  await mobile.setViewport({ width: 390, height: 844, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  await setupPage(mobile);
  await mobile.goto(URL_, { waitUntil: "domcontentloaded", timeout: 120000 });
  await wait(mobile, (k) => window[k]?.ready === true, KEY, 120000);
  const mobileStation = report.ids[1];
  await mobile.tap('#panel [data-tab="list"]');
  await mobile.tap('#view-list .item[data-id="' + mobileStation + '"]');
  await wait(mobile, ({ k, id }) => window[k].state().activeId === id, { k: KEY, id: mobileStation }, 20000);
  await mobile.waitForFunction(() => document.querySelector("#ph-img")?.complete && document.querySelector("#ph-img").naturalWidth >= 400, { timeout: 20000, polling: 150 });
  report.checks.mobile = await mobile.evaluate(({ k, id }) => {
    const de = document.documentElement, body = document.body, app = document.getElementById("app"), panel = document.getElementById("panel");
    return {
      innerWidth, scrollWidth: de.scrollWidth, bodyScrollWidth: body.scrollWidth, appScrollWidth: app.scrollWidth, panelScrollWidth: panel.scrollWidth,
      canvasWidth: document.getElementById("gl").clientWidth,
      photo: document.querySelector("#ph-img").naturalWidth,
      active: window[k].state().activeId, expected: id,
      touch: navigator.maxTouchPoints, panelOpen: window[k].state().panelOpen,
      title: document.querySelector("#view-detail h2")?.textContent,
      bannerVisible: document.getElementById("license-banner").getBoundingClientRect().height > 8
    };
  }, { k: KEY, id: mobileStation });
  const mob = report.checks.mobile;
  mob.overflow = mob.scrollWidth > 390 || mob.bodyScrollWidth > 390 || mob.appScrollWidth > 390 || mob.innerWidth > 390;
  mob.ok = !mob.overflow && mob.photo >= 400 && mob.active === mobileStation && mob.touch >= 1 && mob.canvasWidth === 390;
  if (!mob.ok) fail("移动端布局或真实触控失败：" + JSON.stringify(mob));
  await mobile.screenshot({ path: path.join(OUT, "mobile.png") });
  await mobile.close();

  // ---------------- K. 外部请求 / 运行时错误 / 数据审计 / SHA ----------------
  report.checks.noNetworkRequests = report.denied.length === 0;
  if (report.denied.length) fail("存在外部网络请求：" + report.denied.slice(0, 5).join(","));
  report.checks.runtimeErrors = report.errors.length === 0;
  if (report.errors.length) fail("浏览器捕获脚本或控制台错误：" + report.errors.slice(0, 5).join(" | "));

  const auditPath = path.join(OUT, "data-audit.json");
  if (!fs.existsSync(auditPath)) fail("缺少 verify/data-audit.json");
  else {
    const audit = JSON.parse(await fsp.readFile(auditPath, "utf8"));
    report.checks.dataAudit = {
      pass: audit.pass === true, sha256: audit.checks?.html?.sha256, shaMatchesHtml: audit.checks?.html?.sha256 === report.htmlSha256,
      bytes: audit.checks?.html?.bytes, issues: audit.issues || [],
      unconfirmed: audit.checks?.photos?.unconfirmed, confirmedOpen: audit.checks?.photos?.confirmedOpen,
      boundaryAreaKm2: audit.checks?.boundary?.province?.areaKm2, demTiles: audit.checks?.dem?.tiles,
      osmTiles: audit.checks?.osm?.tilesOk, packed: audit.checks?.osm?.packed
    };
    if (!report.checks.dataAudit.pass) fail("数据审计未通过");
    if (!report.checks.dataAudit.shaMatchesHtml) fail("数据审计绑定的 HTML SHA 与当前成品不一致");
  }

  const htmlBufEnd = fs.readFileSync(TARGET);
  report.htmlSha256End = sha256(htmlBufEnd);
  report.htmlUnchanged = report.htmlSha256End === report.htmlSha256 && htmlBufEnd.length === report.htmlBytes;
  if (!report.htmlUnchanged) fail("验收期间成品 HTML 发生变化");
  report.checks.htmlSha256 = report.htmlSha256;
  report.checks.htmlBytes = report.htmlBytes;
  report.checks.deniedCount = report.denied.length;

  report.pass = report.issues.length === 0 && report.stations.length === report.ids.length && report.ids.length === 20 && report.htmlUnchanged;
} catch (error) {
  report.errors.push(String(error && error.stack ? error.stack : error));
  fail("验收中止：" + (error && error.message ? error.message : error));
  report.pass = false;
  try {
    const htmlBufEnd = fs.readFileSync(TARGET);
    report.htmlSha256End = sha256(htmlBufEnd);
    report.htmlUnchanged = report.htmlSha256End === report.htmlSha256 && htmlBufEnd.length === report.htmlBytes;
  } catch (_) { /* 忽略 */ }
} finally {
  await save();
  if (browser) await browser.close().catch(() => {});
  const summaryLine = JSON.stringify({ pass: report.pass, stations: report.stations.length, htmlSha256: report.htmlSha256, htmlUnchanged: report.htmlUnchanged, denied: report.denied.length, errors: report.errors.slice(0, 3), issues: report.issues }, null, 2);
  console.log(summaryLine);
  fs.writeSync(1, "VERIFY_EXIT=" + (report.pass ? 0 : 1) + "\n");
}
process.exit(report.pass ? 0 : 1);
