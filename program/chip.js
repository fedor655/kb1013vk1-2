#!/usr/bin/env node
/* chip.js : «Лови кристалл» на транзисторах.  Байты программы кладутся в маски памяти, кристалл включается, как от батарейки (все провода — со случайными уровнями),
   рядом такт в такт идёт программная модель; бот играет, глядя на электроды стекла.
     node chip.js games [сколько] [первое зерно]     игры от включения до конца игры и обратно на часы
     node chip.js rare                               редкие места: полдень, 100, 200, 500 и 1000 очков, кот, две кнопки сразу
     node chip.js                                    и то и другое
   На каждой команде сравниваются все регистры, каждые 50 тактов — вся память, каждые 20 — регистры экрана, ещё картинка на стекле и число качаний пищалки.
   Нужна схема кристалла: где её искать, написано в where.js. */
"use strict";
const fs = require("fs"), path = require("path"), { assemble, report } = require("./asm.js"), { read, view, wrong } = require("./glass.js"), { Player, Judge, rng } = require("./player.js"), { harness } = require("./where.js"), HZ = 16384;
const A = assemble(fs.readFileSync(path.join(__dirname, "lovi.asm"), "utf8")); if (!A.ok) { console.log(report(A, "lovi.asm")); process.exit(1); }

/* ------------------------------------------------------------------------------------------------ кристалл в корпусе */
class Toy {
  static async on(h, seed) {
    const t = new Toy(), r = rng(seed * 7919 + 3); t.h = h; t.c = await h.chip(A.rom); const st = t.c.first.slice(); for (let i = 0; i < st.length; i++) st[i] = r() < .5 ? 0 : 1; t.c.first = st; t.c.power(); t.c.lcd();
    t.k = h.check(t.c, A.rom); t.t = 0; t.r3 = t.r4 = 0; t.lp = new Float32Array(72); t.shade = new Uint8Array(72); t.set = ""; t.same = 0; t.bad = null; t.frame = null; t.nap = 0; t.done = t.shared || new Set(); t.passed = new Set(); const next = t.k.next; t.k.next = function () { const m = this.r, sk = m && m.skip; next.call(this); if (this.state === "ok" && this.r.seq.length) { (sk ? t.passed : t.done).add(this.r.seq[0]); if (!sk && this.r.op === 0x65) t.zero(); } }; t.fall = -1; t.idiv = -9; t.seconds = 0; t.checked = 0; return t;
  }
  keys(r3, r4 = 0) { this.r3 = r3; this.r4 = r4; }
  /* время.  Сверка с моделью берёт секунду у самого кристалла, поэтому за делителем надо следить отдельно: если программа его не трогала, каждая секунда — ровно 16384 такта */
  zero() { this.idiv = this.k.cyc; this.seconds = 0; }
  second() { const f = this.k.tf, d = f - this.fall; if (this.fall >= 0 && this.idiv < this.fall - 5) { this.checked++; if (d !== HZ) this.bad = { kind: "время", text: `секунда длилась ${d} тактов вместо ${HZ}: что-то сбросило делитель`, cyc: this.k.cyc, n: this.k.n, addr: this.k.addr }; } if (this.idiv < f - 5) this.seconds++; this.fall = f; }
  /* стекло: доля времени, когда на фигурке есть напряжение, и инерция жидких кристаллов — как на странице «Живой кристалл» */
  glass() {
    const v = this.c.lcd(), q = 1 - Math.exp(-256 / 900); let s = "", clear = true; for (let i = 0; i < 72; i++) { this.lp[i] += (v[i] - this.lp[i]) * q; const z = Math.max(0, Math.min(1, (this.lp[i] - .3) / .4)); this.shade[i] = Math.round(255 * z * z * (3 - 2 * z)); s += this.lp[i] > .5 ? 1 : 0; if (this.lp[i] > .34 && this.lp[i] < .66) clear = false; }          // пока хоть одна фигурка ни там ни сям, картинка ещё меняется
    if (this.k.picture && this.k.state === "ok") { const w = this.k.picture(this.shade); if (w) this.bad = w; } if (clear && s !== this.set) { this.set = s; if (this.frame) this.frame(this.look(), this.t); }
  }
  look() { return read(i => +this.set[i]); }
  run(n) { for (let i = 0; i < n && !this.bad; i++) { this.c.x.rows(this.r3, this.r4); this.c.x.step_cycle(); this.t++; if (this.k.asleep) this.nap++; const w = this.k.cycle(this.r3, this.r4); if (w) this.bad = w; else if (this.k.state === "ok" && this.k.tf > 0 && this.k.tf !== this.fall) this.second(); if (this.t % 256 === 0) this.glass(); } return !this.bad; }
  tap(r3, r4, s = .1) { this.keys(r3, r4); this.run(s * HZ | 0); this.keys(0, 0); this.run(HZ * .1 | 0); }
  /* переписать ячейки памяти в кристалле и в модели; только пока программа крутится в задержке или чип спит */
  poke(o) {
    const g = this.h.head.reg, d = this.h.d || (this.h.d = this.h.unpack({ ...this.h.head })), rail = new Set([...d.vdd, ...d.vss]), lo = A.labels.w9 >> 6; for (let i = 0; i < 9000 && !(this.k.asleep || this.k.addr >> 6 === lo && this.k.ir === 0 && !this.k.exp.length); i++) if (!this.run(1)) return; this.c.refresh(); const val = this.c.val;
    for (const name in o) { const a = A.cells[name], key = a >= 0x50 ? 0x40 | a & 15 : a, v = o[name]; g.ram[g.ramkey.indexOf(key)].forEach((n, b) => { const cnt = new Map(); for (let t = 0; t < this.h.head.nd; t++) if (d.gate[t] === n && (rail.has(d.a[t]) || rail.has(d.b[t]))) { const w = rail.has(d.a[t]) ? d.b[t] : d.a[t]; cnt.set(w, (cnt.get(w) || 0) + 1); } const inv = [...cnt].sort((x, y) => y[1] - x[1])[0][0]; val[n] = v >> b & 1; val[inv] = 1 - (v >> b & 1); }); this.k.r.ram[key] = v; }
    this.c.x.set_all(); this.c.x.phase(0); this.c.x.settle(200000);
  }
}
const total = { wrong: 0, secs: 0, cyc: 0, cmd: 0, mem: 0, disp: 0, pics: 0, sounds: 0, woke: 0, regs: 0, bad: 0, nap: 0, ms: 0 }, DONE = new Set(), PASSED = new Set();
function finish(toy, name, t0, extra) {
  const k = toy.k, r = typeof k.regs === "number" ? k.regs : k.regn || 0; total.cyc += toy.t; total.cmd += k.n; total.mem += k.mem; total.disp += k.disp; total.pics += k.pics || 0; total.sounds += k.sounds || 0; total.woke += k.woke; total.secs += toy.checked; total.regs += r; total.nap += toy.nap; total.ms += Date.now() - t0; toy.done.forEach(a => DONE.add(a)); toy.passed.forEach(a => PASSED.add(a));
  if (toy.bad || k.state !== "ok") { total.bad++; const b = toy.bad || k.bad || {}; console.log(`  РАСХОЖДЕНИЕ ${name}: ${b.kind}: ${b.text} (такт ${b.cyc}, команда ${b.n}, место ${(b.addr || 0).toString(16)})`); if (k.log) console.log(k.log.slice(-12).join("\n")); }
  else console.log(`  ${name}: ${toy.t} тактов, ${k.n} команд, расхождений 0; ${extra}`);
}

