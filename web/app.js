/* app.js : the live page: the chip runs in a background thread, the wires are lit on the graphics card, the handheld and the read-outs around it.
   window.CHIP = the netlist with a program in its memory, PROGRAM = what is to be said about that program, MAPS = wire number of every pixel, PHOTO (optional) = the photographs under the wires,
   LOOKS (optional) = several drawings for the same 72 electrodes of the glass.  Attributes of #stage: data-photo = script with the photographs, fetched when they are asked for, data-tiles = folder with full size tiles */
(async function () {
"use strict";
const $ = id => document.getElementById(id), MP = window.MAPS, PG = window.PROGRAM || {}; let CH = window.CHIP; const NM = window.NAMES, HZ = 16384, { b64, unpack, withProgram, programOf } = chipLib(), NN = CH.n, F = MP.f, MW = MP.w, MH = MP.h, NONE = 65535;
let d = unpack(CH), NT = CH.nt; const num = v => Math.round(v).toLocaleString("ru-RU"), hex = (v, n) => v.toString(16).toUpperCase().padStart(n, "0");
const WHOLE = CH, LOGIC = CH.nd; let S = null, view = { x: 0, y: 0, s: 1 }, hover = NONE, pin = NONE, marked = [], heat = new Float32Array(NN), pace = "run", dirty = true, waves = [], breaking = false;
const FL = window.FAULTS, broken = new Map(), kindOf = i => i >= LOGIC ? 5 : FL && FL.kind ? FL.kind[i] : 0;

// ------------------------------------------------------------------ the maps: wire number of every pixel
async function inflate(s) { const st = new Blob([b64(s)]).stream().pipeThrough(new DecompressionStream("deflate")); return new Uint16Array(await new Response(st).arrayBuffer()); }
const kept = { get: k => { try { return localStorage.getItem(k); } catch (_) { return null; } }, set: (k, v) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (_) { } } };          // what this browser remembers: the look of the glass and the program opened last
const LOOKS = window.LOOKS || [{ id: "toy", art: window.ART, names: NM.seg }]; let glass, look = null;
function dress(l) {                                                 // one glass, several drawings: the electrodes are the same, only their shapes change
  look = l; glass = drawLcd($("lcd"), l.art, l.names); document.querySelector(".device").dataset.look = l.id; if (S) for (let i = 0; i < 72; i++) glass.set(i, S.lcd[i] / 255); if ($("look")) for (const b of $("look").children) b.classList.toggle("on", b.dataset.look === l.id);
  glass.el.forEach((e, i) => { e.addEventListener("pointerenter", () => { marked = [d.io[15 + i % 36]]; dirty = true; }); e.addEventListener("pointerleave", () => { marked = []; dirty = true; }); });
}
dress(LOOKS.find(l => l.id === kept.get("kb-look")) || LOOKS[0]); if ($("look")) for (const b of $("look").children) b.onclick = () => { const l = LOOKS.find(q => q.id === b.dataset.look); if (l && l !== look) { dress(l); kept.set("kb-look", l.id); } };
if (FL && typeof FL.kind === "string") { FL.kind = new Uint8Array(b64(FL.kind)); FL.at = new Uint8Array(b64(FL.at)); }
const failed = t => { $("fail").hidden = false; $("fail").textContent = t; };
let mapM, mapD; try { [mapM, mapD] = await Promise.all([inflate(MP.metal), inflate(MP.diff)]); } catch (e) { failed("Этот браузер не поддерживает изображение кристалла. Требуется современная версия Chrome, Edge, Firefox или Safari."); }

// ------------------------------------------------------------------ graphics
const cv = $("gl"); let gl = mapM && cv.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance" });
if (mapM && !gl) failed("Изображение кристалла недоступно: в браузере отключена работа с видеокартой (WebGL 2). Игра при этом работает.");
const TW = 128, TH = Math.ceil(NN / TW), st = new Uint8Array(TW * TH * 4); let P1, P2, P3, U1 = {}, U2 = {}, U3 = {}, tx = {}, vao, vbuf, PHOTO = false;
const VS = `#version 300 es
void main(){ vec2 p = vec2(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1.); gl_Position = vec4(p, 0., 1.); }`;
const FS = `#version 300 es
precision highp float; precision highp int; precision highp usampler2D; precision highp sampler2D;
uniform sampler2D uMetal, uSil, uState; uniform usampler2D uNM, uND; uniform vec2 uOrg, uView, uSize; uniform float uScale; uniform int uMode, uPhoto; uniform vec4 uLay; uniform uint uHov, uPin; out vec4 o;
vec4 st(uint i){ return texelFetch(uState, ivec2(int(i & 127u), int(i >> 7u)), 0); }
vec3 ramp(float a){ vec3 c = mix(vec3(.10,.09,.17), vec3(.22,.20,.52), smoothstep(0.,.25,a)); c = mix(c, vec3(.86,.31,.30), smoothstep(.2,.6,a)); return mix(c, vec3(1.,.86,.52), smoothstep(.55,1.,a)); }
vec3 wire(vec4 s, vec3 on, vec3 off){ if (uMode == 1) return ramp(s.g); vec3 c = mix(off, on, s.r); return mix(c, vec3(1.,.98,.93), s.b * .75); }
vec3 at(vec2 p){
  if (p.x < 0. || p.y < 0. || p.x >= uSize.x || p.y >= uSize.y) return vec3(.039,.031,.051);
  ivec2 q = ivec2(p); uint d = texelFetch(uND, q, 0).r, m = texelFetch(uNM, q, 0).r; bool n = d != 65535u && (d & 32768u) != 0u; if (n) d &= 32767u;      // the upper bit of the silicon map: n type
  vec2 uv = p / uSize; vec3 ph; if (uPhoto == 1) ph = mix(texture(uSil, uv).rgb, texture(uMetal, uv).rgb, uLay.w);
  else { ph = vec3(.55,.47,.67); if (d != 65535u && uLay.y > 0.) ph = n ? vec3(.62,.78,.36) : vec3(.30,.60,.80); if (m != 65535u && uLay.x > 0.) ph = mix(ph, vec3(.90,.88,.74), d == 65535u ? .86 : .72); }          // no photo here: the layers are drawn
  float g = dot(ph, vec3(.3,.59,.11)); vec3 c = uMode == 2 ? ph : uMode == 3 ? vec3(g) * .26 : uPhoto == 1 ? mix(vec3(g), ph, .6) * uLay.z : vec3(.085,.075,.115);
  if (uMode < 2) {
    if (uLay.y > 0. && d != 65535u) c = mix(c, wire(st(d), vec3(.42,.80,.66), vec3(.09,.17,.22)), .82);
    if (uLay.x > 0. && m != 65535u) c = mix(c, wire(st(m), vec3(1.,.74,.38), vec3(.15,.19,.33)), .88);
  }
  bool see = uMode == 2 && uPhoto == 1; if (uHov != 65535u && (d == uHov || m == uHov)) c = see ? mix(c, vec3(1.,.9,.35), .42) : mix(c, vec3(1.), .8); if (uPin != 65535u && (d == uPin || m == uPin)) c = see ? mix(c, vec3(.2,.85,1.), .45) : mix(c, vec3(.55,.92,1.), .85);
  return c; }
void main(){ vec2 f = vec2(gl_FragCoord.x, uView.y - gl_FragCoord.y); vec3 c = vec3(0.); for (int i = 0; i < 4; i++) c += at(uOrg + (f + vec2(i & 1, i >> 1) * .5 - .25) * uScale); o = vec4(c * .25, 1.); }`;
const VT = `#version 300 es
precision highp float; layout(location=0) in vec2 aPos; layout(location=1) in vec2 aSize; layout(location=2) in vec2 aGT; layout(location=3) in float aKind; uniform sampler2D uState; uniform vec2 uOrg, uView; uniform float uScale; uniform int uMode, uRom; out vec4 vC; out vec2 vP; flat out vec2 vH;
const vec3 K[8] = vec3[8](vec3(.27,.36,.37), vec3(1.,.40,.33), vec3(1.,.76,.36), vec3(.42,.72,1.), vec3(.80,.56,1.), vec3(.62,.60,.68), vec3(.33,.52,.46), vec3(.61,.88,.55));
void main(){ int g = int(aGT.x); vec4 s = texelFetch(uState, ivec2(g & 127, g >> 7), 0); float on = aGT.y > .5 ? step(.5, s.r) : step(s.r, .5); vec2 sz = max(uMode == 2 ? aSize + 2. : aSize, vec2(1.7 * uScale)); if (uRom == 0 && aKind > 4.5 && aKind < 5.5) sz = vec2(0.); vec2 k = vec2(gl_VertexID & 1, gl_VertexID >> 1);
  vec2 p = (aPos + (k - .5) * sz - uOrg) / uScale / uView; gl_Position = vec4(p.x * 2. - 1., 1. - p.y * 2., 0., 1.); vec3 c = aGT.y > .5 ? vec3(.37,.89,.73) : vec3(1.,.58,.66); float big = clamp(aSize.x / uScale / 5., 0., 1.);
  vH = sz / uScale * .5; vP = (k - .5) * sz / uScale; vC = uMode == 2 ? vec4(c, 1.) : uMode == 3 ? vec4(K[int(aKind)], aKind < .5 || aKind > 4.5 ? .85 : .95) : uMode == 1 ? vec4(c, .15 + .5 * s.g) : on > .5 ? vec4(c, mix(.62, .95, big)) : vec4(vec3(.05,.04,.08), mix(.10, .75, big)); }`;
const FT = `#version 300 es
precision mediump float; uniform int uFrame; in vec4 vC; in vec2 vP; flat in vec2 vH; out vec4 o; void main(){ vec2 e = vH - abs(vP); o = uFrame == 1 ? vec4(vC.rgb, min(e.x, e.y) < 1.7 ? .95 : .05) : vC; }`;
const VP = `#version 300 es
precision highp float; uniform vec4 uBox; uniform vec2 uOrg, uView; uniform float uScale; out vec2 vUV, vMap;
void main(){ vec2 k = vec2(gl_VertexID & 1, gl_VertexID >> 1); vUV = k; vMap = uBox.xy + k * uBox.zw; vec2 p = (vMap - uOrg) / uScale / uView; gl_Position = vec4(p.x * 2. - 1., 1. - p.y * 2., 0., 1.); }`;
const FP = `#version 300 es
precision highp float; precision highp int; precision highp usampler2D; uniform sampler2D uTile; uniform usampler2D uNM, uND; uniform uint uHov, uPin; in vec2 vUV, vMap; out vec4 o;
void main(){ vec3 c = texture(uTile, vUV).rgb; ivec2 q = ivec2(vMap); uint d = texelFetch(uND, q, 0).r, m = texelFetch(uNM, q, 0).r; if (d != 65535u) d &= 32767u;
  if (uHov != 65535u && (d == uHov || m == uHov)) c = mix(c, vec3(1.,.9,.35), .42); if (uPin != 65535u && (d == uPin || m == uPin)) c = mix(c, vec3(.2,.85,1.), .45); o = vec4(c, 1.); }`;
function program(v, f) { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); return p; }
const uni = (p, l) => Object.fromEntries(l.map(n => [n, gl.getUniformLocation(p, n)]));
const PH = $("stage").dataset, early = !!window.PHOTO, tiles = new Map(), SIDE = 1024 / F; let fetching = null, tilesDead = !PH.tiles || location.protocol === "file:", busy = 0;          // early: the page brought the photographs, then they lie under the signals too
function picture(im) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; }
async function takePhoto() { const p = window.PHOTO; if (!p) return; window.PHOTO = null; const l = []; for (const src of [p.metal, p.silicon]) { const im = new Image(); im.src = src; await im.decode(); l.push(picture(im)); } [tx.pm, tx.ps] = l; PHOTO = true; }
function wantPhoto() {
  if (PHOTO || !gl || !PH.photo || fetching) return; const b = $("mode").querySelector("[data-mode='2']"), was = b.textContent; b.textContent = "Загрузка…";
  fetching = new Promise((ok, no) => { const e = document.createElement("script"); e.src = PH.photo; e.onload = ok; e.onerror = no; document.head.appendChild(e); }).then(takePhoto).catch(() => { if (lay.mode === 2) setMode(4); }).finally(() => { b.textContent = was; fetching = null; dirty = true; });
}
/* the photograph at full size, in tiles of 1024 pixels: only those in sight, the 48 used last stay in memory */
function tile(k) {
  let t = tiles.get(k); if (t) { tiles.delete(k); tiles.set(k, t); return t; } if (tilesDead || busy > 5) return null; t = { tex: null }; tiles.set(k, t); busy++; const im = new Image();
  im.onload = () => { busy--; dirty = true; try { t.tex = picture(im); t.w = im.width / F; t.h = im.height / F; } catch (_) { tilesDead = true; } while (tiles.size > 48) { const [o, q] = tiles.entries().next().value; if (q.tex) gl.deleteTexture(q.tex); tiles.delete(o); } }; im.onerror = () => { busy--; tilesDead = true; }; im.src = `${PH.tiles}/${k}.jpg`; return t;
}
function drawTiles(bind, W, H, s) {
  gl.useProgram(P3); bind(U3.uNM, tx.m, 2); bind(U3.uND, tx.d, 3); gl.uniform2f(U3.uOrg, view.x, view.y); gl.uniform2f(U3.uView, W, H); gl.uniform1f(U3.uScale, s); gl.uniform1ui(U3.uHov, hover); gl.uniform1ui(U3.uPin, pin);
  const c = $("l-metal").checked ? "m" : "s", n = v => Math.floor(v / SIDE); for (let j = Math.max(0, n(view.y)); j <= Math.min(n(MH - 1), n(view.y + H * s)); j++) for (let i = Math.max(0, n(view.x)); i <= Math.min(n(MW - 1), n(view.x + W * s)); i++) { const t = tile(`${c}/${i}_${j}`); if (!t || !t.tex) continue; bind(U3.uTile, t.tex, 0); gl.uniform4f(U3.uBox, i * SIDE, j * SIDE, t.w, t.h); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
}
async function setupGL() {
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); P1 = program(VS, FS); P2 = program(VT, FT); U1 = uni(P1, ["uPhoto", "uMetal", "uSil", "uState", "uNM", "uND", "uOrg", "uView", "uSize", "uScale", "uMode", "uLay", "uHov", "uPin"]); U2 = uni(P2, ["uState", "uOrg", "uView", "uScale", "uMode", "uRom", "uFrame"]); P3 = program(VP, FP); U3 = uni(P3, ["uBox", "uOrg", "uView", "uScale", "uTile", "uNM", "uND", "uHov", "uPin"]);
  const map = a => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16UI, MW, MH, 0, gl.RED_INTEGER, gl.UNSIGNED_SHORT, a); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST); return t; }; tx.m = map(mapM); tx.d = map(mapD);
  tx.s = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tx.s); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, TW, TH, 0, gl.RGBA, gl.UNSIGNED_BYTE, st); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST);
  const none = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, 1, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, new Uint8Array(3)); return t; }; PHOTO = false; tiles.clear(); tx.pm = none(); tx.ps = none(); await takePhoto();
  vao = gl.createVertexArray(); gl.bindVertexArray(vao); vbuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vbuf); gl.bufferData(gl.ARRAY_BUFFER, NT * 28, gl.STATIC_DRAW); for (let i = 0; i < 4; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, i < 3 ? 2 : 1, gl.FLOAT, false, 28, i * 8); gl.vertexAttribDivisor(i, 1); } gl.bindVertexArray(null);
}
if (gl) try { await setupGL(); } catch (e) { gl = null; failed("Изображение кристалла недоступно: видеокарта не смогла его построить. Игра при этом работает."); }
cv.addEventListener("webglcontextlost", e => e.preventDefault()); cv.addEventListener("webglcontextrestored", async () => { await setupGL(); dots(); if (lay.mode === 2) wantPhoto(); dirty = true; });
function dots() { if (!gl) return; const a = new Float32Array(NT * 7); for (let i = 0; i < NT; i++) a.set([(d.x[i] - MP.x0) / F, (d.y[i] - MP.y0) / F, d.w[i] / F, d.h[i] / F, d.gate[i], d.type[i], kindOf(i)], i * 7); gl.bindBuffer(gl.ARRAY_BUFFER, vbuf); gl.bufferData(gl.ARRAY_BUFFER, a, gl.STATIC_DRAW); }          // the transistors; those of the program memory change with the program
const lay = { mode: 0 };
function draw() {
  if (!gl || document.body.classList.contains("big")) return; const W = cv.width, H = cv.height; gl.viewport(0, 0, W, H); const bind = (u, t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(u, i); };
  gl.disable(gl.BLEND); gl.useProgram(P1); bind(U1.uMetal, tx.pm, 0); bind(U1.uSil, tx.ps, 1); bind(U1.uNM, tx.m, 2); bind(U1.uND, tx.d, 3); bind(U1.uState, tx.s, 4); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, TW, TH, gl.RGBA, gl.UNSIGNED_BYTE, st);
  const m = $("l-metal").checked, q = $("l-sil").checked, s = view.s / dpr(); gl.uniform2f(U1.uOrg, view.x, view.y); gl.uniform2f(U1.uView, W, H); gl.uniform2f(U1.uSize, MW, MH); gl.uniform1f(U1.uScale, s); gl.uniform1i(U1.uMode, lay.mode === 4 ? 2 : lay.mode); gl.uniform1i(U1.uPhoto, PHOTO && (lay.mode === 2 || early && lay.mode !== 4) ? 1 : 0); gl.uniform4f(U1.uLay, m ? 1 : 0, q ? 1 : 0, .42, m ? 1 : 0); gl.uniform1ui(U1.uHov, hover); gl.uniform1ui(U1.uPin, pin); gl.drawArrays(gl.TRIANGLES, 0, 3);
  const shot = lay.mode === 2, near = s < .9; if (shot && PHOTO && s < .75) drawTiles(bind, W, H, s);
  if (($("l-tr").checked || lay.mode === 3 || breaking) && lay.mode !== 4 && (!shot || near)) { gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(P2); gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, tx.s); gl.uniform1i(U2.uState, 4); gl.uniform2f(U2.uOrg, view.x, view.y); gl.uniform2f(U2.uView, W, H); gl.uniform1f(U2.uScale, s); gl.uniform1i(U2.uMode, lay.mode); gl.uniform1i(U2.uFrame, shot ? 1 : 0); gl.uniform1i(U2.uRom, !shot || PG.factory && CH === WHOLE ? 1 : 0); gl.bindVertexArray(vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, NT); gl.bindVertexArray(null); }
}

