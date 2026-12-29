/* lab.js : the chip on the laboratory bench.  Any program can be put into the masks of its program memory, or fed in from outside through the factory test mode;
   a software model carries out the same program, and every register is compared at every command, the memory every 50 cycles, the display registers every 20.

   bench(rom, options) -> Bench       run a program from the chip's own memory:  const b = await bench(rom); b.run(2000); b.bad === null
   The levels of the five service pads are not tied to anything unless a test does it: the chip pulls them itself. */
"use strict";
const fs = require("fs"), path = require("path"), WEB = path.join(__dirname, "..", "web"); globalThis.window = globalThis; (0, eval)(fs.readFileSync(path.join(WEB, "data", "netlist.js"), "utf8"));
const { Chip, b64, unpack, withProgram, programOf } = require(path.join(WEB, "chip.js")), { Model, Check, fold, lfsr, dis } = require(path.join(WEB, "ref.js")), WASM = fs.readFileSync(path.join(WEB, "core.wasm"));
const HEAD = globalThis.CHIP, D = unpack(HEAD), REG = HEAD.reg, PAD = REG.pad, SIZE = 0x740, RING = [0]; while (RING.length < 63) RING.push(lfsr(RING[RING.length - 1]));          // RING = the places of a page in the order of the step counter
const KEYS = [...Array(65).keys()].map(i => (i / 13 | 0) << 4 | i % 13);                                                // the 65 digits of the data memory: bank << 4 | row

/* the chip with another program in its masks, and the program that stands in the masks of the netlist file */
const headFor = rom => withProgram(HEAD, rom), programInside = () => programOf(HEAD);

/* the opposite side of every memory cell: a bit is stored as two levels */
const NOT = REG.ram.map(l => l.map(q => { const rail = new Set([...D.vdd, ...D.vss]), c = new Map(); for (let t = 0; t < HEAD.nd; t++) if (D.gate[t] === q && (rail.has(D.a[t]) || rail.has(D.b[t]))) { const o = rail.has(D.a[t]) ? D.b[t] : D.a[t]; c.set(o, (c.get(o) || 0) + 1); } return [...c].sort((a, b) => b[1] - a[1])[0][0]; }));

/* a fresh chip.  tie = wires that the test drives itself later on (they have to be named before the first step), start = levels of all wires at power-on */
async function chip(head, tie = {}) {
  const c = new Chip(); c.head = head; c.d = unpack(head); c.d.vss = Uint32Array.from([...c.d.vss, ...Object.keys(tie).map(Number)]); const m = await WebAssembly.instantiate(WASM, {}); c.x = (m.instance || m).exports; c.build();
  for (const w in tie) c.x.drive(+w, tie[w]); c.x.settle(200000); c.refresh(); c.first = c.val.slice(); return c;
}
/* the levels of all wires right after the 8171 cycles of the reset, so that the tests need not wait for it every time (kept in lab/.reset.bin) */
let snap = null;
async function afterReset() {
  if (snap) return snap; const f = path.join(__dirname, ".reset.bin"), want = HEAD.n + 4, sum = require("crypto").createHash("sha1").update(HEAD.data).digest().readUInt32LE(0); try { const b = fs.readFileSync(f); if (b.length === want && b.readUInt32LE(HEAD.n) === sum) return snap = new Uint8Array(b.subarray(0, HEAD.n)); } catch (_) { }
  const c = await chip(headFor(new Uint8Array(SIZE))); c.power(); c.run(8000); c.refresh(); snap = c.val.slice(); const b = Buffer.alloc(want); b.set(snap); b.writeUInt32LE(sum, HEAD.n); fs.writeFileSync(f, b); return snap;
}
function putMemory(levels, digits) { REG.ram.forEach((l, i) => { const v = digits[KEYS.indexOf(REG.ramkey[i])]; l.forEach((n, b) => { levels[n] = v >> b & 1; levels[NOT[i][b]] = 1 - (v >> b & 1); }); }); }

