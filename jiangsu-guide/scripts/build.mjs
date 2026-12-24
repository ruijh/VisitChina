import fs from "node:fs/promises";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";
import sharp from "sharp";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const WARN = "授权未确认：公开再利用前须先获得权利人许可。本图仅用于地点示意，页面与数据保留来源记录。";
const UNAUTH = ["qinhu", "redcrown", "xiangwang"];
const PRACTICAL_KEYS = ["ticket", "booking", "hours", "transport", "bestSeason", "duration"];

const b64 = async (file, mime) => "data:" + mime + ";base64," + (await fs.readFile(file)).toString("base64");
const data = JSON.parse(await fs.readFile(path.join(ROOT, "build/data.json"), "utf8"));

// 基础校验：20 站、顺序、字段
if (!Array.isArray(data.attractions) || data.attractions.length !== 20) throw Error("站点数不是 20");
if (new Set(data.attractions.map((a) => a.id)).size !== 20) throw Error("站点 id 重复");
if (!Array.isArray(data.order) || data.order.length !== 20 || new Set(data.order).size !== 20) throw Error("order 不是 20 站");
if (data.order.some((id) => !data.attractions.some((a) => a.id === id))) throw Error("order 含未知站点");
const byId = new Map(data.attractions.map((a) => [a.id, a]));
const unauth = data.attractions.filter((a) => a.photo?.licenseStatus === "unconfirmed").map((a) => a.id).sort();
if (JSON.stringify(unauth) !== JSON.stringify([...UNAUTH].sort())) throw Error("授权未确认站点列表不符：" + JSON.stringify(unauth));

for (const k of ["terrain.jpg", "normal.jpg", "mask.png"]) {
  const st = await fs.stat(path.join(ROOT, "build", k));
  if (!st.size) throw Error("空贴图:" + k);
}
data.assets = {
  terrain: await b64(path.join(ROOT, "build/terrain.jpg"), "image/jpeg"),
  normal: await b64(path.join(ROOT, "build/normal.jpg"), "image/jpeg"),
  mask: await b64(path.join(ROOT, "build/mask.png"), "image/png")
};

let photos = 0;
const problems = [];
const required = ["name", "tier", "city", "lat", "lng", "objectKind", "coordSource", "coordNotes", "coordAccuracy", "level", "summary"];
for (const a of data.attractions) {
  for (const k of required) if (a[k] === undefined || a[k] === null || a[k] === "") problems.push(a.id + ".missing:" + k);
  if (!data.tiers[a.tier]) problems.push(a.id + ".tier:" + a.tier);
  if (!/^https?:\/\//.test(a.coordSource || "")) problems.push(a.id + ".coordSource");
  if (!Array.isArray(a.highlights) || a.highlights.length < 5) problems.push(a.id + ".highlights");
  if (!Array.isArray(a.tips) || a.tips.length < 3) problems.push(a.id + ".tips");
  if (!Array.isArray(a.sources) || a.sources.length < 1) problems.push(a.id + ".sources");
  const prac = a.practical || {};
  for (const k of PRACTICAL_KEYS) if (!prac[k] || typeof prac[k] !== "string") problems.push(a.id + ".practical." + k);
  if (!JSON.stringify(prac).includes("官方")) problems.push(a.id + ".practical.official-note");
  const ph = a.photo || {};
  for (const k of ["artist", "license", "page", "file", "licenseStatus"]) if (!ph[k]) problems.push(a.id + ".photo." + k);
  if (!/^https?:\/\//.test(ph.page || "")) problems.push(a.id + ".photo.page");
  if (ph.licenseStatus === "unconfirmed") {
    if (ph.licenseWarning !== WARN) problems.push(a.id + ".licenseWarning");
  } else if (ph.licenseStatus !== "confirmed-open") problems.push(a.id + ".licenseStatus");
  const file = path.join(ROOT, ph.file || "");
  let buf;
  try { buf = await fs.readFile(file); } catch { problems.push(a.id + ".photo-file-missing"); continue; }
  const meta = await sharp(buf).metadata();
  if (meta.format !== "jpeg" || !(meta.width >= 400)) problems.push(a.id + ".photo-decode:" + meta.format + "/" + meta.width);
  if (ph.w && meta.width !== ph.w) problems.push(a.id + ".photo-width-mismatch:" + meta.width + "!=" + ph.w);
  a.photo.src = "data:image/jpeg;base64," + buf.toString("base64");
  photos++;
}
if (problems.length) throw Error("资料校验失败：" + problems.join("; "));

const res = await build({
  entryPoints: [path.join(ROOT, "src/main.js")],
  bundle: true, format: "iife", minify: true, legalComments: "eof", target: ["es2020"], charset: "utf8", write: false, logLevel: "warning"
});
const css = await fs.readFile(path.join(ROOT, "src/style.css"), "utf8");
const tpl = await fs.readFile(path.join(ROOT, "src/index.template.html"), "utf8");
const html = tpl
  .replace("/*__CSS__*/", () => css)
  .replace("/*__DATA__*/", () => JSON.stringify(data).replace(/<\//g, "<\\/"))
  .replace("/*__APP__*/", () => res.outputFiles[0].text.replace(/<\/script/gi, "<\\/script"));
if (html.includes("/*__DATA__*/") || html.includes("/*__APP__*/") || html.includes("/*__CSS__*/")) throw Error("模板占位符未替换");
await fs.mkdir(path.join(ROOT, "dist"), { recursive: true });
const out = path.join(ROOT, "dist/jiangsu-3d-travel-map.html");
await fs.writeFile(out, html);
const sha = crypto.createHash("sha256").update(html).digest("hex");
console.log("BUILT", out, (Buffer.byteLength(html) / 1048576).toFixed(2) + "MB", "bytes", Buffer.byteLength(html), "PHOTOS", photos, "SHA256", sha);