/* ------------------------------------------------------------------------------------------------ честная игра: от включения до конца игры и обратно на часы */
async function honest(h, seed) {
  const t0 = Date.now(), toy = await Toy.on(h, seed), J = new Judge(true), w = seed % 3 === 2 ? "B" : "A", first = []; toy.frame = g => { if (g.count && toy.k.state === "ok") first.push(g); }; toy.run(8171 + HZ * 2.6 + seed * 1237 | 0); const lamp = first[0] && first[0].count === 72, clock = first[1] && first[1].hour === 12 && first[1].min === 0;
  const P = new Player(seed, { delay: .06, slip: .02 }); toy.frame = (g, t) => { J.frame(g, t); P.look(g, t); }; J.frame(toy.look(), toy.t); toy.keys(0, w === "B" ? 2 : 4); toy.run(1300); toy.keys(0, 0); const start = toy.t;
  while (!J.over && !toy.bad && toy.t - start < 90 * HZ) { if (toy.t - start > 9 * HZ) { P.slip = .95; P.delay = .5 * HZ; } toy.keys(P.act(toy.t)); toy.run(64); }          // первые 9 секунд играет хорошо, потом устаёт
  toy.keys(0, 0); toy.run(HZ * 2.2 | 0); const last = toy.look(), over = J.over; toy.tap(0, 1); toy.run(HZ * 1.3 | 0); const after = toy.look(), m = toy.k.r.ram, c = A.cells, onChip = (m[c.min1] * 10 + m[c.min0]) * 60 + m[c.sec1] * 10 + m[c.sec0];
  const ok = lamp && clock && over && !J.bad.length && !after.word && after.hour === 12 && onChip === toy.seconds; if (!ok && !toy.bad) { total.wrong++; console.log("  ПРАВИЛА НАРУШЕНЫ:", J.bad[0] || JSON.stringify({ lamp, clock, over, after: after.text, onChip, seconds: toy.seconds })); }
  finish(toy, `зерно ${seed}, игра ${w === "A" ? "А" : "Б"}`, t0, `поймано ${J.stat.caught}, промахов ${J.stat.missed}, счёт на стекле ${last.text.trim()}, судья ${J.bad.length ? "против" : "доволен"}, снова часы ${after.hour}:${String(after.min).padStart(2, "0")}, насчитано ${onChip} с из ${toy.seconds}; уснул и проснулся ${toy.k.woke} раз`); return !toy.bad;
}

