// Headless renderer (three.js in Chromium via Playwright).
//   cd render && npm install
//   node render.mjs ../models/stl/BCA_Adapter_post66mm_M.stl out.png --view hero|top|side
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const here = path.dirname(fileURLToPath(import.meta.url));
const a = process.argv.slice(2);
const opt = (k, d) => { const i = a.indexOf("--" + k); return i >= 0 ? a[i + 1] : d; };
const [stl, out] = a.filter((x, i) => !x.startsWith("--") && !(i > 0 && a[i - 1].startsWith("--")));
const W = +opt("w", 1600), H = +opt("h", 1200);
const types = { ".js": "text/javascript", ".html": "text/html" };
const srv = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split("?")[0]);
  const f = u === "/model.stl" ? path.resolve(stl) : u.startsWith("/three/") ? path.join(here, "node_modules", u) : path.join(here, u);
  fs.readFile(f, (e, d) => {
    if (e) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { "content-type": types[path.extname(f)] || "application/octet-stream" });
    res.end(d);
  });
}).listen(0);
const b = await chromium.launch({
  executablePath: process.env.CHROMIUM || "/opt/pw-browsers/chromium",
  args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
});
const p = await b.newPage({ viewport: { width: W, height: H } });
p.on("console", m => { if (m.type() === "error") console.error("page:", m.text()); });
await p.goto(`http://localhost:${srv.address().port}/studio.html?w=${W}&h=${H}&view=${opt("view", "hero")}`);
await p.waitForFunction(() => document.title === "done", null, { timeout: 120000 });
await p.screenshot({ path: out });
await b.close();
srv.close();