// ------------------------------------------------------------------ moving over the chip (view: map pixel in the corner, map pixels per screen pixel)
const stage = $("stage"), dpr = () => Math.min(2, window.devicePixelRatio || 1), size = () => [stage.clientWidth, stage.clientHeight];
function resize() { const [w, h] = size(), r = dpr(); cv.width = Math.round(w * r); cv.height = Math.round(h * r); stage.style.setProperty("--tools", document.querySelector(".tools").offsetHeight + 24 + "px"); }
function clamp() { const [w, h] = size(), fitS = Math.max(MW / w, MH / h); view.s = Math.min(fitS * 1.25, Math.max(.06, view.s)); const mw = w * view.s, mh = h * view.s; view.x = mw > MW ? (MW - mw) / 2 : Math.min(MW - mw * .5, Math.max(-mw * .5, view.x)); view.y = mh > MH ? (MH - mh) / 2 : Math.min(MH - mh * .5, Math.max(-mh * .5, view.y)); dirty = true; }
function fit() { const [w, h] = size(); view.s = Math.max(MW / w, MH / (h - 8)) * 1.02; view.x = (MW - w * view.s) / 2; view.y = (MH - h * view.s) / 2; clamp(); }
function zoom(f, cx, cy) { touched = true; const x = view.x + cx * view.s, y = view.y + cy * view.s; view.s *= f; clamp(); view.x = x - cx * view.s; view.y = y - cy * view.s; clamp(); }
let fly = null; function goto(x0, y0, x1, y1) { touched = true; const [w, h] = size(), s = Math.max((x1 - x0) / w, (y1 - y0) / h) * 1.15; fly = { t: performance.now(), a: { ...view }, b: { x: (x0 + x1) / 2 - w * s / 2, y: (y0 + y1) / 2 - h * s / 2, s } }; if (matchMedia("(prefers-reduced-motion: reduce)").matches) fly.t -= 1e4; }
let touched = false; new ResizeObserver(() => { resize(); touched ? clamp() : fit(); }).observe(stage); resize(); fit();
$("zin").onclick = () => zoom(.7, ...size().map(v => v / 2)); $("zout").onclick = () => zoom(1.43, ...size().map(v => v / 2)); $("zfit").onclick = () => { fly = null; touched = false; fit(); setTag(null); };
const touch = new Map(); let moved = 0, pinch = 0;
cv.addEventListener("wheel", e => { e.preventDefault(); fly = null; zoom(Math.exp(Math.max(-120, Math.min(120, e.deltaY)) * .0022), e.offsetX, e.offsetY); }, { passive: false });
cv.addEventListener("pointerdown", e => { cv.setPointerCapture(e.pointerId); touch.set(e.pointerId, [e.offsetX, e.offsetY]); moved = 0; pinch = 0; fly = null; });
cv.addEventListener("pointermove", e => {
  const p = touch.get(e.pointerId); if (!p) { point(e.offsetX, e.offsetY); return; }
  const n = [e.offsetX, e.offsetY];
  if (touch.size === 1) { moved += Math.abs(n[0] - p[0]) + Math.abs(n[1] - p[1]); if (moved > 5) { touched = true; cv.classList.add("drag"); view.x -= (n[0] - p[0]) * view.s; view.y -= (n[1] - p[1]) * view.s; clamp(); } }
  else { touch.set(e.pointerId, n); const [a, b] = [...touch.values()], q = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoom(pinch / q, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); pinch = q; moved = 99; }
  touch.set(e.pointerId, n);
});
for (const t of ["pointerup", "pointercancel"]) cv.addEventListener(t, e => { const had = touch.delete(e.pointerId); cv.classList.remove("drag"); if (had && t === "pointerup" && moved <= 5 && breaking) { point(e.offsetX, e.offsetY); if (trHit >= 0) snap(trHit); } else if (had && t === "pointerup" && moved <= 5) { point(e.offsetX, e.offsetY); pin = pin === hover || hover === NONE ? NONE : hover; waves = []; card(); dirty = true; } });
cv.addEventListener("pointerleave", () => { hover = NONE; trHit = -1; card(); marksOld = ""; dirty = true; });

