/* lab.js : общая часть испытаний. Произвольная программа помещается в память программ схемы или подаётся извне в тестовом режиме.
   Эталонная модель процессора выполняет ту же программу. Все регистры сравниваются на каждой команде, память данных — каждые 50 тактов, регистры индикатора — каждые 20.

   bench(rom, options) -> Bench       выполнение программы из памяти схемы:  const b = await bench(rom); b.run(2000); b.bad === null
   Уровни пяти служебных площадок извне не задаются, если этого не делает само испытание: их устанавливает подтяжка внутри схемы. */
"use strict";
const fs = require("fs"), path = require("path"), WEB = path.join(__dirname, "..", "web"); globalThis.window = globalThis; (0, eval)(fs.readFileSync(path.join(WEB, "data", "netlist.js"), "utf8"));
const { Chip, b64, unpack, withProgram, programOf } = require(path.join(WEB, "chip.js")), { Model, Check, fold, lfsr, dis } = require(path.join(WEB, "ref.js")), WASM = fs.readFileSync(path.join(WEB, "core.wasm"));
const HEAD = globalThis.CHIP, D = unpack(HEAD), REG = HEAD.reg, PAD = REG.pad, SIZE = 0x740, RING = [0]; while (RING.length < 63) RING.push(lfsr(RING[RING.length - 1]));          // RING — места страницы в порядке счётчика команд
const KEYS = [...Array(65).keys()].map(i => (i / 13 | 0) << 4 | i % 13);                                                // 65 ячеек памяти данных: банк << 4 | строка

/* схема с другой программой в памяти программ; программа, записанная в файле схемы */
const headFor = rom => withProgram(HEAD, rom), programInside = () => programOf(HEAD);

/* вторая цепь каждого бита памяти: бит хранится как два противоположных уровня */
const NOT = REG.ram.map(l => l.map(q => { const rail = new Set([...D.vdd, ...D.vss]), c = new Map(); for (let t = 0; t < HEAD.nd; t++) if (D.gate[t] === q && (rail.has(D.a[t]) || rail.has(D.b[t]))) { const o = rail.has(D.a[t]) ? D.b[t] : D.a[t]; c.set(o, (c.get(o) || 0) + 1); } return [...c].sort((a, b) => b[1] - a[1])[0][0]; }));

/* новый экземпляр схемы. tie — цепи, уровень которых задаёт испытание (перечисляются до первого шага) */
async function chip(head, tie = {}) {
  const c = new Chip(); c.head = head; c.d = unpack(head); c.d.vss = Uint32Array.from([...c.d.vss, ...Object.keys(tie).map(Number)]); const m = await WebAssembly.instantiate(WASM, {}); c.x = (m.instance || m).exports; c.build();
  for (const w in tie) c.x.drive(+w, tie[w]); c.x.settle(200000); c.refresh(); c.first = c.val.slice(); return c;
}
/* уровни всех цепей сразу после сброса (8171 такт); сохраняются в lab/.reset.bin, чтобы не повторять сброс в каждом испытании */
let snap = null;
async function afterReset() {
  if (snap) return snap; const f = path.join(__dirname, ".reset.bin"), want = HEAD.n + 4, sum = require("crypto").createHash("sha1").update(HEAD.data).digest().readUInt32LE(0); try { const b = fs.readFileSync(f); if (b.length === want && b.readUInt32LE(HEAD.n) === sum) return snap = new Uint8Array(b.subarray(0, HEAD.n)); } catch (_) { }
  const c = await chip(headFor(new Uint8Array(SIZE))); c.power(); c.run(8000); c.refresh(); snap = c.val.slice(); const b = Buffer.alloc(want); b.set(snap); b.writeUInt32LE(sum, HEAD.n); fs.writeFileSync(f, b); return snap;
}
function putMemory(levels, digits) { REG.ram.forEach((l, i) => { const v = digits[KEYS.indexOf(REG.ramkey[i])]; l.forEach((n, b) => { levels[n] = v >> b & 1; levels[NOT[i][b]] = 1 - (v >> b & 1); }); }); }

