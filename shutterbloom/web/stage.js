// The stage: one spinning top, seen twice. The eye averages light over ~50 ms, so it sees a blur.
// The phone takes short, evenly spaced pictures, so it sees whatever lines up between them.
"use strict";

const GOLD = 180 * (3 - Math.sqrt(5)), TAU = Math.PI * 2, RAD = Math.PI / 180;
const BLOOM = fps => GOLD / 360 * fps * 60;

// ---- small matrix kit (column-major) -------------------------------------------------------
const M = {
  mul(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; },
  look(e, t, up) {
    const z = norm(sub(e, t)), x = norm(cross(up, z)), y = cross(z, x);
    return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1]);
  },
  persp(f, a, n, r) { return new Float32Array([f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, (r + n) / (n - r), -1, 0, 0, 2 * r * n / (n - r), 0]); },
  ortho(s, n, f) { return new Float32Array([1 / s, 0, 0, 0, 0, 1 / s, 0, 0, 0, 0, -2 / (f - n), 0, 0, 0, -(f + n) / (f - n), 1]); },
};
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = a => { const l = Math.hypot(...a); return a.map(v => v / l); };
const wrap180 = d => ((d + 180) % 360 + 360) % 360 - 180;
const linear = hex => [0, 2, 4].map(i => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4; });
const bytes = b64 => { const s = atob(b64), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a.buffer; };