// ------------------------------------------------------------------ what is under the pointer
const G = 40, cells = new Map(); function sortCells() { cells.clear(); for (let i = 0; i < NT; i++) { const k = (d.x[i] / G | 0) + "," + (d.y[i] / G | 0); (cells.get(k) || cells.set(k, []).get(k)).push(i); } nGates.fill(0); for (let i = 0; i < NT; i++) nGates[d.gate[i]]++; }
let trHit = -1, lastPt = null;
function point(x, y) {
  lastPt = [x, y]; const px = view.x + x * view.s, py = view.y + y * view.s, ix = px | 0, iy = py | 0; if ($("pos")) $("pos").textContent = ix >= 0 && iy >= 0 && ix < MW && iy < MH ? `x ${Math.round(px * F + MP.x0)}, y ${Math.round(py * F + MP.y0)}` : ""; let n = NONE; trHit = -1;
  if (mapM && ix >= 0 && iy >= 0 && ix < MW && iy < MH) {
    const r = Math.max(1, Math.round(view.s)), look = (m) => { for (let q = 0; q <= r; q++) for (let dy = -q; dy <= q; dy++) for (let dx = -q; dx <= q; dx++) { const X = ix + dx, Y = iy + dy; if (X >= 0 && Y >= 0 && X < MW && Y < MH && m[Y * MW + X] !== NONE) return m[Y * MW + X] & 32767; } return NONE; };
    if ($("l-metal").checked) n = look(mapM); if (n === NONE && $("l-sil").checked) n = look(mapD);
    if (breaking || view.s < .8 && ($("l-tr").checked || lay.mode === 3)) { const X = px * F + MP.x0, Y = py * F + MP.y0, far = breaking ? Math.max(3, 14 * view.s * F) : 3, R = Math.ceil(far / G); let best = 9e9; for (let a = -R; a <= R; a++) for (let b = -R; b <= R; b++) for (const i of cells.get(((X / G | 0) + a) + "," + ((Y / G | 0) + b)) || []) { const ex = Math.abs(d.x[i] - X) - d.w[i] / 2, ey = Math.abs(d.y[i] - Y) - d.h[i] / 2, q = Math.max(ex, ey); if (q < far && q < best) { best = q; trHit = i; } } }
  }
  if (breaking) { n = NONE; dirty = true; } if (n !== hover) { hover = n; dirty = true; } card();
}
const isV = new Set(d.vdd), isG = new Set(d.vss), nameOf = n => isV.has(n) ? "питание, плюс" : isG.has(n) ? "питание, минус" : NM.nets[n] || "цепь без отдельного названия", nGates = new Uint16Array(NN);
const cap1 = s => s[0].toUpperCase() + s.slice(1);
let tag = null;
function card() {
  const n = pin !== NONE ? pin : hover, c = $("card"); $("unpin").hidden = pin === NONE; const slow = pace !== "run"; $("scope").hidden = !(pin !== NONE && slow);
  if (n === NONE && trHit < 0) { if (tag) { c.hidden = false; $("c-name").textContent = tag[1]; $("c-text").textContent = tag[3]; } else c.hidden = true; return; }
  c.hidden = false; const lvl = n === NONE ? "" : isV.has(n) || isG.has(n) ? "" : S ? (S.val[n] ? "Уровень: высокий (1)" : "Уровень: низкий (0)") : "";
  if (trHit >= 0 && (pin === NONE || breaking)) {
    const i = trHit, g = d.gate[i], open = S && S.val[g] === d.type[i], rom = i >= LOGIC; $("c-name").textContent = `${d.type[i] ? "n" : "p"}-транзистор${rom ? " в памяти программы" : ""}: ${open ? "открыт, пропускает ток" : "закрыт"}`;
    $("c-text").textContent = [`Управляет: ${nameOf(g)}`, `Соединяет: ${nameOf(d.a[i])} ↔ ${nameOf(d.b[i])}`, `Координаты: ${Math.round(d.x[i])}, ${Math.round(d.y[i])}`, faultText(i)].filter(Boolean).join("\n"); if (broken.has(i)) $("c-name").textContent = "Удалён: " + $("c-name").textContent.split(":")[0]; return;
  }
  const per = heat[n], often = slow ? "" : per > .05 ? `Переключается в среднем ${(+per.toFixed(1)).toLocaleString("ru-RU")} ${plural(+per.toFixed(1), "раз", "раза", "раз")} за такт.` : per > .0004 ? "Переключается редко." : "Сейчас не переключается."; $("c-name").textContent = cap1(nameOf(n)); $("c-text").textContent = [lvl && lvl + ".", isV.has(n) || isG.has(n) ? "Общая линия питания, подведена почти ко всем ячейкам." : nGates[n] ? `Управляет ${nGates[n]} ${plural(nGates[n], "транзистором", "транзисторами", "транзисторами")}.` : "Внутренняя точка между транзисторами.", often].filter(Boolean).join("\n");
}
const plural = (n, a, b, c) => n % 1 ? b : n % 10 === 1 && n % 100 !== 11 ? a : n % 10 > 1 && n % 10 < 5 && (n % 100 < 10 || n % 100 > 20) ? b : c;
$("unpin").onclick = () => { pin = NONE; waves = []; card(); dirty = true; };
function scope() { const c = $("scope"); if (c.hidden) return; const x = c.getContext("2d"), W = c.width, H = c.height, n = waves.length, w = W / 130; x.clearRect(0, 0, W, H); x.strokeStyle = "#8ee9ff"; x.lineWidth = 3; x.beginPath(); waves.forEach((v, i) => { const X = W - (n - i) * w, Y = v ? 10 : H - 10; i ? x.lineTo(X, Y) : x.moveTo(X, Y); x.lineTo(X + w, Y); }); x.stroke(); }