/* ------------------------------------------------------------------------------------------------ редкие места.  До них играть часами, поэтому счёт и время переписаны прямо в ячейках кристалла */
async function rare(h) {
  const t0 = Date.now(), toy = await Toy.on(h, 77), note = [], see = (ok, s) => { note.push(s); if (!ok && !toy.bad) { total.wrong++; console.log("  НЕ ТАК:", s); } }, hm = g => `${g.hour}:${String(g.min).padStart(2, "0")}${g.pm ? " вечера" : " утра"}`, sec = s => toy.run(s * HZ | 0), press = (r3, r4, s = .08) => { toy.keys(r3, r4); sec(s); toy.keys(0, 0); }; toy.run(8171 + HZ * 1.7 | 0);
  // часы
  for (const [set, want] of [[{ hour: 11, pm: 0, min1: 5, min0: 9 }, "12:00 вечера"], [{ hour: 11, pm: 15, min1: 5, min0: 9 }, "12:00 утра"], [{ hour: 9, min1: 5, min0: 9 }, "10:00 утра"], [{ hour: 3, min1: 0, min0: 5 }, "3:06 утра"], [{ hour: 3, min1: 1, min0: 9 }, "3:20 утра"]]) { toy.poke({ sec0: 9, sec1: 5, ...set }); sec(1.6); see(hm(toy.look()) === want, `${set.hour}:${set.min1}${set.min0} -> ${hm(toy.look())}`); }
  toy.tap(8, 0); toy.keys(2, 0); sec(.8); toy.keys(0, 0); sec(.2); const g = toy.look(); see(g.hour === 4 && g.min > 21 && g.min < 26, "кнопками " + hm(g)); toy.poke({ min0: 9, min1: 5 }); toy.tap(2, 0); see(toy.look().min === 0 && toy.look().hour === 4, "минута с 59 на 0 часы не трогает"); toy.poke({ hour: 11, pm: 0 }); toy.tap(8, 0); see(hm(toy.look()) === "12:00 вечера", "часы с 11 утра на " + hm(toy.look()));
  press(2, 0, .04); sec(.01); press(2, 0, .04); sec(.3); see(toy.look().min === 1, "дребезг кнопки — одно нажатие"); toy.keys(2, 0); sec(.08); toy.keys(0, 0); for (const l of ["idle", "pa1"]) for (let i = 0; i < 1500 && toy.k.addr !== A.labels[l]; i++) toy.run(1); toy.run(100); toy.keys(2, 0); sec(.05); toy.keys(0, 0); sec(.3); see(toy.look().min === 2, "дребезг при отпускании — тоже одно"); toy.tap(1, 0); toy.tap(0, 1); toy.tap(0, 8); see(toy.look().count === 72, "«будильник» — все фигурки"); sec(1.2);
  // очки
  let P = null, last = null; const start = w => { press(0, w); sec(.4); see(!!toy.look().word, "игра " + toy.look().word); }, catchOne = async (score, more, want, name) => { P = new Player(5, { delay: .03, hold: .05 }); toy.frame = (g, t) => { P.look(g, t); last = g; }; const d = String(score).padStart(3, " ").split("").map(c => c === " " ? 11 : +c); toy.poke({ D1: d[0], D2: d[1], D3: d[2], ...more }); const end = toy.t + HZ * 14; last = null; while (!toy.bad && toy.t < end && !(last && last.score === want)) { toy.keys(P.act(toy.t)); toy.run(64); } toy.keys(0, 0); see(last && last.score === want, `${score} -> ${last ? last.text.trim() : "?"}${name || ""}`); };
  start(4); await catchOne(9, {}, 10); await catchOne(99, { slow: 5 }, 100, " (передышка)"); toy.poke({ miss: 3 }); await catchOne(199, { slow: 3, miss: 3 }, 200); sec(.7); see(!toy.look().miss.some(Boolean), "промахи прощены"); await catchOne(499, { slow: 3, miss: 1 }, 500); await catchOne(999, { slow: 4 }, 0, " (счёт с начала)"); await catchOne(38, { slow: 3 }, 39, " в самом быстром темпе");
  // случайные нажатия по одной и две, самый быстрый темп
  const r = rng(9); toy.frame = null; for (let i = 0; i < 160 && !toy.bad; i++) { toy.keys([1, 2, 4, 8, 0, 0, 3, 5, 6, 9, 10, 12][r() * 12 | 0], 0); toy.run(150 + r() * 900 | 0); if (i % 16 === 0) toy.poke({ miss: 0, slow: 3 }); } toy.keys(0, 0); note.push("160 случайных нажатий");
  // кот приходит сам (жребий подстроен), при нём промах — половинка; потом он уходит
  sec(2); toy.poke({ slow: 9 }); P = new Player(6, { delay: .05, hold: .05 }); toy.frame = (g, t) => P.look(g, t); for (const [a, b, n] of [[13, 3, 5], [7, 9, 12]]) for (let i = 0; i < n && !toy.look().cat; i++) { toy.poke({ miss: 0, rnd1: a, rnd2: b }); for (const end = toy.t + HZ * .3; toy.t < end && !toy.bad;) { toy.keys(P.act(toy.t)); toy.run(64); } } toy.keys(0, 0); see(toy.look().cat === 1, "кот пришла"); const half = [], side = new Set(); toy.frame = g => { half.push(g.miss.join("")); if (g.burst.left) side.add("слева"); if (g.burst.right) side.add("справа"); }; toy.poke({ cat: 8 }); let e = toy.t + HZ * 12; while (!toy.bad && toy.t < e && !side.size) toy.run(256); sec(3); see(half.includes("100") && half.includes("000"), "половинка промаха мигает"); toy.poke({ cat: 1 }); sec(1.5); toy.poke({ cat: 0 });
  for (let i = 0; i < 6 && side.size < 2 && !toy.bad; i++) { const l = side.has("слева"); toy.poke({ miss: 0 }); toy.keys(l ? 4 : 2, 0); toy.run(900); toy.keys(0, 0); e = toy.t + HZ * 9; const n = side.size; while (!toy.bad && toy.t < e && side.size === n) { const g = toy.look(), k = g.belts.findIndex((b, i) => b.includes(5) && (i >= 2) === l); if (k >= 0 && g.tray !== k) { toy.keys(1 << k, 0); toy.run(900); toy.keys(0, 0); } toy.run(256); } sec(1.6); } see(side.size === 2, "разбились и слева, и справа");
  // конец игры и выходы из него
  toy.poke({ miss: 5 }); e = toy.t + HZ * 16; while (!toy.bad && toy.t < e && !toy.k.asleep) toy.run(256); sec(1.2); see(toy.k.r.ram[A.cells.miss] === 6 && toy.look().word === "А", "третий промах — конец игры"); toy.tap(2, 0); press(0, 2); sec(.8); see(toy.look().word === "Б", "сразу игра Б"); toy.poke({ miss: 5 }); e = toy.t + HZ * 16; while (!toy.bad && toy.t < e && !toy.k.asleep) toy.run(256); toy.tap(0, 1); see(!toy.look().word, "«время» после игры"); start(2); sec(3); toy.tap(0, 1); see(!toy.look().word, "«время» посреди игры");
  finish(toy, "редкие места", t0, note.join("; "));
}

