/* random-program.js : случайные программы для сравнения схемы с эталонной моделью. Программа составляется по мере её выполнения эталонной моделью: для каждого незаполненного места памяти, на которое приходит модель,
   случайно выбирается команда, а переходы направляются на незаполненные места. Поэтому один проход примерно из двух тысяч команд охватывает почти всю память программ, а состояние регистров перед командами различно.
   make(seed) -> { rom, ram (начальные значения 65 ячеек), K(такт), pins(такт), cycles, places, sleeps } */
"use strict";
const { Model, fold, lfsr, RING, KEYS, SIZE, rng } = require("./lab.js");
// обычные команды: [вес, первый код, количество кодов подряд, признак обращения к памяти данных]
const OPS = [[1, 0x00, 1, 0], [2, 0x01, 1, 0], [2, 0x02, 1, 0], [1, 0x03, 1, 0], [4, 0x04, 4, 1], [2, 0x08, 1, 1], [5, 0x09, 1, 1], [2, 0x0a, 1, 0], [3, 0x0b, 1, 0], [4, 0x0c, 4, 1], [5, 0x10, 4, 1], [5, 0x14, 4, 1], [5, 0x18, 4, 1], [5, 0x1c, 4, 1], [7, 0x20, 16, 0], [7, 0x30, 16, 0], [5, 0x40, 16, 0],
  [1.5, 0x50, 1, 0], [1.5, 0x51, 1, 0], [2, 0x52, 1, 0], [3, 0x53, 1, 1], [4, 0x54, 4, 1], [1, 0x58, 1, 0], [1, 0x59, 1, 0], [2, 0x5a, 1, 0], [2, 0x5b, 1, 0], [1, 0x5c, 1, 0], [3, 0x5d, 1, 0], [6, 0x5f, 1, 0], [1, 0x5e, 1, 0], [1, 0x60, 1, 0], [2, 0x61, 1, 0], [2, 0x62, 1, 0], [2, 0x63, 1, 0], [2, 0x64, 1, 0], [.3, 0x65, 1, 0],
  [2, 0x66, 1, 0], [2, 0x67, 1, 0], [1, 0x68, 1, 0], [1, 0x69, 1, 0], [2, 0x6a, 1, 0], [2, 0x6b, 1, 0], [2, 0x6c, 1, 0], [2, 0x6d, 1, 0], [2, 0x70, 16, 0]], TOTAL = OPS.reduce((a, o) => a + o[0], 0);