// ------------------------------------------------------------------ labels of the blocks
const tags = NM.blocks.map(b => { const e = document.createElement("button"); e.textContent = b[1]; e.onclick = () => { const on = tag !== b; setTag(on ? b : null); if (on) { const r = b[2]; goto(Math.min(...r.map(q => (q[0] - MP.x0) / F)), Math.min(...r.map(q => (q[1] - MP.y0) / F)), Math.max(...r.map(q => (q[2] - MP.x0) / F)), Math.max(...r.map(q => (q[3] - MP.y0) / F))); } else { fly = null; touched = false; fit(); } }; $("tags").appendChild(e); return [e, b]; });
let onTag = null; function setTag(b) { tag = b; onTag = null; for (const [e, q] of tags) { e.classList.toggle("on", q === b); if (q === b) onTag = e; } card(); }
function placeTags() {                                              // a label stands in the corner of its block; one that would have to go far to find room waits for a closer look
  const show = $("l-tag").checked, [w, h] = size(), used = [], small = w < 640, top = small ? 100 : 62, step = small ? 21 : 25;
  for (const [e, b] of tags) {
    const r = b[2][0], x = ((r[0] - MP.x0) / F - view.x) / view.s, y = ((r[1] - MP.y0) / F - view.y) / view.s, x1 = ((r[2] - MP.x0) / F - view.x) / view.s, y1 = ((r[3] - MP.y0) / F - view.y) / view.s, tw = e.offsetWidth || 90;
    let on = show && x1 > 20 && y1 > top && x < w - 20 && y < h - 20, X = Math.min(Math.max(x + 4, 6), Math.max(6, x1 - tw - 4, w - tw - 6 < x ? w - tw - 6 : 0) || 6), Y = Math.max(y + 4, top); X = Math.min(X, w - tw - 6); const Y0 = Y;
    if (on) for (let again = true; again;) { again = false; for (const [a, c, q] of used) if (Math.abs(Y - c) < step - 1 && X < a + q + 4 && X + tw + 4 > a) { Y = c + step; again = true; } }
    if (Y - Y0 > (small ? 14 : 52) || Y > h - 24) on = e === onTag; if (on) used.push([X, Y, tw]);
    e.style.visibility = on ? "visible" : "hidden"; e.style.transform = `translate(${X.toFixed(1)}px,${Y.toFixed(1)}px)`;
  }
}