// ---- shaders -------------------------------------------------------------------------------
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2DShadow;
`;
const VS_TOP = HEAD + `
layout(location=0) in vec3 p; layout(location=1) in vec3 n;
uniform float q, z0, ang; uniform vec2 zmap; uniform mat3 T; uniform mat4 VP, L; uniform vec2 jit;
out vec3 N, W; out vec4 S; out float Z;
void main(){
  vec3 b = p * q; Z = zmap.x + zmap.y * b.z; b.z += z0;
  float c = cos(ang), s = sin(ang); mat3 R = mat3(c,s,0., -s,c,0., 0.,0.,1.);
  W = T * (R * b); N = T * (R * n); S = L * vec4(W, 1.);
  gl_Position = VP * vec4(W, 1.); gl_Position.xy += jit * gl_Position.w;
}`;
const VS_TABLE = HEAD + `
layout(location=0) in vec2 p; uniform mat4 VP, L; uniform vec2 jit; out vec3 W; out vec4 S;
void main(){ W = vec3(p * 1500., 0.); S = L * vec4(W,1.); gl_Position = VP * vec4(W,1.); gl_Position.xy += jit * gl_Position.w; }`;
const LIGHT = `
uniform sampler2DShadow shadow; uniform vec3 sun, eye;
float lit(vec4 S, float bias){
  vec3 s = S.xyz * .5 + .5; if (any(greaterThan(abs(S.xy), vec2(.995)))) return 1.;
  s.z -= bias; float t = 1. / 1024., a = 0.;
  a += texture(shadow, s + vec3(-t,-t,0.)*.75); a += texture(shadow, s + vec3(t,-t,0.)*.75);
  a += texture(shadow, s + vec3(-t,t,0.)*.75); a += texture(shadow, s + vec3(t,t,0.)*.75);
  return a * .25;
}`;
const FS_TOP = HEAD + LIGHT + `
in vec3 N, W; in vec4 S; in float Z; out vec4 o;
uniform vec3 col[4]; uniform float bz[4]; uniform int nb;
void main(){
  vec3 c = col[0]; for (int i = 1; i < nb; i++) if (Z > bz[i] + .04) c = col[i];
  vec3 n = normalize(N), v = normalize(eye - W); float d = max(dot(n, sun), 0.);
  float s = d > 0. ? lit(S, .0022 + .004 * (1. - d)) : 0.;
  vec3 h = normalize(sun + v); float sp = pow(max(dot(n, h), 0.), 42.) * .13;
  vec3 sky = mix(vec3(.05,.08,.20), vec3(.20,.24,.32), n.z * .5 + .5);
  float rim = pow(1. - max(dot(n, v), 0.), 4.) * .10;
  o = vec4(c * (sky + vec3(1.16,1.08,.96) * d * s) + sp * d * s + rim * sky, 1.);
}`;
const FS_TABLE = HEAD + LIGHT + `
in vec3 W; in vec4 S; out vec4 o; uniform vec3 blue;
void main(){
  float s = lit(S, .001), r = length(W.xy - vec2(-30., -10.));
  float ao = 1. - .55 * exp(-pow(length(W.xy) / 17., 2.));
  o = vec4(blue * (vec3(.22,.25,.34) * ao + vec3(.74,.70,.64) * s) * mix(1.10, .78, smoothstep(0., 420., r)), 1.);
}`;
const VS_FULL = HEAD + `layout(location=0) in vec2 p; out vec2 u; void main(){ u = p*.5+.5; gl_Position = vec4(p,0.,1.); }`;
const FS_COPY = HEAD + `in vec2 u; out vec4 o; uniform sampler2D t; uniform float k; void main(){ o = vec4(texture(t,u).rgb * k, k); }`;
const FS_OUT = HEAD + `
in vec2 u; out vec4 o; uniform sampler2D eyeT, camT; uniform vec4 box; uniform float rad; uniform vec2 res; uniform float mode;
vec3 tone(vec3 c){ float m = max(c.r, max(c.g, c.b)); c *= 1. / (1. + .16 * m * m); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }
void main(){
  vec2 px = u * res, c = box.xy + box.zw * .5, d = abs(px - c) - box.zw * .5 + rad;
  float in_ = length(max(d, 0.)) + min(max(d.x, d.y), 0.) - rad;
  vec3 e = tone(texture(eyeT, u).rgb), p = tone(texture(camT, u).rgb);
  p = mix(vec3(dot(p, vec3(.3,.6,.1))), p, 1.06);
  o = vec4(mode > .5 ? p : mix(p, e, clamp(in_ + .5, 0., 1.)), 1.);
}`;

class Stage {
  constructor(canvas) {
    this.cv = canvas;
    const gl = this.gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance", preserveDrawingBuffer: false });
    if (!gl) throw new Error("This browser has no WebGL 2, which the stage needs.");
    if (!gl.getExtension("EXT_color_buffer_float") && !gl.getExtension("EXT_color_buffer_half_float")) throw new Error("This device cannot add up light in floating point, which the stage needs.");
    this.pTop = this.prog(VS_TOP, FS_TOP); this.pTab = this.prog(VS_TABLE, FS_TABLE);
    this.pCopy = this.prog(VS_FULL, FS_COPY); this.pOut = this.prog(VS_FULL, FS_OUT);
    this.pDepth = this.prog(VS_TOP, HEAD + "in vec3 N,W; in vec4 S; in float Z; void main(){}");
    this.quad = gl.createVertexArray(); gl.bindVertexArray(this.quad);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    // shadow map
    this.sh = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.sh);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, 1024, 1024);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    this.shF = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, this.shF);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this.sh, 0);
    gl.drawBuffers([gl.NONE]);
    this.sun = norm([-.62, -.50, .72]);
    this.L = M.mul(M.ortho(60, 10, 260), M.look(this.sun.map((v, i) => v * 130 + [0, 0, 14][i]), [0, 0, 14], [0, 0, 1]));
    this.blue = linear("2F6FE4");
    this.elev = 47; this.azim = -90; this.shift = [0, 0]; this.fill = 460;
    this.tilt = 0; this.tiltDir = 0;
    this.parts = []; this.w = this.h = 0;
  }
  prog(v, f) {
    const gl = this.gl, p = gl.createProgram();
    for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) {
      const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o);
      if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o));
      gl.attachShader(p, o);
    }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n.replace("[0]", "")] = gl.getUniformLocation(p, n); }
    return { p, u };
  }
  target(w, h, depth) {
    const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA16F, w, h);
    for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR);
    for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
    const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    let r = null;
    if (depth) { r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, r); }
    return { t, f, r, w, h };
  }
  drop(o) { if (o) { const gl = this.gl; gl.deleteTexture(o.t); gl.deleteFramebuffer(o.f); if (o.r) gl.deleteRenderbuffer(o.r); } }
  resize(w, h) {
    if (w === this.w && h === this.h) return;
    this.w = w; this.h = h; this.cv.width = w; this.cv.height = h;
    ["tmp", "sum", "acc", "cam"].forEach(k => { this.drop(this[k]); this[k] = this.target(w, h, k === "tmp"); });
    this.fresh = true;
  }
  mesh(m) {   // {q, pos, nrm, idx, wide} as base64, or typed arrays
    const gl = this.gl, vao = gl.createVertexArray(), get = (k, T) => typeof m[k] === "string" ? new T(bytes(m[k])) : m[k];
    gl.bindVertexArray(vao);
    const pos = get("pos", Int16Array), nrm = get("nrm", Int8Array), idx = get("idx", m.wide ? Uint32Array : Uint16Array), bufs = [];
    const put = (t, d) => { const b = gl.createBuffer(); bufs.push(b); gl.bindBuffer(t, b); gl.bufferData(t, d, gl.STATIC_DRAW); };
    put(gl.ARRAY_BUFFER, pos); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 0, 0);
    put(gl.ARRAY_BUFFER, nrm); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 0, 0);
    put(gl.ELEMENT_ARRAY_BUFFER, idx); gl.bindVertexArray(null);
    return { vao, bufs, n: idx.length, q: m.q, type: m.wide ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT };
  }
  free(g) { const gl = this.gl; g.bufs.forEach(b => gl.deleteBuffer(b)); gl.deleteVertexArray(g.vao); }
  view() {
    const e = this.elev * RAD, a = this.azim * RAD, f = 1 / Math.tan(13 * RAD), dpr = this.dpr || 1;
    const D = 72 * f * (this.h / 2) / (this.fill * dpr), t = [0, 0, 8];
    this.eye = [t[0] + D * Math.cos(e) * Math.cos(a), t[1] + D * Math.cos(e) * Math.sin(a), t[2] + D * Math.sin(e)];
    const P = M.persp(f, this.w / this.h, D * .4, D * 6); P[8] = -this.shift[0]; P[9] = -this.shift[1];
    this.VP = M.mul(P, M.look(this.eye, t, [0, 0, 1]));
    const c = Math.cos(this.tiltDir), s = Math.sin(this.tiltDir), k = Math.cos(this.tilt), g = Math.sin(this.tilt);
    // Rz(dir) * Ry(tilt) * Rz(-dir)
    this.T = new Float32Array([c * c * k + s * s, c * s * (k - 1), -c * g, c * s * (k - 1), s * s * k + c * c, -s * g, c * g, s * g, k]);
  }
  project(p) { // mm -> css px inside the canvas
    const v = this.VP, w = v[3] * p[0] + v[7] * p[1] + v[11] * p[2] + v[15];
    return [((v[0] * p[0] + v[4] * p[1] + v[8] * p[2] + v[12]) / w * .5 + .5) * this.w / this.dpr, (.5 - (v[1] * p[0] + v[5] * p[1] + v[9] * p[2] + v[13]) / w * .5) * this.h / this.dpr];
  }
  drawParts(pr, ang) {
    const gl = this.gl;
    for (const x of this.parts) {
      gl.uniform1f(pr.u.q, x.g.q); gl.uniform1f(pr.u.z0, x.z0); gl.uniform1f(pr.u.ang, ang);
      if (pr.u.zmap) gl.uniform2f(pr.u.zmap, x.flip || 0, x.flip ? -1 : 1);
      if (pr.u.col) { gl.uniform3fv(pr.u.col, x.col); gl.uniform1fv(pr.u.bz, x.bz); gl.uniform1i(pr.u.nb, x.nb); }
      gl.bindVertexArray(x.g.vao); gl.drawElements(gl.TRIANGLES, x.g.n, x.g.type, 0);
    }
  }
  sample(ang, jx, jy) { // one instant, into this.tmp
    const gl = this.gl;
    gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shF); gl.viewport(0, 0, 1024, 1024); gl.clear(gl.DEPTH_BUFFER_BIT);
    let p = this.pDepth; gl.useProgram(p.p); gl.uniformMatrix4fv(p.u.VP, false, this.L); gl.uniformMatrix3fv(p.u.T, false, this.T); gl.uniform2f(p.u.jit, 0, 0);
    this.drawParts(p, ang);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.tmp.f); gl.viewport(0, 0, this.w, this.h); gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.sh);
    for (p of [this.pTop, this.pTab]) {
      gl.useProgram(p.p); gl.uniformMatrix4fv(p.u.VP, false, this.VP); gl.uniformMatrix4fv(p.u.L, false, this.L);
      gl.uniform2f(p.u.jit, jx / this.w * 2, jy / this.h * 2); gl.uniform1i(p.u.shadow, 0); gl.uniform3fv(p.u.sun, this.sun); gl.uniform3fv(p.u.eye, this.eye);
      if (p === this.pTop) { gl.uniformMatrix3fv(p.u.T, false, this.T); this.drawParts(p, ang); }
      else { gl.uniform3fv(p.u.blue, this.blue); gl.disable(gl.CULL_FACE); gl.bindVertexArray(this.quad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
    }
  }
  blit(src, dst, k) { // dst += src * k
    const gl = this.gl; gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, dst.f); gl.viewport(0, 0, dst.w, dst.h); gl.useProgram(this.pCopy.p);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.uniform1i(this.pCopy.u.t, 0); gl.uniform1f(this.pCopy.u.k, k);
    gl.bindVertexArray(this.quad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  clear(dst) { const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, dst.f); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }
  expose(dst, a0, a1, n) { // average n instants spread over a0..a1 into dst
    const gl = this.gl; this.clear(dst); this.seq = this.seq || 0;
    for (let i = 0; i < n; i++) {
      const j = this.seq++ % 64, jx = (j * .754877666 + .5) % 1 - .5, jy = (j * .569840291 + .5) % 1 - .5, u = (i + (this.seq * .6180339) % 1) / n;
      this.sample(a0 + (a1 - a0) * u, jx, jy);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); this.blit(this.tmp, dst, 1 / n); gl.disable(gl.BLEND);
    }
  }
  see(a0, a1, n, dt) { // the eye: light fades over ~45 ms
    const gl = this.gl, k = this.fresh ? 1 : 1 - Math.exp(-dt / .045);
    this.expose(this.sum, a0, a1, n);
    if (this.fresh) { this.clear(this.acc); this.fresh = false; }
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); this.blit(this.sum, this.acc, k); gl.disable(gl.BLEND);
  }
  show(box, rad, mode = 0) {
    const gl = this.gl, u = this.pOut.u; gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, this.w, this.h); gl.useProgram(this.pOut.p);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.acc.t); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.cam.t);
    gl.uniform1i(u.eyeT, 0); gl.uniform1i(u.camT, 1); gl.uniform4f(u.box, ...box); gl.uniform1f(u.rad, rad); gl.uniform2f(u.res, this.w, this.h); gl.uniform1f(u.mode, mode);
    gl.bindVertexArray(this.quad); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
}

// ---- the top's physics: same drag model as sb/physics.py -----------------------------------
class Top {
  constructor() { this.th = 0; this.w = 0; this.hold = null; this.tilt = .004; this.prec = 0; this.down = false; this.ph = null; }
  get rpm() { return Math.abs(this.w) * 60 / TAU; }
  drag(w) {
    const m = this.ph.mass_g / 1000, r = .036;
    return 2 / 3 * .2 * m * 9.81 * .35e-3 + 1.8 * .6 * w * w * r ** 5 * 3.87 / Math.sqrt(Math.max(w * r * r / 1.5e-5, 1));
  }
  flick(rpm) { this.hold = null; this.down = false; this.w = rpm * TAU / 60; this.tilt = .05; }
  step(dt) {
    if (this.hold !== null) { this.w += (this.hold * TAU / 60 - this.w) * (1 - Math.exp(-dt / .12)); if (Math.abs(this.hold * TAU / 60 - this.w) < .02) this.w = this.hold * TAU / 60; this.down = false; this.tilt += (.0 - this.tilt) * (1 - Math.exp(-dt / .25)); return; }
    const s = Math.sign(this.w) || -1, wc = this.ph.rpm_crit * TAU / 60, lim = this.ph.tip_over_deg * RAD; let w = Math.abs(this.w);
    w = Math.max(0, w - this.drag(w) / this.ph.I3 * dt * (this.down ? 9 : 1));
    if (w > wc) this.tilt += (.004 - this.tilt) * (1 - Math.exp(-dt / .8));
    else if (!this.down) { this.tilt *= Math.exp(dt * (.5 + 5 * (1 - w / wc))); if (this.tilt > lim) { this.tilt = lim; this.down = true; } }
    this.prec += s * dt * (this.down ? w * .35 : Math.min(9, 420 / Math.max(w, 20)));
    this.w = s * w;
  }
}