class Bench extends Check {
  constructor(c, rom, o = {}) { super(c, rom); this.every = 1; this.o = o; this.t = 0; this.kNow = this.kWas = 0; this.pins = [3, 3]; this.log = []; this.places = new Set(); if (o.tie && o.tie[PAD.T] === 0) this.second = 512; }          // with commands from outside the second is 32 times shorter
  model(m) { m.kval = () => this.kWas; m.al = () => this.pins[1] & 1; m.be = () => this.pins[1] >> 1; return m; }
  begin() { this.bytes = 0; const ok = super.begin(); if (ok) { this.t = this.bytes - this.r.seq.length; this.log = this.log.slice(-1); } return ok; }                 // t = how many bytes the program has gone through
  next() { const r = this.r, at = fold(r.pc), sk = r.skip, before = `A ${r.acc.toString(16)} B ${r.bm}.${r.bl.toString(16)} c${r.c} cb${r.cb} su${r.su().toString(16)}${r.rsub ? " sub" : ""}`; super.next(); this.bytes += r.seq.length; r.seq.forEach(a => this.places.add(a)); this.log.push(`${at.toString(16).padStart(3, "0")}: ${sk ? "(skipped) " + dis(this.rom[at]) : dis(r.op, r.param)}   before: ${before}`); if (this.log.length > 400) this.log.shift(); }
  /* one machine cycle; K = the four K pads, pins = BA + 2 x B; both as functions of the cycle number */
  step() {
    const x = this.c.x, io = this.c.io, o = this.o; if (this.state === "ok") { this.kWas = this.kNow; this.kNow = o.K ? o.K(this.t) : 0; this.t++; } for (let i = 0; i < 4; i++) x.drive(io[4 + i], this.kNow >> i & 1);
    if (o.pins) { this.pins.unshift(this.state === "ok" ? o.pins(this.t) : 0); this.pins.pop(); x.drive(PAD.BA, this.pins[0] & 1); x.drive(PAD.B, this.pins[0] >> 1); }
    if (o.feed) o.feed(this); else x.step_cycle(); return this.cycle(0, 0) || this.bad;
  }
  run(n) { for (let i = 0; i < n; i++) if (this.step()) return this.bad; return null; }
  /* what the glass shows against the model: 72 figures, each must have voltage nearly always or nearly never */
  picture() { const r = this.r, v = this.c.lcd(), bad = []; for (let i = 0; i < 72; i++) { const l = i < 36 ? r.o : r.ox, w = this.lit() ? l[(i % 36) >> 2] >> (i & 3) & 1 : 0; if (w ? v[i] < .9 : v[i] > .1) bad.push(`${i < 36 ? "H1" : "H2"}.o${(i % 36) >> 2}.${i & 3} ${v[i].toFixed(2)} instead of ${w}`); } return bad; }
}
/* options: ram = 65 digits at the start, K(cycle), pins(cycle), cold = true: with the whole reset instead of the kept levels after it, tie, feed */
async function bench(rom, o = {}) {
  if (!o.feed) { rom = Uint8Array.from(rom); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; }                         // the 64th place of a page: the masks always hold 80 there
  const tie = { ...o.tie }; if (o.pins) { tie[PAD.BA] = 0; tie[PAD.B] = 0; } const c = await chip(o.head || headFor(rom), tie);
  if (o.cold) { if (o.levels) c.first.set(o.levels(c.first)); c.power(); } else { const st = (await afterReset()).slice(); if (o.ram) putMemory(st, o.ram); for (const w in tie) st[w] = tie[w]; c.val.set(st); c.x.set_all(); c.x.phase(0); c.x.settle(200000); }
  return new Bench(c, rom, o);
}
const rng = seed => { let a = seed >>> 0; const f = () => { a = a + 0x6D2B79F5 >>> 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; const r = n => f() * n | 0; r.f = f; return r; };
/* a short program: bytes from place 0 of page 15 (where the chip starts), in the order of the step counter */
function program(bytes, page = 15) { const rom = new Uint8Array(SIZE); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; bytes.forEach((v, i) => { rom[page << 6 | RING[i]] = v; }); return rom; }
module.exports = { HEAD, D, REG, PAD, SIZE, RING, KEYS, NOT, WASM, Chip, Model, Check, Bench, bench, chip, headFor, programInside, afterReset, putMemory, program, rng, fold, lfsr, dis, unpack };