// ------------------------------------------------------------------ breaking: a transistor taken out of the running chip
const WHAT = ["", "нарушается выполнение программы", "искажается содержимое памяти", "искажается изображение на табло", "кнопки или звук"], afterCyc = n => n < 1000 ? `${Math.round(n)} ${plural(Math.round(n), "такт", "такта", "тактов")}` : n < 16384 * 1.5 ? `${(n / 16384).toLocaleString("ru-RU", { maximumFractionDigits: 1 })} секунды игры` : `${Math.round(n / 16384)} ${plural(Math.round(n / 16384), "секунду", "секунды", "секунд")} игры`;
function faultText(i) { if (i >= LOGIC) return "Бит программы: здесь записана единица."; const k = kindOf(i); if (!FL || !FL.kind) return ""; return k >= 1 && k <= 4 ? `При удалении ${WHAT[k]} через ${afterCyc(Math.pow(2, FL.at[i] / 8))}.` : k === 7 ? "При удалении игра не нарушается, но сбиваются другие программы, тестовые режимы или включение питания." : k === 6 ? "При удалении изменений нет: функцию выполняет дублирующий транзистор." : k === 0 ? "При удалении изменений не обнаружено." : k === 5 ? "Бит программы." : ""; }
const blockOf = i => { const b = NM.blocks.find(b => b[2].some(r => d.x[i] >= r[0] && d.x[i] <= r[2] && d.y[i] >= r[1] && d.y[i] <= r[3])); return b ? b[1] : "Выводы по краю кристалла"; };
let hurt = false; function snap(i, how = 1) { hurt = true; const off = broken.has(i); if (off) broken.delete(i); else broken.set(i, how); W.postMessage({ t: "cut", list: [[i, off ? 0 : how]] }); listBroken(); }
let marksOld = "", spot = null;
function listBroken() {
  const l = $("b-list"); l.textContent = ""; for (const i of broken.keys()) { const e = document.createElement("li"), t = document.createElement("span"), b = document.createElement("b"), x = document.createElement("button"); b.textContent = `${d.type[i] ? "n" : "p"}-транзистор`; t.append(b, blockOf(i)); x.textContent = "вернуть"; x.onclick = () => snap(i); e.append(t, x); l.appendChild(e); }
  $("b-mend").hidden = !broken.size; $("break").textContent = broken.size ? `Удалено: ${broken.size}` : "Удаление"; for (const b of $("tries").children) b.classList.toggle("on", !!b.list && b.list.every(i => broken.has(i))); marksOld = ""; dirty = true;
}
function mend() { W.postMessage({ t: "cut", list: [...broken.keys()].map(i => [i, 0]) }); broken.clear(); listBroken(); restart(); }
function restart() { hurt = broken.size > 0; eggs = null; W.postMessage({ t: "reset" }); if (pace === "pause") setPace("run"); }
$("b-mend").onclick = $("mend").onclick = mend;
$("break").onclick = () => { breaking = !breaking; $("break").setAttribute("aria-pressed", breaking); $("broken").hidden = !breaking; if (breaking) { pin = NONE; hover = NONE; $("legend").hidden = true; } legend(); trHit = -1; card(); marksOld = ""; dirty = true; };
{ const box = $("tries"), add = (name, list, tip) => { const b = document.createElement("button"); b.textContent = name; b.title = tip; b.list = list; b.onclick = () => { const all = list.every(i => broken.has(i)); for (const i of list) if (broken.has(i) === all) snap(i); const i = list[0], X = (d.x[i] - MP.x0) / F, Y = (d.y[i] - MP.y0) / F; if (!all) goto(X - 130, Y - 130, X + 130, Y + 130); }; box.appendChild(b); };
  for (const [name, list, tip] of (FL && FL.show) || []) add(name, list, tip); const r = document.createElement("button"); r.textContent = "Случайный"; r.title = "Удалить один случайный транзистор"; r.onclick = () => { let i; do i = Math.floor(Math.random() * NT); while (broken.has(i)); snap(i); const X = (d.x[i] - MP.x0) / F, Y = (d.y[i] - MP.y0) / F; goto(X - 130, Y - 130, X + 130, Y + 130); }; box.appendChild(r); }