if (require.main === module) (async () => {
  const a = process.argv.slice(2), [what = "all", n = 3, from = 1] = a.includes("#") ? a.slice(0, a.indexOf("#")) : a; if (!["all", "games", "rare"].includes(what) || !(n > 0 && from > 0)) { console.log("node chip.js [games [сколько] [первое зерно] | rare]"); process.exit(2); } const h = harness(); console.log(`схема: ${h.name}; программа ${A.total} байт`);
  if (what !== "rare") for (let s = +from; s < +from + +n; s++) if (!await honest(h, s)) break; if (what !== "games") await rare(h);
  const all = [...A.code], never = all.filter(([a, c]) => !DONE.has(a) && PASSED.has(a) && c.name === "SKIP"), left = all.filter(q => !DONE.has(q[0]) && !never.includes(q)); console.log(`ИТОГО ${total.cyc} тактов, ${total.cmd} команд, расхождений ${total.bad}, нарушений правил ${total.wrong}; сверено: регистры ${total.regs} раз, память ${total.mem}, экран ${total.disp}, картинка на стекле ${total.pics}, звуки ${total.sounds}, длина секунды ${total.secs}; пробуждений ${total.woke}; ${Math.round(total.cyc / total.ms * 1000)} тактов/с`);
  console.log(`из ${all.length} команд программы на транзисторах выполнены ${all.length - left.length - never.length}, ещё ${never.length} команд SKIP стоят там, где пропуск бывает всегда` + (left.length ? "; ни разу: " + left.map(([, c]) => `${c.name} (строка ${c.line + 1})`).slice(0, 40).join(", ") : "")); process.exit(total.bad + total.wrong ? 1 : 0);
})().catch(e => { console.log(e); process.exit(1); });
module.exports = { Toy, A };