class Bench extends Check {
  constructor(c, rom, o = {}) { super(c, rom); this.every = 1; this.o = o; this.t = 0; this.kNow = this.kWas = 0; this.pins = [3, 3]; this.log = []; this.places = new Set(); if (o.tie && o.tie[PAD.T] === 0) this.second = 512; }          // при подаче команд извне секунда короче в 32 раза
  model(m) { m.kval = () => this.kWas; m.al = () => this.pins[1] & 1; m.be = () => this.pins[1] >> 1; return m; }
  begin() { this.bytes = 0; const ok = super.begin(); if (ok) { this.t = this.bytes - this.r.seq.length; this.log = this.log.slice(-1); } return ok; }                 // t — число прочитанных байтов программы
  next() { const r = this.r, at = fold(r.pc), sk = r.skip, before = `A ${r.acc.toString(16)} B ${r.bm}.${r.bl.toString(16)} c${r.c} cb${r.cb} su${r.su().toString(16)}${r.rsub ? " sub" : ""}`; super.next(); this.bytes += r.seq.length; r.seq.forEach(a => this.places.add(a)); this.log.push(`${at.toString(16).padStart(3, "0")}: ${sk ? "(пропуск) " + dis(this.rom[at]) : dis(r.op, r.param)}   до выполнения: ${before}`); if (this.log.length > 400) this.log.shift(); }
  /* один машинный такт; K — уровни четырёх площадок K, pins = BA + 2 × B; обе величины — функции номера такта */
  step() {
    const x = this.c.x, io = this.c.io, o = this.o; if (this.state === "ok") { this.kWas = this.kNow; this.kNow = o.K ? o.K(this.t) : 0; this.t++; } for (let i = 0; i < 4; i++) x.drive(io[4 + i], this.kNow >> i & 1);
    if (o.pins) { this.pins.unshift(this.state === "ok" ? o.pins(this.t) : 0); this.pins.pop(); x.drive(PAD.BA, this.pins[0] & 1); x.drive(PAD.B, this.pins[0] >> 1); }
    if (o.feed) o.feed(this); else x.step_cycle(); return this.cycle(0, 0) || this.bad;
  }
  run(n) { for (let i = 0; i < n; i++) if (this.step()) return this.bad; return null; }
  /* сравнение индикатора с эталонной моделью: напряжение на каждом из 72 сегментов должно присутствовать почти всегда или почти никогда */
  picture() { const r = this.r, v = this.c.lcd(), bad = []; for (let i = 0; i < 72; i++) { const l = i < 36 ? r.o : r.ox, w = this.lit() ? l[(i % 36) >> 2] >> (i & 3) & 1 : 0; if (w ? v[i] < .9 : v[i] > .1) bad.push(`${i < 36 ? "H1" : "H2"}.o${(i % 36) >> 2}.${i & 3} ${v[i].toFixed(2)} вместо ${w}`); } return bad; }
}
/* options: ram — начальные значения 65 ячеек, K(такт), pins(такт), cold = true — полный сброс вместо сохранённых уровней после него, levels — начальные уровни при cold, tie — цепи, уровень которых задаёт испытание, feed — подача команд извне */
async function bench(rom, o = {}) {
  if (!o.feed) { rom = Uint8Array.from(rom); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; }                         // 64-е место страницы: в памяти схемы там всегда записано 80
  const tie = { ...o.tie }; if (o.pins) { tie[PAD.BA] = 0; tie[PAD.B] = 0; } const c = await chip(o.head || headFor(rom), tie);
  if (o.cold) { if (o.levels) c.first.set(o.levels(c.first)); c.power(); } else { const st = (await afterReset()).slice(); if (o.ram) putMemory(st, o.ram); for (const w in tie) st[w] = tie[w]; c.val.set(st); c.x.set_all(); c.x.phase(0); c.x.settle(200000); }
  return new Bench(c, rom, o);
}
const rng = seed => { let a = seed >>> 0; const f = () => { a = a + 0x6D2B79F5 >>> 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; const r = n => f() * n | 0; r.f = f; return r; };
/* короткая программа: байты с места 0 страницы 15, откуда начинается выполнение, в порядке счётчика команд */
function program(bytes, page = 15) { const rom = new Uint8Array(SIZE); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; bytes.forEach((v, i) => { rom[page << 6 | RING[i]] = v; }); return rom; }
module.exports = { HEAD, D, REG, PAD, SIZE, RING, KEYS, NOT, WASM, Chip, Model, Check, Bench, bench, chip, headFor, programInside, afterReset, putMemory, program, rng, fold, lfsr, dis, unpack };