function placeMarks() {                                             // crosses on the broken transistors, a ring on the one the click would take
  const l = [...broken.keys()].map(i => [i, "cut"]); if (breaking && trHit >= 0 && !broken.has(trHit)) l.push([trHit, "aim"]); if (spot) l.push([-1, "spot"]); const key = l.map(q => q.join()).join(";") + (spot ? spot.join() : "") + "|" + view.x.toFixed(1) + "," + view.y.toFixed(1) + "," + view.s.toFixed(4); if (key === marksOld) return; marksOld = key;
  const box = $("marks"); while (box.children.length > l.length) box.lastChild.remove(); while (box.children.length < l.length) box.appendChild(document.createElement("i")); l.forEach(([i, c], n) => { const e = box.children[n]; e.className = c; const [X, Y] = i < 0 ? spot : [d.x[i], d.y[i]]; e.style.transform = `translate(${(((X - MP.x0) / F - view.x) / view.s).toFixed(1)}px,${(((Y - MP.y0) / F - view.y) / view.s).toFixed(1)}px)`; });
}
const LEGEND = {}; if (FL && FL.sum) { const C = { 1: "#ff6654", 2: "#ffc25c", 3: "#6bb8ff", 4: "#cc8fff", 6: "#9ce08c", 5: "#548575", 0: "#455c5e" }, n = FL.sum; LEGEND[3] = `<h3>Значимость транзисторов</h3><p>${num(FL.n)} ${plural(FL.n, "транзистор удалён", "транзистора удалены", "транзисторов удалены")} по одному с повторным запуском схемы${PHOTO || PG.factory ? "" : " (с заводской программой, затем с другими программами)"}. Цвет показывает первое обнаруженное нарушение.</p>` + [[1, "выполнение программы"], [2, "содержимое памяти"], [3, "изображение на табло"], [4, "кнопки или звук"], [6, "только другие программы и тестовые режимы"], [5, "есть дублирующий транзистор"], [0, "влияние не обнаружено"]].filter(([k]) => k !== 6 || n[6]).map(([k, t]) => `<div><i style="background:${C[k]}"></i>${t}<b>${num(k ? n[k] : n[0] - n[5])}</b></div>`).join("") + `<p>Светло-серым отмечены биты программы: единица соответствует транзистору. Они не испытывались.</p>`; }
if ($("about-photo")) LEGEND[2] = $("about-photo").innerHTML; if ($("about-layers")) LEGEND[4] = $("about-layers").innerHTML; let legendOf = 0;
function legend() { const h = !breaking && LEGEND[lay.mode], e = $("legend"); e.hidden = !h; if (h && legendOf !== lay.mode) { e.innerHTML = `<button class="x" aria-label="Закрыть пояснение">×</button>` + h; e.firstChild.onclick = () => { e.hidden = true; }; legendOf = lay.mode; const f = e.querySelector("form"); if (f) f.onsubmit = q => { q.preventDefault(); const m = /(\d{3,5})\D+(\d{3,5})/.exec(f.elements[0].value); if (m) goSpot(+m[1], +m[2]); }; } }
function setMode(m) { lay.mode = m; if (m === 2) wantPhoto(); legend(); if (W) W.postMessage({ t: "quiet", on: m === 1 }); for (const q of $("mode").children) q.classList.toggle("on", +q.dataset.mode === m); marksOld = ""; dirty = true; }
/* a place given in pixels of the photograph, as in the tables of netlist/: the page can be opened at it with #x,y */
function goSpot(x, y) { spot = [x, y]; setTag(null); const X = (x - MP.x0) / F, Y = (y - MP.y0) / F; if (lay.mode !== 2) setMode(PH.photo || PHOTO ? 2 : 4); goto(X - 55, Y - 55, X + 55, Y + 55); marksOld = ""; dirty = true; }
const fromAddress = () => { const m = /^#(\d{3,5}),(\d{3,5})$/.exec(location.hash); if (m && gl) goSpot(+m[1], +m[2]); }; addEventListener("hashchange", fromAddress);

// ------------------------------------------------------------------ the chip in its own thread
const src = `const chipLib=${chipLib.toString()};const refLib=${refLib.toString()};(${chipWorker.toString()})()`; let W = null; const url = URL.createObjectURL(new Blob([src], { type: "text/javascript" }));
function launch(head) {
  if (W) W.terminate(); try { W = new Worker(url); } catch (e) { failed("Браузер не разрешил расчёт схемы в фоновом режиме."); return false; } const me = W;
  W.onerror = e => { if (me !== W) return; const m = e.message || "ошибка"; S = eggs = null; $("state").textContent = /WebAssembly|CompileError/.test(m) ? "Этот браузер не может выполнить расчёт схемы: функция WebAssembly SIMD отсутствует или отключена. Требуется современная версия Chrome, Edge, Firefox или Safari." : "Расчёт схемы остановился, перезагрузите страницу. " + m; };
  W.onmessage = e => { if (me !== W) return; const m = e.data; if (m.t === "state") { S = m; W.postMessage({ t: "ack" }); onState(); } else if (m.t === "ready") $("state").textContent = "Сброс: отсчёт 0,5 секунды"; else if (m.t === "stopped") { seeking = false; setPace("pause"); } };
  CH = head; d = unpack(CH); NT = CH.nt; S = null; heat.fill(0); eggs = null; hurt = false; broken.clear(); sortCells(); dots(); listBroken(); $("n-tr").textContent = num(NT); $("n-trw").textContent = plural(NT, "транзистор", "транзистора", "транзисторов");
  W.postMessage({ t: "init", head: CH, wasm: b64(window.CORE), rom: programOf(CH) }); if (lay.mode === 1) W.postMessage({ t: "quiet", on: true }); return true;
}
/* another program in the masks of the chip: a file of 1856 bytes in the order page * 64 + place (that is how such dumps are usually kept).  It stays in this browser and is started again at the next visit.
   Known checksums are those of MAME (hh_sm510.cpp); the second value: do the figures of this glass fit the game */
const SUMS = { cb820c32: ["«Ну, погоди!» (ИМ-02)", 1], "553e2b09": ["«Разведчики космоса» (ИМ-13)", 1], bd27781d: ["«Тайны океана» (ИМ-03)", 0], "2806ab39": ["«Весёлый повар» (ИМ-04)", 0], f4c53ef0: ["«Космический мост» (ИМ-09)", 0] };
const crc32 = a => { let c = -1; for (const v of a) { c ^= v; for (let k = 0; k < 8; k++) c = c >>> 1 ^ (c & 1 ? 0xedb88320 : 0); } return ((c ^ -1) >>> 0).toString(16).padStart(8, "0"); };
function ownNote(head) { if ($("own")) $("own").hidden = head !== WHOLE; }          // the notice at the top of the page speaks of the program of the project, not of a program from a file
function aboutFile(a, name) { const c = crc32(a), k = SUMS[c]; return { title: k ? k[0] : name || "программа из файла", note: `Программа открыта из файла и сохранена только в этом браузере: при следующем открытии страницы она запустится автоматически. CRC32 ${c.toUpperCase()}${k ? ", сумма совпала с известной по MAME" : ""}.${k && !k[1] ? " У этой игры другое табло, поэтому фигуры на табло не соответствуют её рисунку." : ""}` }; }
async function openProgram(file) {
  const say = t => { $("prog-note").textContent = t; }; if (file.size < 0x740 || file.size > 0x1000) { say(`В файле ${num(file.size)} ${plural(file.size, "байт", "байта", "байт")}, а память кристалла вмещает 1 856. Нужен файл такой длины.`); return; } let a; try { a = new Uint8Array(await file.arrayBuffer()); } catch (_) { say("Файл прочитать не удалось."); return; }
  if (a.subarray(0, 0x740).every(v => v === a[0])) { say("В файле одни и те же байты, программы в нём нет."); return; }
  a = a.slice(0, 0x740); kept.set("kb-rom", btoa(String.fromCharCode(...a))); kept.set("kb-rom-name", file.name); run(withProgram(WHOLE, a), aboutFile(a, file.name));
}
async function run(head, about) {
  notesOf(about.notes || {}); $("prog-name").textContent = about.title; $("prog-note").textContent = about.note || ""; $("prog-back").hidden = head === WHOLE; ownNote(head); while (held.length) press(held[0], false); if (!launch(head)) return; setPace("run");
  if (snd) { const old = snd; snd = null; try { (await old).ac.close(); } catch (_) { } if (sound) soundOn(true); }
}
const OP = (o, p) => {
  const n = o & 15, k = o & 3; if (o >= 192) return "вызвать подпрограмму"; if (o >= 128) return "перейти на другую команду"; if (o < 16) return ["ничего не делать", "накопитель → звук и опрос кнопок", "старшая половина памяти", "накопитель → режим индикатора", "", "", "", "", "сложить с памятью", "сложить с памятью и переносом", "обратить накопитель", "обменять накопитель и адрес", "", "", "", ""][o] || (o < 8 ? `стереть бит ${k} в памяти` : `записать бит ${k} в память`);
  switch (o >> 4) { case 1: return n < 4 ? "обменять накопитель с памятью" : n < 8 ? "обменять с памятью, адрес + 1" : n < 12 ? "память → накопитель" : "обменять с памятью, адрес − 1"; case 2: return `накопитель = ${n}`; case 3: return `прибавить ${n}`; case 4: return `адрес памяти ${n & 3}.${((n >> 2) | (n & 12 ? 8 : 0)).toString(16).toUpperCase()}`; case 7: return `страница ${n}`;
    case 5: return ["проверить вход BA", "проверить вход B", "проверить перенос", "сравнить с памятью", "", "", "", "", "прошла ли секунда?", "показать две цифры", "накопитель равен 0?", "накопитель равен адресу?", "показать весь кадр", "цифра → индикатор", "особая команда", "адрес памяти (длинный)"][n] || `проверить бит ${k} в памяти`;
    case 6: return ["переключить набор знаков", "две цифры → индикатор", "биты → индикатор", "биты → индикатор", "адрес + 1", "обнулить секунды", "сбросить перенос", "установить перенос", "сбросить метку", "установить метку", "прочитать кнопки", "младшая половина памяти", "адрес − 1", "другая половина программы", "вернуться из подпрограммы", "вернуться и пропустить команду"][n]; } return "";
};
const row = [], keyOf = CH.reg.ramkey, cellName = k => `ячейка ${k >> 4}.${(k & 15).toString(16).toUpperCase()}`, notesOf = notes => { for (const c of $("ram").querySelectorAll("td")) { const k = +c.dataset.k; c.title = notes[k] ? `${cellName(k)}: ${notes[k]}` : cellName(k); c.classList.toggle("known", !!notes[k]); } };
{ const t = $("ram"); let h = "<tr><th></th>" + [..."0123456789ABC"].map(c => `<th>${c}</th>`).join("") + "</tr>"; for (let m = 0; m < 5; m++) h += `<tr><th>${m}</th>` + [...Array(13)].map((_, l) => `<td data-k="${m << 4 | l}">·</td>`).join("") + "</tr>"; t.innerHTML = h; for (const c of t.querySelectorAll("td")) { const i = keyOf.indexOf(+c.dataset.k); row[i] = c; c.onpointerenter = () => { marked = CH.reg.ram[i]; dirty = true; }; c.onpointerleave = () => { marked = []; dirty = true; }; } }
let oldRam = [], eggs = null, seeking = false; const EGG = Object.keys(NM.seg).filter(k => /(яйцо|кристалл) \d/.test(NM.seg[k])).map(k => { const m = /^H([12])\.o(\d)\.(\d)$/.exec(k); return (+m[1] - 1) * 36 + +m[2] * 4 + +m[3]; });
const figure = i => look.names[`H${i < 36 ? 1 : 2}.o${(i % 36) >> 2}.${i & 3}`];
const calm = () => pace === "slow" && slowX() > 300;               // so slow that every switching wire can be shown
function onState() {
  const s = S, dc = Math.max(s.dcyc, s.q ? .25 : 0, .25), slow = calm() || pace === "pause"; for (let i = 0; i < NN; i++) { const a = s.act[i] / dc; heat[i] += (a - heat[i]) * (slow ? 1 : .12); const j = i * 4; st[j] = s.val[i] * 255; st[j + 1] = Math.min(255, Math.sqrt(Math.min(1, heat[i] / 2)) * 255); st[j + 2] = slow && s.act[i] ? 255 : 0; } for (const n of marked) st[n * 4 + 2] = 255;
  for (let i = 0; i < 72; i++) glass.set(i, s.lcd[i] / 255);
  // when do the things on the belts step?  the chip itself tells: the time between two changes of their picture, in cycles
  const pic = EGG.map(i => s.lcd[i] > 127 ? 1 : 0).join(""), game = pic.includes("1"); if (!game) eggs = null; else if (!eggs) eggs = { pic, at: s.cyc, gap: [] }; else if (eggs.pic !== pic) { const g = s.cyc - eggs.at; if (g > 1500 && g < 40000) { eggs.gap.push(g); if (eggs.gap.length > 5) eggs.gap.shift(); } if (g > 1500) eggs.at = s.cyc; eggs.pic = pic; }
  if (pin !== NONE && slow) { waves.push(s.val[pin]); if (waves.length > 130) waves.shift(); scope(); } dirty = true;
}
const span = t => t < 1.5 ? "секунду" : t < 90 ? `${Math.round(t)} ${plural(Math.round(t), "секунду", "секунды", "секунд")}` : t < 5400 ? `${Math.round(t / 60)} ${plural(Math.round(t / 60), "минуту", "минуты", "минут")}` : `${Math.round(t / 3600)} ${plural(Math.round(t / 3600), "час", "часа", "часов")}`;
setInterval(() => {
  const s = S; if (!s) return; const k = s.check, reset = k && k.state === "wait", rel = s.rate / HZ; $("lcdnote").textContent = "";
  $("state").textContent = seeking ? "Выполнение до смены изображения" : pace === "pause" ? "Пауза" : reset ? "Сброс: отсчёт 0,5 секунды" : s.asleep ? "Сон до следующей секунды" : "Выполнение программы";
  $("s-rate").textContent = pace === "run" ? (rel > .97 ? "номинальная, как у микросхемы" : `${Math.round(rel * 100)} % от номинальной${rel < .9 && s.cyc > 60000 ? ": компьютеру не хватает производительности, ход замедлен, но верен" : ""}`) : pace === "slow" ? `${(+s.rate.toFixed(s.rate < 10 ? 2 : 0)).toLocaleString("ru-RU")} ${plural(+s.rate.toFixed(s.rate < 10 ? 2 : 0), "такт", "такта", "тактов")} в секунду` : "остановлена"; $("ratebar").style.width = Math.min(100, rel * 100) + "%";
  $("s-cyc").textContent = num(s.cyc) + (calm() || pace === "pause" ? `, четверть ${s.q + 1} из 4` : ""); $("s-op").textContent = s.asleep ? "—" : pace === "run" ? `${hex(s.ir, 2)} по адресу ${hex(s.addr, 3)}` : `${hex(s.ir, 2)}: ${OP(s.ir)}`; $("s-acc").textContent = s.acc;
  if (pace === "slow") slowText();
  if (k) { const box = $("check"); box.dataset.state = k.state; $("mend").hidden = k.state !== "bad"; $("mend").textContent = broken.size ? "Восстановить и перезапустить" : "Перезапустить"; $("chk").innerHTML = k.state === "wait" ? "Параллельно со схемой работает эталонная модель процессора. Сравнение начнётся после сброса." : k.state === "ok" ? `Расхождений нет, совпало команд: <b>${num(k.n)}</b>. В каждом такте сравниваются адрес и команда, кроме того — регистры, память, изображение, кнопки, звук и ход времени.` : `Расхождение с эталонной моделью на команде <b>${num(k.n)}</b>. ${cap1(k.bad.text.replace(/фигурка (\d+)$/, (_, i) => `фигурка «${figure(+i)}»`))}.${hurt ? "" : " Схема не изменялась, следовательно, обнаружена ошибка."}`; }
  s.ram.forEach((v, i) => { const c = row[i]; if (oldRam[i] !== v) { c.textContent = v.toString(16).toUpperCase(); c.classList.toggle("z", v === 0); if (oldRam.length) { c.classList.add("chg"); setTimeout(() => c.classList.remove("chg"), 350); } } }); oldRam = s.ram.slice(); if (!$("card").hidden) card();
}, 120);

// ------------------------------------------------------------------ buttons.  The program listens to the first red button until it is let go, so of the red ones only the last pressed counts here;
// how long a short tap lasts is measured by the thread of the chip (chip.js, keys)
const BTN = { time: [1, 1], gameb: [1, 2], gamea: [1, 4], alarm: [1, 8], rd: [0, 1], ru: [0, 2], ld: [0, 4], lu: [0, 8] }, held = [], shown = {}; let sent = "0,0";
function show(k) { const on = held.includes(k), e = document.querySelector(`[data-key=${k}]`); clearTimeout(shown[k]); if (on) e.classList.add("down"); else shown[k] = setTimeout(() => e.classList.remove("down"), 90); }
function press(k, on) {
  const i = held.indexOf(k); if (on === i >= 0) return; if (on) { held.push(k); if (sound === null) soundOn(true); } else held.splice(i, 1); show(k);
  const red = held.filter(q => !BTN[q][0]); let r3 = red.length ? BTN[red[red.length - 1]][1] : 0, r4 = 0; for (const q of held) if (BTN[q][0]) r4 |= BTN[q][1]; if (r3 + "," + r4 !== sent) { sent = r3 + "," + r4; W.postMessage({ t: "keys", r3, r4 }); }
}
for (const b of document.querySelectorAll("[data-key]")) { const k = b.dataset.key; b.addEventListener("pointerdown", e => { e.preventDefault(); try { b.setPointerCapture(e.pointerId); } catch (_) { } press(k, true); }); for (const t of ["pointerup", "pointercancel", "lostpointercapture"]) b.addEventListener(t, () => press(k, false)); b.addEventListener("contextmenu", e => e.preventDefault()); b.addEventListener("keydown", e => { if (e.code === "Enter" && !e.repeat) press(k, true); }); b.addEventListener("keyup", e => { if (e.code === "Enter") press(k, false); }); }

// ------------------------------------------------------------------ pace: how many times slower than the real chip; the slider goes from 2 to 65 536 times (one quarter of a cycle per second)
const slowX = () => Math.pow(2, 1 + 15 * (1000 - +$("slow").value) / 1000);
function slowText() {
  const x = slowX(), n = x < 20 ? +x.toFixed(x < 10 ? 1 : 0) : +x.toPrecision(2), g = eggs && eggs.gap.length ? eggs.gap.slice().sort((a, b) => a - b)[eggs.gap.length >> 1] : 0, left = g ? Math.max(0, g - (S.cyc - eggs.at)) * x / HZ : 0;
  $("slowv").innerHTML = `В <b>${n.toLocaleString("ru-RU")}</b> ${plural(n, "раз", "раза", "раз")} медленнее микросхемы: одна секунда занимает ${span(x)}. ` + (g ? (left > .3 ? `Следующий шаг на лотках примерно через <b>${span(left)}</b>.` : "Следующий шаг наступит сейчас.") : x > 300 ? "Для игры ход слишком медленный, но видно распространение сигналов по цепям." : "Кнопки действуют, все процессы замедлены."); for (const b of $("slowset").children) b.classList.toggle("on", Math.abs(Math.log2(x / +b.dataset.x)) < .06);
}
function setPace(p) { seeking = false; pace = p; for (const b of $("pace").children) b.classList.toggle("on", b.dataset.pace === p); $("slowbox").hidden = p !== "slow"; $("stepbox").hidden = p !== "pause"; if (p === "slow") slowText(); W.postMessage({ t: "mode", mode: p === "run" ? { kind: "run", rate: 1 } : p === "slow" ? { kind: "run", rate: 1 / slowX() } : { kind: "step" } }); if (p === "run") waves = []; card(); }
for (const b of $("pace").children) b.onclick = () => { seeking = false; setPace(b.dataset.pace); }; $("slow").oninput = () => setPace("slow"); for (const b of $("slowset").children) b.onclick = () => { $("slow").value = 1000 - 1000 * (Math.log2(+b.dataset.x) - 1) / 15; setPace("slow"); };
const stepBy = n => { if (pace !== "pause") setPace("pause"); W.postMessage({ t: "step", n }); }; $("step1").onclick = () => stepBy(1); $("step4").onclick = () => stepBy(4); $("seek").onclick = () => { seeking = true; W.postMessage({ t: "seek" }); };
document.addEventListener("visibilitychange", () => { if (document.hidden) W.postMessage({ t: "mode", mode: { kind: "step" } }); else setPace(pace); });          // a hidden page must not keep the processor busy: the chip stops and goes on from the same place
$("reset").onclick = restart; $("big").onclick = () => { const on = document.body.classList.toggle("big"); $("big").setAttribute("aria-pressed", on); $("big").textContent = on ? "Показать кристалл" : "Только игра"; if (!on) { resize(); clamp(); } scrollTo(0, 0); };
const KEYS = { KeyQ: "lu", KeyA: "ld", KeyP: "ru", KeyL: "rd", Numpad7: "lu", Numpad1: "ld", Numpad9: "ru", Numpad3: "rd", Digit1: "gamea", Digit2: "gameb", Digit3: "time", Digit4: "alarm" };
addEventListener("keydown", e => { if (e.ctrlKey || e.altKey || e.metaKey) return; const k = KEYS[e.code]; if (k) { e.preventDefault(); if (!e.repeat) press(k, true); } else if (e.target.closest && e.target.closest(e.code === "Space" ? "button, input, summary, a" : e.code === "ArrowRight" ? "input" : "x")) return; else if (e.code === "Space") { e.preventDefault(); if (!e.repeat) setPace(pace === "pause" ? "run" : "pause"); } else if (e.code === "ArrowRight") { e.preventDefault(); stepBy(1); } else if (e.code === "KeyR" && !e.repeat) restart(); });
addEventListener("click", e => { const b = e.target.closest && e.target.closest("button, summary"); if (b && e.detail) b.blur(); });
addEventListener("keyup", e => { const k = KEYS[e.code]; if (k) { e.preventDefault(); press(k, false); } }); addEventListener("blur", () => { while (held.length) press(held[0], false); });
for (const b of $("mode").children) b.onclick = () => setMode(+b.dataset.mode); for (const k of ["l-metal", "l-sil", "l-tr", "l-tag"]) $(k).onchange = () => { dirty = true; };

// ------------------------------------------------------------------ sound: the key of the piezo as the chip moves it (sound.js); on from the first button that is pressed, unless it was switched off
let snd = null, sound = null; try { if (localStorage.getItem("kb-sound") === "0") sound = false; const v = localStorage.getItem("kb-volume"); if (v) $("vol").value = v; } catch (_) { }
const loud = () => Math.pow(+$("vol").value / 100, 2) * .55;
async function soundOn(on) {
  sound = on; $("snd").textContent = on ? "Звук включён" : "Звук выключен"; $("snd").setAttribute("aria-pressed", on); try { localStorage.setItem("kb-sound", on ? "1" : "0"); } catch (_) { }
  if (on && !snd) { snd = soundOpen(port => W.postMessage({ t: "sound", port }, [port])); try { snd = await snd; } catch (_) { snd = null; $("snd").textContent = "Звук недоступен"; return; } } const s = await snd; if (!s) return; if (sound) await s.ac.resume(); s.vol.gain.setTargetAtTime(sound ? loud() : 0, s.ac.currentTime, .012);
}
$("snd").onclick = () => soundOn(!sound); for (const t of ["pointerup", "click", "keydown"]) addEventListener(t, () => { if (sound && snd && snd.ac && snd.ac.state !== "running") snd.ac.resume(); }, true); $("vol").oninput = async () => { try { localStorage.setItem("kb-volume", $("vol").value); } catch (_) { } if (!sound) soundOn(true); const s = await snd; if (s) s.vol.gain.setTargetAtTime(loud(), s.ac.currentTime, .012); };

$("proof").innerHTML = window.PROOF || "";
(function frame(t) { if (fly) { const k = Math.min(1, (performance.now() - fly.t) / 650), q = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2, L = (a, b) => a + (b - a) * q, s = Math.exp(L(Math.log(fly.a.s), Math.log(fly.b.s))), [w, h] = size(), c = v => [v.x + w * v.s / 2, v.y + h * v.s / 2], [ax, ay] = c(fly.a), [bx, by] = c(fly.b); view.s = s; view.x = L(ax, bx) - w * s / 2; view.y = L(ay, by) - h * s / 2; dirty = true; if (k >= 1) { fly = null; clamp(); } } if (dirty) { dirty = false; draw(); if (!document.body.classList.contains("big")) { placeTags(); placeMarks(); } } requestAnimationFrame(frame); })();
$("prog-file").onchange = e => { const f = e.target.files[0]; e.target.value = ""; if (f) openProgram(f); }; $("prog-open").onclick = () => $("prog-file").click(); $("prog-back").onclick = () => { kept.set("kb-rom", null); kept.set("kb-rom-name", null); run(WHOLE, PG); };
addEventListener("dragover", e => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; } }); addEventListener("drop", e => { const f = e.dataTransfer.files[0]; if (f) { e.preventDefault(); openProgram(f); } });
let first = WHOLE, about = PG; try { const a = kept.get("kb-rom"), v = a && new Uint8Array(b64(a)); if (v && v.length === 0x740) { first = withProgram(WHOLE, v); about = aboutFile(v, kept.get("kb-rom-name")); } } catch (_) { }
notesOf(about.notes || {}); $("prog-name").textContent = about.title || "программа"; $("prog-note").textContent = about.note || ""; $("prog-back").hidden = first === WHOLE; ownNote(first); launch(first); fromAddress(); if (document.hidden) W.postMessage({ t: "mode", mode: { kind: "step" } });
window.live = { get state() { return S; }, view, setPace, setMode, goSpot, dress, tiles, get mode() { return lay.mode; }, press, snap, mend, broken, get sound() { return snd; }, get glass() { return glass; }, openProgram, get head() { return CH; } };
})();
