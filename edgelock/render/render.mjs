// Headless renderer for Odd Layer EL-01 EdgeLock (three.js in Chromium via Playwright).
//   python ../edgelock.py --scenes && node render.mjs [filter]      -> ../renders/*.png
// Jobs come from out/jobs.json, written by el/scenes.py.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const here = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.join(here, "..", "renders");
fs.mkdirSync(outDir, { recursive: true });
const JOBS = JSON.parse(fs.readFileSync(path.join(here, "out", "jobs.json"), "utf8"));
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
for (const job of JOBS) {
  if (only && !job.file.includes(only)) continue;
  const W = job.w || 1600, H = job.h || 1200;
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  page.on("console", m => { if (m.type() === "error") console.error("page:", m.text()); });
  const qs = new URLSearchParams({ glb: `/out/${job.scene}.glb`, meta: `/out/${job.scene}.json`, w: W, h: H, ...(job.q || {}) });
  await page.goto(`http://localhost:${port}/studio.html?${qs}`);
  await page.waitForFunction(() => document.title === "done" || document.title.startsWith("error"), null, { timeout: 600000 });
  const t = await page.title();
  if (t !== "done") { console.error(job.file, t); await page.close(); continue; }
  await page.screenshot({ path: path.join(outDir, job.file + ".png") });
  await page.close();
  console.log("wrote", job.file);
}
await browser.close(); server.close();
