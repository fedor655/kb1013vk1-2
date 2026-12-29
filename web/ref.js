/* ref.js : a software model of the processor that behaves exactly as this die does, and the live check: the model carries out the same program on the same buttons,
   one machine cycle after another, and is compared with what the transistors show.
   refLib() -> { Model, Check, fold, lfsr, dis }      k = new Check(chip, rom);  after every machine cycle: k.cycle(r3, r4)  -> null or what differs

   Translated from MAME's sm510 core (sm510base, sm510op, sm500op, sm5a), copyright hap, BSD-3-Clause, see BSD-3-Clause.txt beside this file.
   Where the die turned out to do something else, the die is right (docs/instructions.md):
   - a skipped command of two bytes: only its first byte is skipped, the second is carried out as a command of its own
   - SSR n writes the page AND the place of the next command into the return register
   - CN (which digit table is used) is a flag of its own; ATBP takes bit 0 (picture on) and bit 3 (common electrodes rest, dark glass) of the accumulator
   - SMF while CN is 1 clears its flag; of the second byte of 5E only three bits count
   - after sleep: accumulator F; B, carry, CB, return register, subroutine flag, skip are 0 */
function refLib() {
  "use strict";
  const DIGITS = [14, 0, 12, 8, 2, 10, 14, 2, 14, 10, 0, 0, 2, 10, 2, 2, 11, 9, 7, 15, 13, 14, 14, 11, 15, 15, 4, 0, 13, 14, 4, 0], fold = q => q < 0x700 ? q : 0x700 | (q & 63), lfsr = pl => ((pl >> 1 ^ pl) & 1 ? 0 : 0x20) | (pl >> 1 & 0x1f);
  const NAMES = { 0: "SKIP", 1: "ATR", 2: "SBM", 3: "ATBP", 8: "ADD", 9: "ADDC", 0xa: "COMA", 0xb: "EXBLA", 0x50: "TAL", 0x51: "TB", 0x52: "TC", 0x53: "TAM", 0x58: "TIS", 0x59: "PTW", 0x5a: "TA0", 0x5b: "TABL", 0x5c: "TW", 0x5d: "DTW", 0x60: "COMCN", 0x61: "PDTW", 0x62: "WR", 0x63: "WS", 0x64: "INCB", 0x65: "IDIV", 0x66: "RC", 0x67: "SC", 0x68: "RMF", 0x69: "SMF", 0x6a: "KTA", 0x6b: "RBM", 0x6c: "DECB", 0x6d: "COMCB", 0x6e: "RTN", 0x6f: "RTNS" }, FOUR = { 4: "RM", 0xc: "SM", 0x10: "EXC", 0x14: "EXCI", 0x18: "LDA", 0x1c: "EXCD", 0x54: "TM" }, WIDE = { 2: "LAX", 3: "ADX", 4: "LB", 7: "SSR" };
  const hx = (v, n) => v.toString(16).toUpperCase().padStart(n || 1, "0");
  function dis(o, p) { if (o >= 0xc0) return "TRS " + hx(o & 63, 2); if (o >= 0x80) return "TR " + hx(o & 63, 2); if (o === 0x5f) return "LBL " + hx(p || 0, 2); if (o === 0x5e) return p & 4 ? "DTA" : (p & 7) === 0 ? "CEND" : "5E " + hx(p || 0, 2); if (WIDE[o >> 4]) return WIDE[o >> 4] + " " + hx(o & 15); if (FOUR[o & 0xfc]) return FOUR[o & 0xfc] + " " + (o & 3); return NAMES[o] || "?? " + hx(o, 2); }

  class Model {
    constructor(rom) { this.rom = rom; this.ram = new Uint8Array(128); this.o = new Uint8Array(9); this.ox = new Uint8Array(9); this.rows = [0, 0, 0]; this.seq = []; this.reset(); }
    reset() { this.op = this.prevOp = this.param = this.acc = this.bl = this.bm = this.c = this.cb = this.mx = this.cn = 0; this.skip = this.halt = this.rsub = this.unk = false; this.o.fill(0); this.ox.fill(0); this.bp = 1; this.r = 0; this.gamma = 1; this.pc = this.stack = 0x3c0; }
    /* what the K pads carry: the buttons hang in rows on R2, R3, R4 (a row is selected while its bit of R is 0) */
    kval() { const m = ~this.r >> 1; let v = 0; for (let i = 0; i < 3; i++) if (m >> i & 1) v |= this.rows[i]; return v & 15; }
    /* the pads BA and B: nothing is connected to them in the handheld, the chip pulls them up by itself */
    al() { return 1; }
    be() { return 1; }
    fetch() { const a = fold(this.pc & 0x7ff); this.seq.push(a); this.pc = (this.pc & ~63) | lfsr(this.pc & 63); return this.rom[a]; }
    at() { const a = (this.bm << 4 | this.bl) & 127; return a >= 0x50 ? 0x40 | (a & 15) : a; }
    get() { if (this.bl > 12) { this.unk = true; return 0; } return this.ram[this.at()]; }              // there are no rows D, E, F: what is read there is the charge left on the lines, only the chip knows it
    put(v) { if (this.bl <= 12) this.ram[this.at()] = v & 15; }
    branch(pu, pm, pl) { this.pc = (pu << 10 | (pm << 6 & 0x3c0) | (pl & 63)) & 0x7ff; }
    su() { return this.stack >> 6 & 15; }
    digit() { return DIGITS[(this.cn ? 16 : 0) | this.acc] | (this.cn ? 0 : this.mx); }
    shift() { for (let i = 0; i < 8; i++) this.ox[i] = this.ox[i + 1]; }
    exc() { const a = this.acc; this.acc = this.get(); this.put(a); this.bm ^= this.op & 3; }
    inc() { this.bl = (this.bl + 1) & 15; this.skip = this.bl === 8; }
    dec() { this.bl = (this.bl - 1) & 15; this.skip = this.bl === 15; }
    back(skip) { this.pc = this.stack & 0x7ff; this.rsub = false; this.skip = skip; }
    /* after sleep the registers are empty; memory, picture, R, BP, CN and the flag of the digits stay */
    wake() { this.halt = false; this.acc = 15; this.bl = this.bm = this.c = this.cb = this.stack = this.op = 0; this.skip = this.rsub = false; this.branch(0, 0, 0); }
    step() {
      this.prevOp = this.op; if (this.skip) { this.fetch(); this.skip = false; this.op = 0; return; }
      this.op = this.fetch(); if (this.op === 0x5e || this.op === 0x5f) this.param = this.fetch(); this.execute();
    }
    execute() {
      const o = this.op, h = o & 0xf0, q = o & 0xfc;
      if (h === 0x20) { if ((this.prevOp & 0xf0) !== 0x20) this.acc = o & 15; }                          // of several LAX in a row only the first counts
      else if (h === 0x30) { this.acc += o & 15; this.skip = (o & 15) !== 10 && this.acc > 15; this.acc &= 15; }
      else if (h === 0x40) { this.bm = o & 3; this.bl = (o >> 2 & 3) | (o & 12 ? 8 : 0); }
      else if (h === 0x70) this.stack = (this.stack & 0x400) | (o & 15) << 6 | (this.pc & 63);
      else if (o >= 0xc0) { if (!this.rsub) { this.rsub = true; const su = this.su(); this.stack = this.pc; this.branch(1, 0, o & 63); if ((this.prevOp & 0xf0) === 0x70) this.branch(this.cb, su, this.pc & 63); } else this.pc = (this.pc & ~0xff) | (o << 2 & 0xc0) | (o & 15); }
      else if (o >= 0x80) { this.pc = (this.pc & ~63) | (o & 63); if (!this.rsub) this.branch(this.cb, this.su(), this.pc & 63); }
      else if (q === 0x04) this.put(this.get() & ~(1 << (o & 3)));
      else if (q === 0x0c) this.put(this.get() | 1 << (o & 3));
      else if (q === 0x10) this.exc(); else if (q === 0x14) { this.exc(); this.inc(); } else if (q === 0x18) { this.acc = this.get(); this.bm ^= o & 3; } else if (q === 0x1c) { this.exc(); this.dec(); }
      else if (q === 0x54) this.skip = (this.get() >> (o & 3) & 1) === 1;
      else switch (o) {
        case 0x01: this.r = this.acc; break; case 0x02: this.bm |= 4; break; case 0x03: this.bp = this.acc & 9; break; case 0x08: this.acc = (this.acc + this.get()) & 15; break;
        case 0x09: this.acc += this.get() + this.c; this.c = this.acc >> 4 & 1; this.skip = this.c === 1; this.acc &= 15; break; case 0x0a: this.acc ^= 15; break; case 0x0b: { const t = this.acc; this.acc = this.bl; this.bl = t; break; }
        case 0x50: this.skip = !!this.al(); break; case 0x51: this.skip = !!this.be(); break; case 0x52: this.skip = !this.c; break; case 0x53: this.skip = this.acc === this.get(); break; case 0x58: this.skip = !this.gamma; this.gamma = 0; break;
        case 0x59: this.o[8] = this.ox[8]; this.o[7] = this.ox[7]; break; case 0x5a: this.skip = this.acc === 0; break; case 0x5b: this.skip = this.acc === this.bl; break; case 0x5c: this.o.set(this.ox); break; case 0x5d: this.shift(); this.ox[8] = this.digit(); break;
        case 0x5f: this.bl = this.param & 15; this.bm = this.param >> 4 & 7; break; case 0x5e: if ((this.param & 7) === 0) this.halt = true; break;          // 5E 04 (DTA) reads the divider: the time is the chip's own, see Check
        case 0x60: this.cn ^= 1; break; case 0x61: this.ox[7] = this.ox[8]; this.ox[8] = this.digit(); break; case 0x62: this.shift(); this.ox[8] = this.acc & 7; break; case 0x63: this.shift(); this.ox[8] = this.acc | 8; break;
        case 0x64: this.inc(); break; case 0x65: break; case 0x66: this.c = 0; break; case 0x67: this.c = 1; break; case 0x68: this.mx = 0; this.acc = 0; break; case 0x69: this.mx = this.cn ? 0 : 1; break; case 0x6a: this.acc = this.kval(); break; case 0x6b: this.bm &= 3; break;
        case 0x6c: this.dec(); break; case 0x6d: this.cb ^= 1; break; case 0x6e: this.back(false); break; case 0x6f: this.back(true); break;
      }
    }
  }

  /* The chip works first, then the model carries out the same command.  In a machine cycle the chip shows the address of the next byte and the byte that it has just fetched;
     what that command does is seen in the registers one cycle later. */
  class Check {
    constructor(c, rom) {
      this.c = c; this.rom = rom; const x = c.x, r = c.head.reg, io = c.io, z = c.d.vss[0], p = new Uint32Array(x.memory.buffer, x.probe_nets(), 37); p.fill(z); p.set([...r.dv, r.gm, ...r.pl, ...r.pg, ...r.ir, ...r.acc, r.skp, r.cry, io[13], io[14], io[12], io[2], io[3]]);
      this.out = new Uint32Array(x.memory.buffer, x.probe_out(), 5); this.state = "wait"; this.bad = null; this.n = this.cyc = this.mem = this.disp = this.woke = this.still = this.regs = 0; this.pic = ""; this.H = Array.from({ length: 6 }, () => new Uint8Array(19)); this.hi = 0; this.every = 64;          // all registers at every 64th command
      this.second = 16384; this.fallAt = -1; this.cut = -99; this.secs = 0;          // a second must last 16384 cycles, unless the byte 65 (IDIV) has gone through the chip meanwhile
    }
    look() { if (this.out.buffer !== this.c.x.memory.buffer) this.out = new Uint32Array(this.c.x.memory.buffer, this.c.x.probe_out(), 5); const v = this.out[4], g = v >> 6 & 31; this.addr = fold(((g >> 4 ^ 1) << 10) | (g & 15) << 6 | (~v & 63)); this.ir = v >> 11 & 255; this.acc = ~v >> 19 & 15; this.skp = v >> 23 & 1; this.cry = v >> 24 & 1; this.asleep = (v >> 25 & 3) === 3; this.pads = v >> 27 & 7; this.top = this.out[3] & 15; }
    /* a register of the chip: the list of its wires, lowest bit first; -n = the wire carries the opposite level */
    read(k) { const l = this.c.head.reg.sys[k], x = this.c.x; let v = 0; for (let i = 0; i < l.length; i++) v |= (l[i] < 0 ? 1 - x.get(-l[i]) : x.get(l[i])) << i; return v; }
    /* waits for the end of the reset, then puts the model exactly where the chip is */
    begin() {
      const c = this.c, x = c.x, g = c.head.reg; if (x.get(g.rst) === 0) return false; this.look();
      const r = this.r = this.model(new Model(this.rom)); let k = 0, at; do { at = r.pc; r.skip = r.rsub = false; this.next(); while (this.exp.length > 1) this.exp.shift(); if (++k > 14) return false; } while (this.exp[0][0] !== this.addr || this.exp[0][1] !== this.ir);
      const op = r.prevOp; for (const n of ["bl", "bm", "cb", "mx", "cn", "r"]) r[n] = this.read(n); r.rsub = !!this.read("rsub"); r.bp = this.read("bp") | this.read("bp3") << 3; r.stack = this.read("sl") | this.read("su") << 6 | this.read("b10") << 10; r.gamma = 1 - x.get(g.gm); r.acc = this.acc; r.c = this.cry; r.skip = this.skp === 1 && this.rom[fold(at)] >> 1 !== 0x2f; r.halt = false; r.o.fill(0); r.ox.fill(0);
      for (let i = 0; i < 36; i++) { r.ox[i >> 2] |= x.get(g.wp[i]) << (i & 3); r.o[i >> 2] |= x.get(g.w[i]) << (i & 3); } r.ram.fill(0); g.ram.forEach((l, i) => { let v = 0; l.forEach((n, b) => { v |= x.get(n) << b; }); r.ram[g.ramkey[i]] = v; });
      r.pc = at; r.op = op; this.next(); while (this.exp.length > 1) this.exp.shift(); this.exp = [];                                    // the registers of the chip stand before the command that it has just fetched: the model carries that one out once more
      this.was = this.top; this.tf = -99; this.fell = this.slept = this.dta = this.dtaWait = this.ask = false; this.seen = 0; this.rowsNow = [0, 0]; this.p1 = this.pads & 1; this.p2 = r.r & 1; this.f1 = this.f2 = this.fq = this.sounds = 0; this.fallAt = -1; if (r.op === 0x5e && r.param & 4) { this.dtaWait = true; this.seen = 65535; } this.state = "ok"; return true;
    }
    model(m) { return m; }
    next() { const r = this.r; r.seq = []; r.step(); const a = r.seq; this.exp = a.map((q, i) => [i + 1 < a.length ? a[i + 1] : fold(r.pc), this.rom[q]]); }
    fail(kind, text) { this.state = "bad"; this.bad = { kind, text, cyc: this.cyc, n: this.n, addr: this.addr, ir: this.ir }; return this.bad; }
    /* after every machine cycle; r3, r4 = the buttons that were held during it */
    cycle(r3, r4) {
      if (this.state !== "ok") { if (this.state === "wait") this.begin(); return null; }
      const r = this.r; r.rows[1] = this.rowsNow[0]; r.rows[2] = this.rowsNow[1]; this.rowsNow[0] = r3; this.rowsNow[1] = r4; const was = this.top; this.look(); const o = this.out; this.cyc++; let dv = 0; for (let q = 0; q < 4; q++) dv |= 1 << (o[q] & 15);
      if (this.ir === 0x65) { this.cut = this.cyc; this.fallAt = -1; }
      if (was >> 3 && !(this.top >> 3)) {                                                                  // the last stage of the divider falls: a second is over
        this.tf = this.cyc; this.fell = true; const d = this.cyc - this.fallAt, from = this.fallAt; this.fallAt = this.cyc - this.cut > 5 ? this.cyc : -1;
        if (from >= 0 && this.fallAt >= 0) { this.secs++; if (d !== this.second) return this.fail("время", `секунда длилась ${d} тактов, а должна ${this.second}`); }
      }
      const res = this.compare(r, dv, 1 - (o[1] >> 4 & 1)); if (res) return res;
      // the piezo: over every sound the chip must flip it exactly as many times as the model
      const p = this.pads & 1, m = r.r & 1; if (p !== this.p1) { this.p1 = p; this.f1++; this.fq = this.cyc; } if (m !== this.p2) { this.p2 = m; this.f2++; this.fq = this.cyc; } if ((this.f1 || this.f2) && this.cyc - this.fq > 60) { if (this.f1 !== this.f2) return this.fail("звук", `переключений вывода звука в схеме: ${this.f1}, в модели: ${this.f2}`); this.sounds++; this.f1 = this.f2 = 0; }
      const h = this.H[this.hi = (this.hi + 1) % 6]; h.set(r.ox); h.set(r.o, 9); h[18] = r.r; if (this.cyc > 12 && this.cyc % 20 === 0) return this.glass(); return null;
    }
    compare(r, dv, gq) {
      if (this.asleep) { this.slept = true; this.exp = []; if (!r.halt) return this.fail("сон", "схема уснула, а модель нет"); if (this.fell) { r.gamma = 1; this.fell = false; } return null; }
      if (r.halt && !this.exp.length) { if (!this.slept) return this.fail("сон", "модель уснула, а схема нет"); this.slept = false; if (!r.gamma && !r.kval()) return this.fail("сон", "схема проснулась без причины"); this.woke++; r.wake(); return this.addr === fold(r.pc) ? null : this.fail("адрес", "схема проснулась не на том месте программы"); }
      if (!this.exp.length) {
        if (this.dtaWait) { this.dtaWait = false; if (!(this.seen >> this.acc & 1)) return this.fail("накопитель", "делитель времени прочитан неверно"); r.acc = this.acc; }
        if (r.unk) { r.unk = false; r.acc = this.acc; r.skip = this.skp === 1; r.c = this.cry; }
        if ((this.skp === 1) !== r.skip) return this.fail("пропуск", "схема " + (this.skp ? "пропускает" : "выполняет") + " следующую команду, модель наоборот"); if (this.cry !== r.c) return this.fail("перенос", `перенос в схеме ${this.cry}, в модели ${r.c}`); if (this.acc !== r.acc) return this.fail("накопитель", `накопитель в схеме ${this.acc}, в модели ${r.acc}`);
        const all = this.n % this.every === 0, back = r.stack; if (all) { const bad = this.registers(r); if (bad) return bad; }
        if (this.ask) { this.ask = false; r.gamma = gq; }                                                  // TIS came in the very cycle in which the second ended: the new second wins over the clearing
        if (this.rom[fold(r.pc)] === 0x58 && !r.skip && this.cyc - this.tf <= 5) { r.gamma = gq; this.fell = this.fell && !r.gamma; this.ask = true; }          // the second ended a few cycles ago: ask the chip
        this.next(); this.dta = r.op === 0x5e && !!(r.param & 4); this.seen = 0; this.n++;
        if (all) { const v = this.read("sl") | this.read("b10") << 10; if (v !== (back & 0x43f) && v !== (r.stack & 0x43f)) return this.fail("регистр", `место возврата: в схеме ${hx(v, 3)}, в модели ${hx(back & 0x43f, 3)}`); }          // SSR and TRS write it already while they are being fetched
      }
      if (this.dta) { this.seen |= dv; this.dtaWait = true; } if (this.fell && this.cyc - this.tf >= 2) { r.gamma = 1; this.fell = false; }
      const [a, b] = this.exp.shift(); if (a !== this.addr) return this.fail("адрес", `схема пошла на адрес ${hx(this.addr, 3)}, модель на ${hx(a, 3)}`); if (b !== this.ir) return this.fail("команда", `в регистре команды ${hx(this.ir, 2)}, по модели ${hx(b, 2)}`);
      if (this.cyc % 50 === 0 && !this.exp.length) { this.mem++; const c = this.c, x = c.x, l = c.head.reg.ram, k = c.head.reg.ramkey; for (let i = 0; i < l.length; i++) { let v = 0; for (let j = 0; j < 4; j++) v |= x.get(l[i][j]) << j; if (v !== r.ram[k[i]]) return this.fail("память", `ячейка памяти ${k[i] >> 4}.${hx(k[i] & 15)}: в схеме ${v}, в модели ${r.ram[k[i]]}`); } }
      return null;
    }
    /* all registers of the processor: chip and model */
    registers(r) {
      const v = { bl: r.bl, bm: r.bm, cb: r.cb, rsub: +r.rsub, bp: r.bp & 1, bp3: r.bp >> 3 & 1, mx: r.mx, cn: r.cn, r: r.r, su: r.su() }; this.regs++;
      for (const k in v) { const q = this.read(k); if (q !== v[k]) return this.fail("регистр", `регистр ${k.toUpperCase()}: в схеме ${hx(q)}, в модели ${hx(v[k])}`); } return null;
    }
    glass() {                                                 // the registers of the screen and the pads of the buttons and the piezo; the model may be up to two commands ahead
      const x = this.c.x, g = this.c.head.reg, W = (l, off, what) => { const v = new Uint8Array(9); for (let i = 0; i < 36; i++) v[i >> 2] |= x.get(l[i]) << (i & 3); return this.H.some(h => v.every((q, i) => q === h[off + i])) ? null : this.fail("экран", what); }; this.disp++;
      this.moved();
      return W(g.wp, 0, "регистр индикатора W′ не совпадает с моделью") || W(g.w, 9, "регистр индикатора W не совпадает с моделью") || (this.H.some(h => ((this.pads & 1) | (this.pads << 1 & 12 ^ 12)) === (h[18] & 13)) ? null : this.fail("выводы", "выводы кнопок и звука не совпадают с моделью"));
    }
    lit() { return (this.r.bp & 9) === 1; }
    moved() { const p = this.lit() ? this.r.o.join() + "/" + this.r.ox.join() : "dark"; if (p !== this.pic) { this.pic = p; this.still = this.cyc; } }          // since when the picture of the model stands still
    /* what the glass shows (0..255 for each of the 72 figures), once the picture of the model has not changed for a fifth of a second */
    picture(shade) {
      if (this.state !== "ok" || this.cyc < 6000) return null; this.moved(); if (this.cyc - this.still < 3400) return null; const r = this.r, lit = this.lit(); this.pics = (this.pics || 0) + 1;
      for (let i = 0; i < 72; i++) { const l = i < 36 ? r.o : r.ox, w = lit ? l[(i % 36) >> 2] >> (i & 3) & 1 : 0; if (w ? shade[i] < 200 : shade[i] > 55) return this.fail("картинка", (w ? "на табло не видна" : "на табло лишняя") + " фигурка " + i); } return null;
    }
  }
  return { Model, Check, fold, lfsr, dis };
}
if (typeof module !== "undefined") module.exports = Object.assign(refLib(), { refLib });
