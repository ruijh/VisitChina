import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'verify');
const file = path.join(ROOT, 'dist/shandong-3d-travel-map.html');
const html = { path: 'dist/shandong-3d-travel-map.html', bytes: fs.statSync(file).size, sha256: crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex') };
const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/build-manifest.json'), 'utf8'));
const base = JSON.parse(fs.readFileSync(path.join(OUT, 'report.json'), 'utf8'));
const part = JSON.parse(fs.readFileSync(path.join(OUT, 'partial-tour.json'), 'utf8'));
if (base.html.sha256 !== html.sha256 || part.html.sha256 !== html.sha256 || manifest.sha256 !== html.sha256) throw new Error('SHA mismatch base=' + base.html.sha256 + ' part=' + part.html.sha256 + ' manifest=' + manifest.sha256 + ' current=' + html.sha256);
if (base.html.bytes !== html.bytes || part.html.bytes !== html.bytes) throw new Error('byte size mismatch');
const oldTour = base.checks.filter((c) => c.mode === 'tour');
const newTour = part.checks.filter((c) => c.mode === 'tour');
const newMap = new Map(newTour.map((c) => [c.id, c]));
const missing = oldTour.filter((c) => !newMap.has(c.id));
if (missing.length) throw new Error('fresh tour run missing checks: ' + missing.map((c) => c.id).join(','));
if (part.exception) throw new Error('fresh tour run exception: ' + part.exception.message);
const checks = base.checks.map((c) => (c.mode === 'tour' ? newMap.get(c.id) : c));
const errors = base.errors.filter((e) => e.mode !== 'tour').concat(part.errors || []);
const externalHttp = base.externalHttp.filter((e) => e.mode !== 'tour').concat(part.externalHttp || []);
const failedChecks = checks.filter((c) => !c.passed);
const passed = failedChecks.length === 0 && !base.exception && errors.length === 0 && externalHttp.length === 0 && html.sha256 === manifest.sha256;
const stamp = new Date().toISOString().replace(/[:.]/g, '-');
for (const pair of [['verify/report.json', 'report-before-tour-driver-fix-' + stamp + '.json'], ['verify/verification-summary.json', 'verification-summary-before-tour-driver-fix-' + stamp + '.json']]) {
  const p = path.join(ROOT, pair[0]);
  if (fs.existsSync(p)) fs.copyFileSync(p, path.join(OUT, 'failed-history', pair[1]));
}
const updated = new Date().toISOString();
const report = Object.assign({}, base, {
  when: updated,
  initialFullRunWhen: base.when,
  html, manifest: { path: 'build/build-manifest.json', sha256: manifest.sha256, bytes: manifest.bytes },
  status: passed ? 'passed' : 'incomplete',
  checks, errors, externalHttp,
  tour: part.tour,
  verificationRuns: [
    { label: 'full-suite single-process sequential browser run on exact final HTML', when: base.when, mode: base.mode, html: base.html, checks: base.checks.length, passedChecks: base.checks.filter((c) => c.passed).length, note: 'static+controls+embed+mobile+pixels+initial tour. Only 2 tour rows failed because the test driver expected last stop name "杨家埠" while actual/data name is "杨家埠民间艺术大观园"; real evidence already showed index 19 idle for 6s with order 1..20.' },
    { label: 'fresh tour-only browser run after correcting test-driver expected last-stop name to data value', when: part.when, mode: part.mode, html: part.html, checks: newTour.length, passedChecks: newTour.filter((c) => c.passed).length, note: 'real #btn-play clicks; real time advance; first-station arrival, pause freeze, 19 auto-advance edges, last-station dwell stop, 6s no-wrap hold; SHA unchanged during run.' },
  ],
});
report.summary = { passed, totalChecks: checks.length, passedChecks: checks.filter((c) => c.passed).length, failedChecks: failedChecks.map((c) => ({ id: c.id, mode: c.mode })), stationCount: 20, htmlSha256AtStart: base.summary.htmlSha256AtStart, htmlSha256AtEnd: html.sha256, manifestSha256: manifest.sha256, fileUnchangedDuringRun: base.summary.fileUnchangedDuringRun && html.sha256 === base.summary.htmlSha256AtEnd && html.sha256 === manifest.sha256 };
fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify(report, null, 2));
const photoEvidence = report.media ? report.media.evidence : [];
const summary = {
  schemaVersion: 2, when: updated, initialFullRunWhen: base.when, html, manifestSha256: manifest.sha256, status: report.status, overallPassed: passed,
  summary: report.summary, stationCount: 20,
  checks: checks.map((c) => ({ id: c.id, passed: c.passed, mode: c.mode })),
  stationChecks: report.stationChecks.map((s) => ({ index: s.index, id: s.id, name: s.name, ok: s.ok })),
  tour: report.tour ? { resumeWallMs: report.tour.resumeWallMs, order: report.tour.order, orderOk: report.tour.orderOk, detailSeqOk: report.tour.detailSeqOk, autoAdvance: report.tour.autoAdvance, end: report.tour.end, after6s: report.tour.after6s, endDwellWallMs: report.tour.endDwellWallMs, pause: report.tour.pause, toastOk: report.tour.toastOk } : null,
  pixel: report.pixel, media: { count: photoEvidence.length, failedStations: report.stationChecks.filter((s) => !s.ok).map((s) => s.id), warning: 'photo checked means visual/location/metadata verification only, not distribution authorization' },
  mediaAssertionPolicy: report.mediaAssertionPolicy, geography: report.geography, errors, externalHttpRequests: externalHttp.length,
  verificationRuns: report.verificationRuns,
  retainedFailures: report.retainedFailures, pixelToolingHistory: report.pixelToolingHistory || null,
  evidencePaths: ['verify/report.json', 'verify/verification-summary.json', 'verify/pixels-current.json', 'verify/frozen-a.png', 'verify/frozen-b.png', 'verify/tour-paused.png', 'verify/tour-final.png', 'verify/partial-tour.json'].concat(report.retainedFailures || []),
};
fs.writeFileSync(path.join(OUT, 'verification-summary.json'), JSON.stringify(summary, null, 2));
fs.writeFileSync(path.join(OUT, 'failed-history', 'final-run-' + stamp + '.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify({ passed, status: report.status, sha256: html.sha256, bytes: html.bytes, totalChecks: checks.length, failed: failedChecks.map((c) => c.id + '@' + c.mode), stationOk: report.stationChecks.filter((s) => s.ok).length, errors: errors.length, externalHttp: externalHttp.length, tourOrder: report.tour && report.tour.order, tourAuto: report.tour && report.tour.autoAdvance ? report.tour.autoAdvance.length : 0 }));