const STATE = ["op", "prevOp", "param", "acc", "bl", "bm", "c", "cb", "mx", "cn", "skip", "halt", "rsub", "bp", "r", "gamma", "pc", "stack"];
function make(seed, o = {}) {
  const r = rng(seed), rom = new Uint8Array(SIZE), def = new Uint8Array(SIZE), m = new Model(rom), kr = rng(seed ^ 0x5a5a), pr = rng(seed ^ 0x3c3c), KT = new Uint8Array(256), PT = Uint8Array.from({ length: 256 }, () => pr(4)); { let v = 0; for (let i = 0; i < 256; i++) { if (kr(3) === 0) v = kr(16); KT[i] = v; } }
  let cyc = 0, kNow = 0, covered = 0, undone = 0, idle = 0, deepest = 0, stuck = 0, home = -1; m.kval = () => kNow; m.al = () => PT[(cyc - 1 & 0xffff) >> 2 & 255] & 1; m.be = () => PT[(cyc - 1 & 0xffff) >> 2 & 255] >> 1; m.gamma = 0;
  for (let p = 0; p < 29; p++) { def[p << 6 | 63] = 1; rom[p << 6 | 63] = 0x80; } const ram = KEYS.map(() => r(16)); KEYS.forEach((k, i) => { m.ram[k] = ram[i]; });
  const next = a => (a & ~63) | lfsr(a & 63), taken = a => def[a] || (m.rsub && a === home);                                  // home — место возврата из подпрограммы, другим командам оно недоступно
  const run = (a, lim = 63) => { let n = 0; while (n < lim && !taken(a)) { n++; a = next(a); } return n; };
  const best = (pg, low) => { let b = -1, bn = 0; pg = fold(pg << 6) >> 6; const N = low ? 16 : 63, s = r(N); for (let k = 0; k < N && bn < 16; k++) { const q = (s + k) % N, a = pg << 6 | (low ? q : RING[q]), n = run(a, 16); if (n > bn) { bn = n; b = a; } } return [b & 63, bn]; };
  let force = [0x00, 0x66, 0x68, 0x5f, 0x00, 0x00]; const log = [];
  const jump = pc => {                                          // переход, вызов или возврат на место, за которым есть незаполненный участок; результат — байт для pc или -1
    const n1 = next(pc), n2 = next(n1), one = !taken(n1), two = one && !taken(n2), L = [], pg = pc >> 6; def[pc] = 1;
    const keep = (l, f) => { l.forEach(a => { def[a]++; }); const v = f(); l.forEach(a => { def[a]--; }); return v; };                  // эти места занимает сам переход
    if (m.rsub) { const [a, n] = best(pg); if (n > 3) L.push([n / 3, [0x80 | a]]); const q = r(4), [b, k] = best(pg & ~3 | q, true); if (k > 3) L.push([k / 3, [0xc0 | q << 4 | b]]); L.push([9, [r(3) ? 0x6e : 0x6f]]); }
    else {
      const here = m.cb << 4 | m.su(), [a, n] = best(here), ssr = (m.op & 0xf0) === 0x70; if (n > 3) L.push([n / 2, [0x80 | a]]); const st = fold(m.stack & 0x7ff); if (!taken(st) && run(st) > 4) L.push([12, [r(2) ? 0x6e : 0x6f]]);          // возврат без вызова
      if (one && run(n1) > 4) { const [c, k] = keep([n1], () => best(ssr ? here : 16)); if (k > 4) L.push([8, [0xc0 | c]]); }                 // для вызова требуется место возврата
      if (one) for (let z = 0; z < 3; z++) { const s = r(16), [c, k] = keep([n1], () => best(m.cb << 4 | s)); if (k > 4) L.push([k / 3, [0x70 | s, 0x80 | c]]); if (two && run(n2) > 4) { const [c, k] = keep([n1, n2], () => best(m.cb << 4 | s)); if (k > 4) L.push([4, [0x70 | s, 0xc0 | c]]); } }
      if (two) { const s = r(16), [c, k] = keep([n1, n2], () => best((m.cb ^ 1) << 4 | s)); if (k > 4) L.push([k / 3, [0x6d, 0x70 | s, 0x80 | c]]); }
    }
    if (!L.length) return -1; let t = r.f() * L.reduce((q, l) => q + l[0], 0), l; for (l of L) if ((t -= l[0]) < 0) break; force = l[1].slice(1); return l[1][0];
  };
  const draw = pc => {                                          // обычная команда, допустимая на этом месте
    const left = run(pc, 8); for (;;) { let w = r.f() * TOTAL, q; for (q of OPS) if ((w -= q[0]) < 0) break; if (q[3] && m.bl > 12 && !o.deep) continue; const v = q[1] + r(q[2]); if ((v === 0x5e || v === 0x5f || v === 0x58) && left < 7) continue; if (v === 0x5e) force = [0x04, 0x20 | r(16)]; else if (v === 0x5f) { let p; do p = r(128); while (p === 0x5e || (p & 15) > 12 && !o.deep); force = [p]; } else if (v === 0x58) force = [0x00]; return v; }
  };
  const take = () => ({ v: STATE.map(k => m[k]), ram: m.ram.slice(), o: m.o.slice(), ox: m.ox.slice(), cyc, covered, force, home, put: [] }), back = q => { for (const a of q.put) def[a] = 0; STATE.forEach((k, i) => { m[k] = q.v[i]; }); m.ram.set(q.ram); m.o.set(q.o); m.ox.set(q.ox); ({ cyc, covered, force, home } = q); };
  while (covered < 1827 - (o.leave || 60)) {
    const pc = fold(m.pc); let fresh = 0;
    if (!def[pc]) {
      const q = take(); log.push(q); let v; const room = run(pc, 8); force = force.slice();
      if (force.length) v = force.shift(); else if (m.skip) v = [0x00, 0x30 | r(16), 0x20 | r(16), 0x80 | r(64), 0xc0 | r(64), 0x6e, 0x70 | r(16), 0x01, 0x0a, 0x5f, 0x5e][r(11)]; else { v = -1; if (room <= 5 || r(12) === 0) v = jump(pc); if (v < 0) v = draw(pc); }
      rom[pc] = v; def[pc] = 1; q.put.push(pc); fresh = 1; covered++; if ((v === 0x5e || v === 0x5f) && !m.skip) { const z = next(pc); if (!def[z]) { rom[z] = force.length ? force.shift() : 0x04; def[z] = 1; q.put.push(z); covered++; } }
    } else force = [];
    kNow = KT[(cyc - 1 & 0xffff) >> 3 & 255]; m.seq = []; const sub = m.rsub; m.step(); cyc += m.seq.length; if (m.rsub && !sub) home = fold(m.stack & 0x7ff); if (m.op === 0x5e) { m.halt = false; m.acc = 0; } if (m.op === 0x58) m.skip = r(2) === 1;          // состояние делителя и признак секунды заранее неизвестны, поэтому следующая команда от них не зависит
    if (fresh) { idle = 0; if (covered > deepest) { deepest = covered; stuck = 0; } }
    else if (++idle > 4) { idle = 0; if (++undone > (o.undo || 1500)) break; let n = 2 + r(8 + (++stuck >> 2)), q; while (n-- > 0 && log.length > 8) { q = log.pop(); for (const a of q.put) def[a] = 0; } if (q) back(q); }          // модель вернулась на заполненные места: несколько шагов отменяются и выбираются заново
  }
  // проход заканчивается сном: изображение неподвижно, и его можно сравнить. Если для двух байтов команды нет места, несколько шагов отменяются
  let sleeps = false; for (let z = 0; z < 200 && log.length > 8; z++) { const pc = fold(m.pc), n = next(pc); if (!def[pc] && !taken(n) && !def[n] && !m.skip && !force.length) { rom[pc] = 0x5e; rom[n] = 0; def[pc] = def[n] = 1; sleeps = true; break; } back(log.pop()); }
  for (let a = 0; a < SIZE; a++) if (!def[a]) rom[a] = [0x00, 0x20 | r(16), 0x30 | r(16), 0x80 | r(64)][r(4)];
  return { seed, rom, ram, cycles: cyc, places: covered, sleeps, K: t => sleeps && t >= cyc ? 0 : KT[t >> 3 & 255], pins: t => PT[t - 1 >> 2 & 255] };
}
module.exports = { make };
