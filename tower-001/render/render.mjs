// Headless renderer for TOWER 001 (three.js in Chromium via Playwright).
//   python scenes.py && node render.mjs [filter]      -> ../renders/*.png
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const here = path.dirname(fileURLToPath(import.meta.url));
const outDir = process.env.OUT || path.join(here, "..", "renders");
fs.mkdirSync(outDir, { recursive: true });
const JOBS = [
  ["01_hero", "hero", { sub: "M1 SPOOL MODULE  ·  ONE 1 kg SPOOL, LYING FLAT" }],
  ["02_empty", "empty", { sub: "OPEN FRONT  ·  ▲ A-FRAME SIDES AND BACK  ·  RING-AND-SPOKE FLOOR" }],
  ["03_stack", "stack", { sub: "FOUR IDENTICAL MODULES, STACKED AND LOCKED  ·  BASE AND TOP COME IN STAGE 2", h: 1700, w: 1300 }],
  ["04_connect", "connect", { sub: "DROP, SLIDE BACK 7.3 mm: DOVETAILS HOOK, FORK CLICKS, FLUSH = LOCKED" }],
  ["05_section", "section", { sub: "SECTION ACROSS THE FRONT DOVETAIL, TWO MODULES LOCKED" }],
  ["06_plate", "plate", { sub: "PRINTS AS ONE PART, FLOOR DOWN, NO SUPPORTS  ·  256 mm PLATE" }],
  ["07_envelope", "envelope", { sub: "TOP VIEW  ·  Ø194 (TEAL) AND Ø210 (RED) SPOOLS ON THE LIPS", w: 1300, h: 1300 }],
];
const only = process.argv[2];
const types = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".glb": "model/gltf-binary" };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split("?")[0]);
  const f = u.startsWith("/three/") ? path.join(here, "node_modules", u) : path.join(here, u);
  fs.readFile(f, (err, data) => {
    if (err) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { "content-type": types[path.extname(f)] || "application/octet-stream" }); res.end(data);
  });
}).listen(0);
const port = server.address().port;
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || "/opt/pw-browsers/chromium",
  args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
for (const [file, scene, o] of JOBS) {
  if (only && !file.includes(only)) continue;
  if (!fs.existsSync(path.join(here, "out", scene + ".glb"))) { console.error("missing scene", scene); continue; }
  const W = o.w || 1600, H = o.h || 1100;
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  page.on("console", m => { if (m.type() === "error") console.error("page:", m.text()); });
  const qs = new URLSearchParams({ glb: `/out/${scene}.glb`, meta: `/out/${scene}.json`, w: W, h: H, ...o });
  await page.goto(`http://localhost:${port}/studio.html?${qs}`);
  await page.waitForFunction(() => document.title === "done" || document.title.startsWith("error"), null, { timeout: 600000 });
  const t = await page.title();
  if (t !== "done") { console.error(file, t); continue; }
  await page.screenshot({ path: path.join(outDir, file + ".png") });
  await page.close();
  console.log("wrote", file);
}
await browser.close(); server.close();
