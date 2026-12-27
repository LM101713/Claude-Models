"use strict";
{
const $ = id => document.getElementById(id), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const REELS = {
  bloom: { t: "Bloom", say: { 1: "Petals keep opening outwards", "-1": "The flower folds back in" } },
  colony: { t: "Colony", say: { 1: "Bats stream out of the cave", "-1": "Bats fly backwards into the cave" } },
  extinction: { t: "Extinction", say: { 1: "The herd runs, lava bombs fly out", "-1": "The herd moonwalks, lava falls back in" } },
  yours: { t: "Yours", say: { 1: "Your drawing flies outwards", "-1": "Your drawing flies back in" } },
};
let S = { reel: "bloom", fps: 30, shut: 4000, strokes: [], preset: "fish", move: "wiggle", count: "some", mirror: false, phone: null };
let stage, top, foot, cache = {}, paused = still, clock = 0, tCap = 0, capAng = 0, quality = 12, slow = 0, dirty = 2;

// ---- loading ---------------------------------------------------------------------------------
const load = async f => { const r = await fetch(f); if (!r.ok) throw new Error(`${f}: ${r.status}`); return (await r.json())[0]; };
const part = (g, d, extra = {}) => {
  const b = d.bands, col = new Float32Array(12), bz = new Float32Array(4);
  b.forEach(([c, z], i) => { col.set(linear(c), i * 3); bz[i] = z; });
  return { g, z0: d.z0 || 0, col, bz, nb: b.length, ...extra };
};
async function view(name) {
  if (cache[name]) return cache[name];
  const d = await load(`view/${name}.json`); d.g = stage.mesh(d.mesh); d.mesh = null;
  return cache[name] = d;
}
async function pick(name) {
  S.reel = name; [...$("reels").children].forEach(b => b.setAttribute("aria-pressed", b.dataset.v === name));
  const d = await view(name === "yours" ? "blank" : name), f = foot || (foot = await view("foot"));
  if (S.reel !== name) return;
  const parts = [part(d.g, d), part(f.g, { bands: d.bands, z0: 0 }, { flip: f.flip })];
  if (name === "yours") { if (!cache.art) make(); parts.push(part(cache.art, d)); }
  stage.parts = parts; top.ph = d.phys; stage.fresh = true; dirty = 2; tCap = -1;
}

// ---- what the phone sees at this speed ---------------------------------------------------------
function meaning(rpm, dir) {
  const rho = dir * rpm * 6 / S.fps; let best = null;
  for (const m of [1, -1, 2, -2, 3, -3]) { const off = wrap180(rho + m * GOLD); if (Math.abs(off) < (Math.abs(m) === 1 ? 6 : 3.2) && (!best || Math.abs(off) < Math.abs(best.off))) best = { m, off }; }
  return best;
}
function caption() {
  if (paused) return "Paused";
  if (top.rpm < 1) return "Asleep. Flick it";
  if (top.down) return "It fell over. Flick it again";
  if (S.shut < 250) return "Shutter too slow: the phone sees a blur too";
  const b = meaning(top.rpm, Math.sign(top.w) || -1), s = REELS[S.reel].say;
  if (!b) return top.hold === null && top.rpm > BLOOM(S.fps) ? "Just flicker. Wait for it to slow down" : "Just flicker at this speed";
  const sp = Math.abs(b.m); return s[Math.sign(b.m)] + (sp > 1 ? `, ${sp === 2 ? "double" : "triple"} speed` : "");
}
function ticks() {
  const w = [[1, "sweet spot"], [-1, "in reverse"], [-2, "reverse, 2x"], [3, "forwards, 3x"]], out = [];
  for (const [m, t] of w) { let a = (m * GOLD) % 360; if (a < 0) a += 360; const r = a / 360 * S.fps * 60; if (r <= 1380) out.push([r, t, Math.abs(m)]); }
  $("ticks").replaceChildren(...out.map(([r, t, m]) => {
    const b = document.createElement("button"); b.style.left = `calc(13px + (100% - 26px) * ${r / 1400})`; b.className = t === "sweet spot" ? "top" : m > 1 ? "minor" : "";
    b.append(String(Math.round(r)), document.createElement("br"), t); b.onclick = () => holdAt(r); return b;
  }));
}
const holdAt = r => { top.hold = -r; pauseSet(false); };
const pauseSet = p => { paused = p; $("pause").textContent = p ? "Play" : "Pause"; $("pause").setAttribute("aria-pressed", p); dirty = 2; };

// ---- layout ------------------------------------------------------------------------------------
const ph = $("phone");
function layout() {
  const r = $("stage").getBoundingClientRect(), W = r.width, H = r.height, dpr = Math.min(devicePixelRatio || 1, W > 900 ? 1.5 : 2), wide = W > 820;
  stage.dpr = dpr; stage.fill = Math.min(W * (wide ? .46 : .84), H * .92, 640);
  stage.shift = wide ? [Math.min(.16, 180 / W), -.03] : [0, -.13];
  stage.resize(Math.round(W * dpr), Math.round(H * dpr)); stage.view(); dirty = 2; tCap = -1;
  const pw = Math.min(stage.fill * .50, H * .43), pH = Math.min(pw * 2.02, H * .86);
  ph.style.width = pw + "px"; ph.style.height = pH + "px";
  const c = stage.project([0, 0, 12]); S.home = [c[0] + pw * .10, Math.max(22, Math.min(H - pH - 22, c[1] - pH * .52))];
  place(S.phone ? [S.phone[0] * W, S.phone[1] * H] : S.home, !!S.phone);
}
let pos = [0, 0];
function place(p, keep = true) {
  const W = $("stage").clientWidth, H = $("stage").clientHeight, w = ph.offsetWidth, h = ph.offsetHeight;
  pos = [Math.max(-w * .5, Math.min(W - w * .5, p[0])), Math.max(-h * .5, Math.min(H - h * .5, p[1]))];
  ph.style.transform = `translate(${pos[0]}px,${pos[1]}px)`; if (keep) S.phone = [pos[0] / W, pos[1] / H]; dirty = Math.max(dirty, 1);
}

// ---- the loop ------------------------------------------------------------------------------------
let last = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(.05, (now - last) / 1000 || 0); last = now;
  if (!stage.parts.length || document.hidden || window.sb.manual) return;
  const r = $("stage").getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return;
  tick(paused ? 0 : dt);
  if (dt > .028) { if (++slow > 20 && quality > 4) { quality -= 2; slow = 0; } } else slow = Math.max(0, slow - .5);
}
function tick(dt) {
  if (!dt && !dirty) return;
  const a0 = top.th, w0 = top.w; top.step(dt);
  const w = (w0 + top.w) / 2, a1 = a0 + w * dt; top.th = a1 % TAU; clock += dt;
  stage.tilt = top.tilt; stage.tiltDir = top.prec; stage.view();
  // the eye: every instant since the last screen refresh
  if (dt) stage.see(a0, a1, Math.max(4, Math.min(quality, Math.ceil(Math.abs(a1 - a0) / RAD / 6))), dt); else if (dirty) stage.see(a1 - Math.min(.05, 1) * w, a1, 10, 1);
  // the phone: a short exposure every 1/fps second, at exactly the right moment
  const per = 1 / S.fps; let shoot = null; if (tCap < 0) { tCap = clock; shoot = clock; }
  while (tCap + per <= clock + 1e-9) { tCap += per; shoot = tCap; }
  if (shoot !== null || dirty > 1) {
    if (shoot !== null) capAng = a1 - w * (clock - shoot);
    const ex = w / S.shut, n = Math.max(6, Math.min(16, Math.ceil(Math.abs(ex) / RAD / 1.6)));
    stage.expose(stage.cam, capAng - ex, capAng, n);
  }
  const d = stage.dpr; stage.show([pos[0] * d, stage.h - (pos[1] + ph.offsetHeight) * d, ph.offsetWidth * d, ph.offsetHeight * d], ph.offsetWidth * .15 * d);
  if (dirty) dirty = 0;
  hud();
}
let hudT = 0;
function hud() {
  const t = performance.now(); if (t - hudT < 90) return; hudT = t;
  const rpm = top.rpm; $("nr").textContent = Math.round(rpm); $("nd").textContent = (rpm * 6 / S.fps % 360).toFixed(1);
  if (document.activeElement !== $("rpm") || top.hold === null) $("rpm").value = rpm;
  const c = caption(); if ($("what").textContent !== c) $("what").textContent = c;
  const s = Math.floor(clock); $("clock").textContent = `${String(s / 60 | 0).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

// ---- hands -----------------------------------------------------------------------------------------
$("reels").replaceChildren(...Object.entries(REELS).map(([k, v]) => { const b = document.createElement("button"); b.dataset.v = k; b.textContent = v.t; b.onclick = () => pick(k).catch(oops); return b; }));
$("flick").onclick = () => { pauseSet(false); top.flick(-(780 + Math.random() * 60) * S.fps / 30); };
$("hold").onclick = () => holdAt(BLOOM(S.fps));
$("pause").onclick = () => pauseSet(!paused);
$("rpm").oninput = e => holdAt(+e.target.value);
const setFps = f => { S.fps = f; [...$("fps").children].forEach(b => b.setAttribute("aria-pressed", +b.dataset.v === f)); ticks(); };
$("fps").onclick = e => { const b = e.target.closest("button"); if (!b) return; const was = top.hold !== null && meaning(top.rpm, -1); setFps(+b.dataset.v); if (was && was.m === 1) holdAt(BLOOM(S.fps)); tCap = -1; };
$("shut").onchange = e => { S.shut = +e.target.value; dirty = 2; };
ph.onpointerdown = e => { ph.setPointerCapture(e.pointerId); const o = [e.clientX - pos[0], e.clientY - pos[1]]; ph.onpointermove = m => place([m.clientX - o[0], m.clientY - o[1]]); e.preventDefault(); ph.focus({ preventScroll: true }); };
ph.onpointerup = ph.onpointercancel = () => ph.onpointermove = null;
ph.onkeydown = e => { const k = { ArrowLeft: [-16, 0], ArrowRight: [16, 0], ArrowUp: [0, -16], ArrowDown: [0, 16] }[e.key]; if (k) { place([pos[0] + k[0], pos[1] + k[1]]); e.preventDefault(); } };
{ // swipe across the top to flick it; drag the table to look around
  const cv = $("gl"); let g = null;
  cv.onpointerdown = e => {
    const r = cv.getBoundingClientRect(), p = [e.clientX - r.left, e.clientY - r.top], c = stage.project([0, 0, 14]);
    const on = Math.hypot(p[0] - c[0], (p[1] - c[1]) * 1.35) < stage.fill * .52; cv.setPointerCapture(e.pointerId);
    g = { on, p, c, path: [[...p, e.timeStamp]], el: stage.elev, az: stage.azim };
  };
  cv.onpointermove = e => {
    if (!g) return; const r = cv.getBoundingClientRect(), p = [e.clientX - r.left, e.clientY - r.top];
    if (g.on) { g.path.push([...p, e.timeStamp]); if (g.path.length > 6) g.path.shift(); }
    else { stage.azim = g.az - (p[0] - g.p[0]) * .3; stage.elev = Math.max(26, Math.min(84, g.el + (p[1] - g.p[1]) * .25)); stage.view(); dirty = 2; stage.fresh = paused; }
  };
  cv.onpointerup = () => {
    if (g && g.on) { const a = g.path[0], b = g.path[g.path.length - 1], dt = (b[2] - a[2]) / 1000, d = [b[0] - a[0], b[1] - a[1]], L = Math.hypot(...d);
      if (L > 18 && dt > 0) { const m = [(a[0] + b[0]) / 2 - g.c[0], (a[1] + b[1]) / 2 - g.c[1]], turn = m[0] * d[1] - m[1] * d[0]; // screen y points down
        pauseSet(false); top.flick((turn > 0 ? -1 : 1) * Math.max(320, Math.min(1350, 260 + L / dt * .55))); } }
    g = null;
  };
  cv.onpointercancel = () => g = null;
}

// ---- five frames in a row -----------------------------------------------------------------------------
async function strip() {
  const d = await view("colony"), f = foot || (foot = await view("foot")), k0 = 27, N = 5, out = [];
  const keep = { parts: stage.parts, w: stage.w, h: stage.h, dpr: stage.dpr, fill: stage.fill, shift: stage.shift, elev: stage.elev, azim: stage.azim, tilt: stage.tilt };
  stage.parts = [part(d.g, d), part(f.g, { bands: d.bands }, { flip: f.flip })];
  stage.dpr = 1; stage.resize(480, 480); Object.assign(stage, { fill: 560, shift: [0, .30], elev: 62, azim: -90, tilt: 0 }); stage.view();
  const face = -78 * RAD, base = face - k0 * GOLD * RAD;
  for (let i = 0; i < N; i++) {
    const ang = base - i * GOLD * RAD, k = k0 + i, r = 12.4 * (30.4 / 12.4) ** (k / 45);
    stage.expose(stage.cam, ang, ang, 9); stage.show([0, 0, 480, 480], 0, 1);
    const c = document.createElement("canvas"); c.width = c.height = 480; const x = c.getContext("2d"); x.drawImage(stage.cv, 0, 0);
    const p = stage.project([r * Math.cos(face), r * Math.sin(face), 14]); x.strokeStyle = "#fff"; x.lineWidth = 6; x.beginPath(); x.arc(p[0], p[1], r * 2.35, 0, TAU); x.stroke();
    const g = document.createElement("figure"), t = document.createElement("figcaption"); t.textContent = `Frame ${i + 1}: bat ${k + 1} of 46`; g.append(c, t); out.push(g);
  }
  $("strip").replaceChildren(...out);
  Object.assign(stage, { parts: keep.parts, dpr: keep.dpr, fill: keep.fill, shift: keep.shift, elev: keep.elev, azim: keep.azim, tilt: keep.tilt }); stage.resize(keep.w, keep.h); stage.view(); stage.fresh = true; dirty = 2; tCap = -1;
}

// ---- draw your own --------------------------------------------------------------------------------------
const pad = $("pad"), px = pad.getContext("2d"), note = t => $("note").textContent = t;
function artOf() { // -> paths centred on 0,0 with the longest side = 1
  const P = []; let box = [1e9, 1e9, -1e9, -1e9]; const grow = (x, y) => { box = [Math.min(box[0], x), Math.min(box[1], y), Math.max(box[2], x), Math.max(box[3], y)]; };
  if (S.preset) { const c = document.createElementNS("http://www.w3.org/2000/svg", "path"); c.setAttribute("d", SHAPES[S.preset]); P.push(new Path2D(SHAPES[S.preset])); const n = c.getTotalLength(); for (let i = 0; i <= 200; i++) { const q = c.getPointAtLength(n * i / 200); grow(q.x, q.y); } }
  else for (const s of S.strokes) for (const m of S.mirror ? [1, -1] : [1]) { const p = new Path2D(); s.forEach(([x, y], i) => { const X = m > 0 ? x : 100 - x; grow(X, y); i ? p.lineTo(X, y) : p.moveTo(X, y); }); p.closePath(); P.push(p); }
  if (!P.length || box[2] - box[0] < 8 || box[3] - box[1] < 8) return null;
  const L = Math.max(box[2] - box[0], box[3] - box[1]), m = new DOMMatrix().scale(1 / L).translate(-(box[0] + box[2]) / 2, -(box[1] + box[3]) / 2);
  return { paths: P.map(p => { const q = new Path2D(); q.addPath(p, m); return q; }), w: (box[2] - box[0]) / L, h: (box[3] - box[1]) / L };
}
function paintPad(live) {
  const k = pad.width / 100; px.setTransform(1, 0, 0, 1, 0, 0); px.fillStyle = "#fff"; px.fillRect(0, 0, 680, 680); px.setTransform(k, 0, 0, k, 0, 0);
  px.strokeStyle = "#c4d5fb"; px.lineWidth = .5; px.setLineDash([2, 2]); px.beginPath(); px.moveTo(50, 2); px.lineTo(50, 98); px.stroke(); px.setLineDash([]);
  px.fillStyle = "#22252a";
  if (S.preset) px.fill(new Path2D(SHAPES[S.preset]));
  for (const s of [...(S.preset ? [] : S.strokes), ...(live ? [live] : [])]) for (const m of S.mirror ? [1, -1] : [1]) { px.beginPath(); s.forEach(([x, y]) => px.lineTo(m > 0 ? x : 100 - x, y)); px.closePath(); px.fill(); }
  if (!S.preset && !S.strokes.length && !live) { px.font = "600 5.4px Figtree,sans-serif"; px.textAlign = "center"; px.fillStyle = "#4a4f59"; px.fillText("Draw round the edge of a shape", 50, 52); }
}
function plan() { // the reel from above, bats and all
  const c = $("plan"), x = c.getContext("2d"), k = c.width / 74; x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, c.width, c.height); x.setTransform(k, 0, 0, -k, c.width / 2, c.height / 2);
  const disc = (r, f) => { x.fillStyle = f; x.beginPath(); x.arc(0, 0, r, 0, TAU); x.fill(); };
  disc(36, "#ff6a13"); x.fillStyle = "#22252a"; for (const r of cache.cels || []) { x.beginPath(); r.forEach(q => { q.forEach((p, i) => i ? x.lineTo(...p) : x.moveTo(...p)); x.closePath(); }); x.fill("evenodd"); }
  disc(10.2, "#22252a"); disc(5.6, "#343841"); disc(3, "#4a4f59");
}
function make() { const ok = build(); plan(); return ok; }
function build() {
  const art = artOf(); if (!art) { cache.cels = null; if (cache.art) stage.free(cache.art); cache.art = stage.mesh({ q: .002, pos: new Int16Array(9), nrm: new Int8Array(9), idx: new Uint32Array(3), wide: true }); note("Draw a shape first."); return false; }
  const cels = Maker.cels(art, S.move, S.count); cache.cels = cels; if (cache.art) stage.free(cache.art);
  cache.art = stage.mesh(Maker.view(Maker.prisms(cels)));
  note(cels.length ? "" : "That shape is too thin to print. Try a chunkier one."); return cels.length > 0;
}
const remake = () => { paintPad(); chips(); const ok = make(); if (S.reel === "yours") pick("yours").catch(oops); return ok; };
const chip = (html, on, f, label) => { const b = document.createElement("button"); b.className = "chip"; b.innerHTML = html; if (label) b.setAttribute("aria-label", label); b.setAttribute("aria-pressed", on); b.onclick = f; return b; };
function chips() {
  $("presets").replaceChildren(...Object.entries(SHAPES).map(([k, d]) => chip(`<svg viewBox="0 0 100 100"><path d="${d}"/></svg>`, S.preset === k, () => { S.preset = k; remake(); }, k)));
  $("moves").replaceChildren(...Object.entries(MOVES).map(([k, v]) => chip(v[0], S.move === k, () => { S.move = k; remake(); })));
  $("counts").replaceChildren(...Object.entries(COUNTS).map(([k, v]) => chip(v[0], S.count === k, () => { S.count = k; remake(); })));
  $("mirror").setAttribute("aria-pressed", S.mirror);
}
pad.onpointerdown = e => {
  pad.setPointerCapture(e.pointerId); const at = m => { const r = pad.getBoundingClientRect(); return [(m.clientX - r.left) / r.width * 100, (m.clientY - r.top) / r.height * 100].map(v => Math.max(1, Math.min(99, +v.toFixed(1)))); };
  if (S.preset) { S.preset = null; S.strokes = []; } const s = [at(e)]; paintPad(s);
  pad.onpointermove = m => { const p = at(m), q = s[s.length - 1]; if (Math.hypot(p[0] - q[0], p[1] - q[1]) > .8) { s.push(p); paintPad(s); } };
  pad.onpointerup = pad.onpointercancel = () => { pad.onpointermove = pad.onpointerup = pad.onpointercancel = null; if (s.length > 5) S.strokes.push(s); remake(); };
};
$("undo").onclick = () => { S.strokes.pop(); S.preset = null; remake(); };
$("wipe").onclick = () => { S.strokes = []; S.preset = null; remake(); };
$("mirror").onclick = () => { S.mirror = !S.mirror; remake(); };
$("see").onclick = async () => { try { await pick("yours"); holdAt(BLOOM(S.fps)); $("stage").scrollIntoView({ behavior: still ? "auto" : "smooth" }); } catch (e) { oops(e); } };

// ---- saving files -------------------------------------------------------------------------------------------
let dl; const store = Promise.resolve(window.claude?.use?.("downloads")).then(d => dl = d || null, () => dl = null);
async function save(name, build, say) {
  try {
    say("Building the file"); await new Promise(r => setTimeout(r, 30)); const buf = await build(); if (!buf) return;
    if (dl === undefined) await Promise.race([store, new Promise(r => setTimeout(r, 4000))]);
    if (!dl) { say("Saving files is not available in this view. Open the page on claude.ai while signed in."); return; }
    await dl.save({ filename: name, data: new Blob([buf]) }); say(`Saved ${name}.`);
  } catch (e) { say(e && e.code === "declined" ? "Not saved." : `Could not save the file (${e && (e.code || e.message)}).`); }
}
const buildYours = async () => { if (!cache.cels) make(); if (!cache.cels || !cache.cels.length) return null; const b = Maker.solid(await load("print/blank.json")); return Maker.stl([...b, ...Maker.prisms(cache.cels)]); };
$("save").onclick = () => save("SB05_Reel_Yours.stl", buildYours, t => note(t));
const FILES = [["foot", "Foot", "SB05_Foot.stl"], ["bloom", "Bloom", "SB05_Reel_Bloom.stl"], ["colony", "Colony", "SB05_Reel_Colony.stl"], ["extinction", "Extinction", "SB05_Reel_Extinction.stl"]];
$("files").replaceChildren(...FILES.map(([k, t, f]) => chip(`${t} STL`, false, () => save(f, async () => Maker.stl(Maker.solid(await load(`print/${k}.json`))), m => $("fnote").textContent = m))));
[...$("files").children].forEach(b => b.removeAttribute("aria-pressed"));

$("bands").innerHTML = [["Bloom", 26.5, [["ff6a13", 0]], "One colour throughout. Silk filament suits it."], ["Colony, and your own", 24.7, [["ff6a13", 0], ["2b2d31", 3]], "One change, after 3.0 mm (layer 15)."], ["Extinction", 26.7, [["2b2d31", 0], ["ff6a13", 3], ["2b2d31", 3.8], ["ff6a13", 11.2]], "Three changes, after 3.0, 3.8 and 11.2 mm (layers 15, 19 and 56)."]]
  .map(([t, h, b, s]) => `<div><b>${t}</b><div class="bar">${b.map(([c, z], i) => `<span style="background:#${c};width:${((b[i + 1] ? b[i + 1][1] : h) - z) / h * 100}%"></span>`).join("")}</div><small>${s}</small></div>`).join("");

// ---- start ---------------------------------------------------------------------------------------------------
const oops = e => { $("fail").hidden = false; $("fail").textContent = `The top could not start. ${e.message}`; console.error(e); };
async function start(d) {
  if (d && d.S) S = { ...S, ...d.S };
  chips(); paintPad();
  try {
    stage = new Stage($("gl")); top = new Top(); setFps(S.fps); $("shut").value = S.shut; layout();
    new ResizeObserver(layout).observe($("stage"));
    top.hold = -(d && d.hold ? d.hold : BLOOM(S.fps)); top.w = top.hold * TAU / 60; pauseSet(still);
    await pick(S.reel); await strip(); if (!cache.cels) make();
    window.sb = { stage, top, S, tick, pick, holdAt, pauseSet, place, layout, manual: false, set quality(q) { quality = q; } }; // for filming the page (tools/film.js)
    requestAnimationFrame(frame);
  } catch (e) { oops(e); }
}
const hot = window.claude?.hot; hot?.snapshot?.(() => ({ S, hold: top && top.hold !== null ? -top.hold : 0 }));
hot?.ready ? hot.ready(start) : start(hot?.data ?? {});
}
