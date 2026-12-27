// Films web/index.html frame by frame, with the page's own physics and camera model.
//   node tools/film.js <reel> <out folder>      (needs Playwright with Chromium)
const { chromium } = require("playwright"), http = require("http"), fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..", "web"), [reel, out] = process.argv.slice(2);
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json" };
const SCENES = { // seconds, starting rpm (null = held at the sweet spot), phone path as fractions of the stage
  bloom: [6, 738, [[.60, .07], [.60, .07], [.50, .07]]],
  colony: [4, null, [[.66, .07], [.44, .07], [.38, .07]]],
  extinction: [4, null, [[.34, .07], [.50, .07], [.60, .07]]],
};
const srv = http.createServer((q, r) => fs.readFile(path.join(root, q.url === "/" ? "index.html" : q.url), (e, b) => { r.writeHead(e ? 404 : 200, { "content-type": TYPES[path.extname(q.url)] || "text/html" }); r.end(b); })).listen(0);
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const p = await b.newPage({ viewport: { width: 960, height: 540 } });
  await p.goto(`http://localhost:${srv.address().port}/`);
  await p.waitForFunction(() => window.sb && sb.stage.parts.length, null, { timeout: 60000 });
  const [secs, rpm, way] = SCENES[reel];
  await p.addStyleTag({ content: "#stage{height:540px!important}#dock,section.band,footer{display:none!important}#stage header{top:auto;bottom:34px;max-width:420px}#stage header p{font-size:22px;max-width:420px;font-variant-numeric:tabular-nums}" });
  await p.evaluate(async ([reel, rpm]) => {
    sb.manual = true; sb.quality = 16; await sb.pick(reel); sb.stage.shift = [0, -.03];
    sb.top.w = -(rpm || 687.5388) * Math.PI / 30; sb.top.hold = rpm ? null : -687.5388;
    document.querySelector("h1").textContent = { bloom: "Bloom", colony: "Colony", extinction: "Extinction" }[reel];
    for (let i = 0; i < 6; i++) sb.tick(1 / 30);
  }, [reel, rpm]);
  const n = secs * 30, ease = t => t * t * (3 - 2 * t);
  for (let i = 0; i < n; i++) {
    const t = i / (n - 1), k = t < .5 ? 0 : 1, u = ease(t * 2 - k), a = way[k], c = way[k + 1];
    await p.evaluate(([x, y]) => {
      sb.place([x * 960, y * 540]); sb.tick(1 / 30);
      document.querySelector("#stage header p").textContent = `${Math.round(sb.top.rpm)} rpm, filmed at 30 fps`;
      return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    }, [a[0] + (c[0] - a[0]) * u, a[1] + (c[1] - a[1]) * u]);
    await p.screenshot({ path: path.join(out, `${reel}_${String(i).padStart(4, "0")}.jpg`), type: "jpeg", quality: 94 });
  }
  await b.close(); srv.close();
})();
