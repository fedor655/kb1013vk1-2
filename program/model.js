/* model.js : быстрая модель КБ1013ВК1-2.  Процессор описан так, как его показывает схема кристалла (как Model в web/ref.js, дополнительно учтено действие байта IDIV при пропуске);
   вокруг него — делитель секунды, сон, кнопки, пищалка и стекло.  Схема кристалла не используется, требуется только Node.
   Команды процессора: translated from MAME's sm510 core (sm510base, sm510op, sm500op, sm5a), copyright hap, BSD-3-Clause, see LICENSES/BSD-3-Clause.txt.
     const m = new Machine(rom); m.keys(r3, r4); m.run(16384); m.lit("H1.o1.1")
   Команды модели сверяет с моделью проекта (web/ref.js) test_model.js.  Ход модели — делитель, сон, пробуждение, чтение кнопок — сверяет с транзисторами chip.js: одни и те же
   нажатия должны дать одинаковые картинки и переключения пищалки в одни и те же такты. */
"use strict";
const DIGITS = [14, 0, 12, 8, 2, 10, 14, 2, 14, 10, 0, 0, 2, 10, 2, 2, 11, 9, 7, 15, 13, 14, 14, 11, 15, 15, 4, 0, 13, 14, 4, 0];
const NEXT = new Uint16Array(2048), FOLD = new Uint16Array(2048);
for (let a = 0; a < 2048; a++) { const l = a & 63; NEXT[a] = (a & ~63) | ((l >> 1 ^ l) & 1 ? 0 : 0x20) | (l >> 1 & 0x1f); FOLD[a] = a < 0x700 ? a : 0x700 | l; }
const HZ = 16384;

class Core {
  constructor(rom) { this.rom = rom; this.ram = new Uint8Array(128); this.o = new Uint8Array(9); this.ox = new Uint8Array(9); this.rows = [0, 0, 0]; this.pins = 3; this.reset(); }
  reset() { this.op = this.prevOp = this.param = this.acc = this.bl = this.bm = this.c = this.cb = this.mx = this.cn = 0; this.skip = this.halt = this.rsub = false; this.bp = 1; this.r = 0; this.gamma = 0; this.pc = this.stack = 0x3c0; this.o.fill(0); this.ox.fill(0); this.bad = null; this.wrote = 0; }
  /* кнопки: строка R3 (красные) выбрана, когда бит 2 регистра R равен 0, строка R4 (серые) — когда бит 3 равен 0 */
  kval() { const r = this.r; let v = 0; if (!(r & 2)) v |= this.rows[0]; if (!(r & 4)) v |= this.rows[1]; if (!(r & 8)) v |= this.rows[2]; return v; }
  dta() { return 0; }
  cell() { const a = (this.bm << 4 | this.bl) & 127; if (this.bl > 12 && !this.bad) this.bad = `обращение к строке ${this.bl.toString(16).toUpperCase()} памяти, которой на кристалле нет`; return a >= 0x50 ? 0x40 | (a & 15) : a; }
  put(a, v) { if (this.bl <= 12) this.ram[a] = v; }
  digit() { return this.cn ? DIGITS[16 | this.acc] : DIGITS[this.acc] | this.mx; }
  push(v) { const x = this.ox; x[0] = x[1]; x[1] = x[2]; x[2] = x[3]; x[3] = x[4]; x[4] = x[5]; x[5] = x[6]; x[6] = x[7]; x[7] = x[8]; x[8] = v; this.wrote = 1; }
  jump(pu, pm, pl) { this.pc = (pu << 10 | pm << 6 | pl) & 0x7ff; }
  /* выполнить одну команду; результат — число тактов */
  step() {
    const rom = this.rom, a0 = FOLD[this.pc], o = rom[a0]; this.prevOp = this.op; this.at = a0; this.pc = NEXT[this.pc];
    if (this.skip) { this.skip = false; this.op = 0; this.skipped = o; if (o === 0x65) this.idiv(); return 1; }          // пропускается один байт, даже если команда занимает два; IDIV сбрасывает делитель и при пропуске
    this.op = o; this.skipped = -1;
    switch (o >> 4) {
      case 2: if ((this.prevOp & 0xf0) !== 0x20) this.acc = o & 15; return 1;
      case 3: { const v = this.acc + (o & 15); this.skip = (o & 15) !== 10 && v > 15; this.acc = v & 15; return 1; }
      case 4: this.bm = o & 3; this.bl = (o >> 2 & 3) | (o & 12 ? 8 : 0); return 1;
      case 7: this.stack = (this.stack & 0x400) | (o & 15) << 6 | (this.pc & 63); return 1;
      case 8: case 9: case 10: case 11: if (this.rsub) this.pc = (this.pc & ~63) | (o & 63); else this.jump(this.cb, this.stack >> 6 & 15, o & 63); return 1;
      case 12: case 13: case 14: case 15:
        if (this.rsub) { this.pc = (this.pc & ~0xff) | (o << 2 & 0xc0) | (o & 15); return 1; }
        { const su = this.stack >> 6 & 15; this.rsub = true; this.stack = this.pc; if ((this.prevOp & 0xf0) === 0x70) this.jump(this.cb, su, o & 63); else this.jump(1, 0, o & 63); return 1; }
    }
    switch (o) {
      case 0x00: return 1;
      case 0x01: this.r = this.acc; return 1;
      case 0x02: this.bm |= 4; return 1;
      case 0x03: this.bp = this.acc & 9; return 1;
      case 0x04: case 0x05: case 0x06: case 0x07: { const a = this.cell(); this.put(a, this.ram[a] & ~(1 << (o & 3))); return 1; }
      case 0x08: this.acc = (this.acc + this.ram[this.cell()]) & 15; return 1;
      case 0x09: { const v = this.acc + this.ram[this.cell()] + this.c; this.c = v >> 4; this.skip = this.c === 1; this.acc = v & 15; return 1; }
      case 0x0a: this.acc ^= 15; return 1;
      case 0x0b: { const t = this.acc; this.acc = this.bl; this.bl = t; return 1; }
      case 0x0c: case 0x0d: case 0x0e: case 0x0f: { const a = this.cell(); this.put(a, this.ram[a] | 1 << (o & 3)); return 1; }
      case 0x10: case 0x11: case 0x12: case 0x13: case 0x14: case 0x15: case 0x16: case 0x17: case 0x1c: case 0x1d: case 0x1e: case 0x1f: {
        const a = this.cell(), t = this.ram[a]; this.put(a, this.acc); this.acc = t; this.bm ^= o & 3;
        if (o >= 0x1c) { this.bl = (this.bl - 1) & 15; this.skip = this.bl === 15; } else if (o >= 0x14) { this.bl = (this.bl + 1) & 15; this.skip = this.bl === 8; } return 1; }
      case 0x18: case 0x19: case 0x1a: case 0x1b: this.acc = this.ram[this.cell()]; this.bm ^= o & 3; return 1;
      case 0x50: case 0x51: this.skip = (this.pins >> (o & 1) & 1) === 1; return 1;            // выводы, которые читают TAL и TB, в игрушке не подключены; внутренняя подтяжка держит на них единицу
      case 0x52: this.skip = !this.c; return 1;
      case 0x53: this.skip = this.acc === this.ram[this.cell()]; return 1;
      case 0x54: case 0x55: case 0x56: case 0x57: this.skip = (this.ram[this.cell()] >> (o & 3) & 1) === 1; return 1;
      case 0x58: this.skip = !this.gamma; this.gamma = 0; return 1;
      case 0x59: this.o[8] = this.ox[8]; this.o[7] = this.ox[7]; this.wrote = 1; return 1;
      case 0x5a: this.skip = this.acc === 0; return 1;
      case 0x5b: this.skip = this.acc === this.bl; return 1;
      case 0x5c: this.o.set(this.ox); this.wrote = 1; return 1;
      case 0x5d: this.push(this.digit()); return 1;
      case 0x5e: { const p = this.param = rom[FOLD[this.pc]] & 7; if (rom[FOLD[this.pc]] === 0x65) this.idiv(); this.pc = NEXT[this.pc]; if (p & 4) this.acc = this.dta(); else if (p === 0) this.halt = true; return 2; }
      case 0x5f: { const p = this.param = rom[FOLD[this.pc]]; this.pc = NEXT[this.pc]; this.bl = p & 15; this.bm = p >> 4 & 7; if (p === 0x65) this.idiv(); return 2; }          // байт 65 действует как IDIV, даже если это вторая половина LBL
      case 0x60: this.cn ^= 1; return 1;
      case 0x61: this.ox[7] = this.ox[8]; this.ox[8] = this.digit(); this.wrote = 1; return 1;
      case 0x62: this.push(this.acc & 7); return 1;
      case 0x63: this.push(this.acc | 8); return 1;
      case 0x64: this.bl = (this.bl + 1) & 15; this.skip = this.bl === 8; return 1;
      case 0x65: this.idiv(); return 1;
      case 0x66: this.c = 0; return 1;
      case 0x67: this.c = 1; return 1;
      case 0x68: this.mx = 0; this.acc = 0; return 1;
      case 0x69: this.mx = this.cn ? 0 : 1; return 1;
      case 0x6a: this.acc = this.kval(); return 1;
      case 0x6b: this.bm &= 3; return 1;
      case 0x6c: this.bl = (this.bl - 1) & 15; this.skip = this.bl === 15; return 1;
      case 0x6d: this.cb ^= 1; return 1;
      case 0x6e: this.pc = this.stack & 0x7ff; this.rsub = false; return 1;
      case 0x6f: this.pc = this.stack & 0x7ff; this.rsub = false; this.skip = true; return 1;
    }
    if (!this.bad) this.bad = `неизвестная команда ${o.toString(16)}`; return 1;
  }
  idiv() { }
  /* после сна программа начинается со страницы 0; накопитель равен F, остальные регистры обнулены; память, экран, R, BP, CN и m' сохраняются */
  wake() { this.halt = false; this.pc = this.stack = 0; this.acc = 15; this.bl = this.bm = this.c = this.cb = 0; this.skip = this.rsub = false; this.op = this.prevOp = 0; }
}

/* процессор с делителем, кнопками и пищалкой.  Время измеряется в тактах: 16384 в секунду.  Такты совпадают с тактами кристалла:
   - программа начинается, когда делитель показывает 8161;
   - нажатие кнопки и конец секунды становятся видны процессору через такт; пробуждение занимает ещё два такта;
   - DTA занимает два такта и читает делитель во втором;
   - IDIV обнуляет девять старших ступеней делителя до того, как к нему прибавится такт самой команды */
class Machine extends Core {
  constructor(rom, opt = {}) { super(rom); this.t = 0; this.div = opt.div === undefined ? 8161 : opt.div; this.seenAt = this.keyAt = 0; this.was3 = this.was4 = 0; this.nap = 0; this.buzz = opt.mute ? null : []; this.level = 0; this.onFrame = null; this.dirtyAt = -1; this.quiet = opt.quiet || 64; if (opt.ram) this.ram.set(opt.ram); this.dbg = opt.dbg || null; this.trouble = []; this.jumpAt = -1; }
  /* цикл задержки «CALL w; DECB; TR» проходится за один шаг модели: результат тот же, расчёт в несколько раз быстрее.  at — начало цикла, bl — счётчик на входе, len — тактов в одном повторении */
  shortcut(at, bl, len) { this.jumpAt = at; this.jumpBl = bl; this.jumpLen = len * (bl + 1); }
  /* состояние кнопок изменилось в такт at; команда из двух тактов может кончиться на такт позже, чем задано в run, поэтому для точного повторения такт указывается */
  keys(r3, r4 = 0, at = this.t) { if (this.t >= this.keyAt) { this.was3 = this.rows[1]; this.was4 = this.rows[2]; } this.keyAt = at + 1; this.rows[1] = r3 & 15; this.rows[2] = r4 & 15; }
  kval() { return this.t >= this.keyAt ? super.kval() : (this.r & 4 ? 0 : this.was3) | (this.r & 8 ? 0 : this.was4); }
  dta() { return (this.div + 1 & HZ - 1) >> 10; }                                            // четыре старшие ступени делителя: шаг 1/16 секунды
  idiv() { this.cut = 1; }
  pass(n) { this.t += n; const d = this.div + n; if (d >= HZ) { this.gamma = 1; this.div = d - HZ; this.seenAt = this.t - this.div + 1; } else this.div = d; }
  /* одна команда; во сне — переход к ближайшему событию (не дальше end) */
  tick(end) {
    if (this.halt) {
      if (this.gamma && this.t >= this.seenAt || this.kval()) { this.wake(); this.pass(2); return; }
      const n = this.gamma || this.t < this.keyAt ? 1 : Math.max(1, Math.min(HZ - this.div, end - this.t)); this.nap += n; this.pass(n); return;
    }
    if (this.pc === this.jumpAt && this.bl === this.jumpBl && !this.skip && !this.rsub) { const back = NEXT[this.pc]; this.stack = back; this.pc = NEXT[NEXT[back]]; this.bl = 15; this.op = 0; this.prevOp = 0x6c; this.pass(this.jumpLen); return; }
    const r = this.r, late = this.t < this.seenAt; if (late) this.gamma = 0; const n = this.dbg ? this.careful() : this.step(); if (late) this.gamma = 1; this.pass(n);
    if (this.cut) { this.cut = 0; const was = this.div + HZ - 1 & HZ - 1; this.div = (was & 31) + 1; if (was >> 13) { this.gamma = 1; this.seenAt = this.t; } }
    if ((r ^ this.r) & 1) { this.level = this.r & 1; if (this.buzz) this.buzz.push(this.t); }
    if (this.wrote) { this.wrote = 0; this.dirtyAt = this.t; }
  }
  /* картинка считается установившейся, если регистры экрана не менялись quiet тактов; тогда вызывается onFrame */
  run(n) { const end = this.t + n; while (this.t < end) { this.tick(this.halt && this.dirtyAt >= 0 ? Math.min(end, this.dirtyAt + this.quiet) : end); if (this.dirtyAt >= 0 && this.t - this.dirtyAt >= this.quiet) { this.shownAt = this.dirtyAt; this.dirtyAt = -1; if (this.onFrame) this.onFrame(this); } } }
  bit(i) { return (this.bp & 9) === 1 ? (i < 36 ? this.o[i >> 2] : this.ox[(i - 36) >> 2]) >> (i & 3) & 1 : 0; }
  lit(name) { return this.bit(index(name)); }
  /* то же с проверкой пометок в тексте программы: @ячейка, КОМАНДА! и пропуск команды из двух байт */
  careful() {
    const a = FOLD[this.pc], c = this.dbg.get(a), sk = this.skip, tell = s => { if (this.trouble.length < 20) this.trouble.push(`такт ${this.t}, место ${a >> 6}.${(a & 63).toString(16).toUpperCase()}: ${s}`); };
    if (!c) { if (!this.dbg.tail.has(a)) tell("переход на место, где нет команды"); } else {
      if (sk && c.len > 1) tell(`пропущен первый байт команды ${c.name} (строка ${c.line + 1})`);
      if (!sk && c.watch) { const b = this.bm > 3 ? 0x40 | this.bl : this.bm << 4 | this.bl; if (!c.watch.includes(b)) tell(`B = ${this.bm}.${this.bl.toString(16)}, а по тексту (строка ${c.line + 1}) должна быть ячейка ${c.at}`); }
    }
    const n = this.step(); if (c && c.sure && this.skip) tell(`строка ${c.line + 1}: ${c.name}! выполняет пропуск`); if (this.bad) { tell(this.bad); this.bad = null; } return n;
  }
}
const index = name => { const m = /^H([12])\.o([0-8])\.([0-3])$/.exec(name); if (!m) throw new Error("неизвестная фигурка: " + name); return (m[1] - 1) * 36 + m[2] * 4 + +m[3]; };

module.exports = { Core, Machine, index, HZ, DIGITS };
