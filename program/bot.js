#!/usr/bin/env node
/* bot.js : бот играет в «Лови кристалл» на модели процессора и проверяет правила по стеклу и пищалке.
     node bot.js              все проверки (две-три минуты); node bot.js long — то же, но судья смотрит 200 игр
     node bot.js play [с] [A|B] [зерно]      показать игру картинками из букв
     node bot.js stat [игр]   как долго играют разные игроки
   Программа собирается из lovi.asm прямо здесь, во время проверок модель сверяется с пометками в тексте (@ячейка, КОМАНДА!). */
"use strict";
const fs = require("fs"), path = require("path"), { assemble, report } = require("./asm.js"), { Machine, HZ } = require("./model.js"), { read, view, NAME } = require("./glass.js"), { Player, Judge, rng } = require("./player.js");
const A = assemble(fs.readFileSync(path.join(__dirname, "lovi.asm"), "utf8")); if (!A.ok) { console.log(report(A, "lovi.asm")); process.exit(1); }
const KEY = { time: 1, B: 2, A: 4, alarm: 8 }, ms = c => c / HZ * 1000, sec = s => Math.round(s * HZ);

/* включить машинку: в памяти мусор, как в жизни */
function boot(seed, opt = {}) { const r = rng(seed ^ 0x77aa), m = new Machine(A.rom, { dbg: opt.dbg ? A.code : null, mute: opt.mute, ram: Uint8Array.from({ length: 128 }, () => r() * 16 | 0) }); m.lit1 = i => m.bit(i); m.look = () => read(m.lit1); if (opt.fast) m.shortcut(A.labels.ro6, 14, 13); return m; }
const tap = (m, r3, r4, s = .1) => { m.keys(r3, r4); m.run(sec(s)); m.keys(0, 0); m.run(sec(.08)); };

/* одна игра от кнопки до конца (или до limit секунд, или до очков top) */
function game(m, word, player, judge, opt = {}) {
  const old = m.onFrame; let last = null; m.onFrame = () => { const g = m.look(); last = g; judge.frame(g, m.shownAt); player.look(g, m.shownAt); if (opt.show) opt.show(g, m.shownAt); }; judge.fresh = true; const t0 = m.t, end = m.t + sec(opt.limit || 3600), step = Math.max(48, Math.min(400, player.delay * .7 | 0)); tapKey(m, KEY[word], player);
  while (m.t < end && !judge.over && !(opt.top && judge.stat.caught >= opt.top)) { m.keys(player.act(m.t), 0); m.run(step); } const len = m.t - t0; m.keys(0, 0); m.run(sec(opt.tail === undefined ? .5 : opt.tail)); m.onFrame = old; return { score: judge.score, len: len / HZ, over: judge.over, last };
}
const calm = m => { while (m.dirtyAt >= 0) m.run(8); return m.look(); };                          // дождаться, пока картинка дорисуется
const tapKey = (m, r4) => { m.keys(0, r4); m.run(1200); m.keys(0, 0); };

/* пищалка: переключения -> звуки -> ноты [герц, миллисекунд].  Внутри звука бывают паузы: между кругами (десятки тактов) и на время, пока рисуется картинка (до 640) */
function sounds(buzz) {
  const out = []; let i = 0; while (i < buzz.length) {
    let j = i; while (j + 1 < buzz.length && buzz[j + 1] - buzz[j] <= 640) j++; const f = buzz.slice(i, j + 1); i = j + 1; const notes = [], gaps = []; let a = 0, breaks = 0;
    for (let k = 1; k <= f.length; k++) { const g = k < f.length ? f[k] - f[k - 1] : 1e9; if (g <= 17) continue; if (k - a >= 5) { const e = (k - a) & 1 ? k : k - 1, per = (f[e - 1] - f[a]) / ((e - 1 - a) / 2), hz = Math.round(HZ / per), n = notes[notes.length - 1]; if (n && Math.abs(n.hz - hz) <= 12) n.end = f[k - 1]; else notes.push({ hz, from: f[a], end: f[k - 1] }); } a = k; if (k < f.length) if (g <= 90) gaps.push(g); else breaks++; }
    out.push({ t: f[0], len: f[f.length - 1] - f[0], flips: f.length, gaps, breaks, notes: notes.map((n, k) => [n.hz, Math.round(ms((k + 1 < notes.length ? notes[k + 1].from : n.end) - n.from))]) });
  } return out;
}
module.exports = { A, boot, tap, tapKey, game, sounds, KEY, ms, sec };
if (require.main !== module) return;

/* ------------------------------------------------------------------------------------------------ проверки */
const mode = process.argv[2] || "all"; let failed = 0; const say = (ok, name, text) => { if (!ok) failed++; console.log(`${ok ? "  есть " : "  НЕТ  "} ${name}: ${text}`); }, T0 = Date.now();
if (mode === "play") { const [, , , s = 20, w = "A", seed = 1] = process.argv, m = boot(+seed, { dbg: 1 }), J = new Judge(); m.run(sec(3.3)); let old = ""; game(m, w === "B" ? "B" : "A", new Player(+seed, { delay: .15 }), J, { limit: +s, show: (g, t) => { const v = view(m.lit1); if (v !== old) console.log(`${(t / HZ).toFixed(2)} с\n${old = v}`); } }); console.log(J.bad.join("\n") || "нарушений нет", m.trouble.join("\n")); process.exit(0); }
const PLAYERS = { "ребёнок, 5 лет": { delay: .7, slip: .06, hold: .2 }, "неуклюжий": { delay: .42, slip: .05, hold: .14 }, "обычный": { delay: .28, slip: .02 }, "хороший": { delay: .16, slip: .004 }, "мастер": { delay: .09, slip: 0, hold: .06 } };
const med = l => { const s = l.slice().sort((a, b) => a - b); return s.length ? s[s.length >> 1] : 0; }, q = (l, p) => { const s = l.slice().sort((a, b) => a - b); return s[Math.min(s.length - 1, s.length * p | 0)]; };
function stat(N) {
  console.log(`по ${N} игр; очки: худшая четверть / середина / лучшая четверть / рекорд; время игры в минутах`);
  for (const w of ["A", "B"]) for (const name in PLAYERS) { const sc = [], len = [], gaps = []; let bad = [], on = 0; for (let s = 1; s <= N; s++) { const m = boot(s * 31 + w.charCodeAt(0), { mute: true, fast: 1 }), J = new Judge(); m.run(sec(2) + s * 977 % HZ); const r = game(m, w, new Player(s, PLAYERS[name]), J, { limit: 1500, top: 999, tail: 0 }); sc.push(r.score + (J.stat.caught >= 999 ? 999 - r.score : 0)); len.push(r.len / 60); bad = bad.concat(J.bad); on = Math.max(on, J.stat.maxOn); } if (bad.length) failed++; console.log(`  игра ${w === "A" ? "А" : "Б"}  ${name.padEnd(15)} ${String(q(sc, .25)).padStart(4)} /${String(med(sc)).padStart(4)} /${String(q(sc, .75)).padStart(4)} /${String(q(sc, 1)).padStart(4)}   время ${med(len).toFixed(1).padStart(5)} мин   кристаллов сразу до ${on}   нарушений ${bad.length}${bad.length ? "  " + bad[0] : ""}`); }
}
if (mode === "stat") { stat(+process.argv[3] || 40); console.log(((Date.now() - T0) / 1000).toFixed(0), "с"); process.exit(failed ? 1 : 0); }

const only = mode === "all" ? process.argv[3] : "", part = (name, f) => { if (!only || name.includes(only)) { console.log(name); f(); } };
const trueTime = (m, t0, t = m.shownAt) => { const s = Math.floor((t - t0) / HZ), n = Math.floor(s / 60) % 1440, h = Math.floor(n / 60); return { s, hour: h % 12 || 12, min: n % 60, pm: h >= 12 ? 1 : 0, colon: s % 60 % 2 ? 0 : 1 }; }, sameTime = (g, w) => g.hour === w.hour && g.min === w.min && g.pm === w.pm && g.am === 1 - w.pm;
/* миг, с которого часы начали считать: команда IDIV при включении */
const zeroAt = m => { const f = m.idiv; let at = 0; m.idiv = function () { at = this.t + 1; f.call(this); }; m.run(2000); delete m.idiv; return at; };
const talk = m => { if (m.trouble.length) { failed++; console.log("  НЕТ   пометки в тексте программы не сошлись:\n" + m.trouble.join("\n")); } };

part("Включение", () => {
  let ok = true, first = 1e9, last = 0, dark = 0; for (let s = 1; s <= 20; s++) { const m = boot(s, { dbg: 1 }), F = []; m.onFrame = () => F.push([m.shownAt, m.look()]); m.run(sec(3)); const all = F[0], next = F[1]; if (!all || all[1].count !== 72 || !next) { ok = false; continue; } first = Math.min(first, next[0] - all[0]); last = Math.max(last, next[0] - all[0]); dark = Math.max(dark, all[0]); const g = next[1]; if (g.hour !== 12 || g.min !== 0 || !g.am) ok = false; talk(m); }
  say(ok && ms(first) > 900 && ms(last) < 1100, "проверка стекла", `20 включений с мусором в памяти: через ${ms(dark).toFixed(0)} мс горят все 72 фигурки, ${ms(first).toFixed(0)}-${ms(last).toFixed(0)} мс, потом 12:00, утро`);
});

part("Часы", () => {
  const m = boot(5, { mute: true }), t0 = zeroAt(m); let n = 0, bad = "", turns = 0, crystals = 0, lost = 0, p = null; m.onFrame = () => { const g = m.look(), w = trueTime(m, t0); if (g.count === 72) return; n++; if ((!sameTime(g, w) || g.colon !== w.colon) && !bad) bad = `через ${w.s} с на стекле ${g.hour}:${g.min} ${g.pm ? "вечера" : "утра"}, а должно быть ${w.hour}:${w.min}`; if (p) { if (p.tray !== g.tray) turns++; p.belts.forEach((l, k) => { if (l.includes(5)) { crystals++; if (g.tray !== k) lost++; } }); } p = g; };
  m.run(sec(26 * 3600)); say(!bad && Math.abs(n - 26 * 3600) < 3, "ход", bad || `26 часов, ${n} картинок, каждая сошлась с точным временем (часы, минуты, утро/вечер, двоеточие)`); const awake = 1 - m.nap / m.t; say(awake < .05, "сон", `чип спит ${(100 - awake * 100).toFixed(1)}% времени, за секунду работает ${Math.round(awake * HZ)} тактов`); say(turns === n - 1 && crystals > 5000 && !lost, "сценка на часах", `робот поворачивается каждую секунду, скатилось кристаллов ${crystals}, мимо дуршлага ${lost}`);
});

part("Кнопки часов", () => {
  const m = boot(6, { dbg: 1 }); m.run(sec(2.2)); const at = () => { const g = m.look(); return `${g.hour}:${String(g.min).padStart(2, "0")}${g.pm ? "в" : "у"}`; }; const a = [at()]; tap(m, 2, 0); a.push(at()); for (let i = 0; i < 9; i++) tap(m, 2, 0, .06); a.push(at()); tap(m, 8, 0); a.push(at()); for (let i = 0; i < 11; i++) tap(m, 8, 0, .15); a.push(at()); for (let i = 0; i < 50; i++) tap(m, 2, 0, .05); a.push(at());
  say(a.join(" ") === "12:00у 12:01у 12:10у 1:10у 12:10в 12:00в", "по одному нажатию", a.join(" -> ") + " (минуты не трогают часы)");
  m.run(sec(1)); tap(m, 2, 0, .3); const one = at(); m.keys(2, 0); m.run(sec(5)); m.keys(0, 0); m.run(sec(.2)); const g = m.look(); say(one === "12:01в" && g.min > 25 && g.min < 45, "держать", `0,3 с — одна минута, 5 с — ${g.min - 1} минут`);
  const m2 = boot(7), t0 = zeroAt(m2); m2.run(sec(5)); m2.keys(8, 0); m2.run(sec(20)); m2.keys(0, 0); m2.run(sec(61.4) - (m2.t - t0)); const e = m2.look(); say(e.min === 1, "держать «часы» 20 секунд", `секунды не потерялись: через 61 с на стекле ${e.min} мин`);
  const m3 = boot(8, { dbg: 1 }); m3.run(sec(2.5)); for (const [r3, r4] of [[1, 0], [4, 0], [5, 0], [0, 8], [0, 1], [15, 0], [10, 9]]) { m3.keys(r3, r4); m3.run(sec(.4)); m3.keys(0, 0); m3.run(sec(.1)); } m3.run(sec(1.1)); const h = m3.look(); m3.keys(0, KEY.alarm); m3.run(sec(.1)); m3.keys(0, 0); const all = calm(m3).count; m3.run(sec(1.1)); const h2 = m3.look(); talk(m); talk(m3); say(h.word === "" && h.hour === 12 && all === 72 && h2.count < 40, "остальные кнопки и по нескольку сразу", `часы идут дальше: ${h.hour}:${String(h.min).padStart(2, "0")}; «будильник» зажигает все ${all} фигурки до конца секунды`);
});

part("Игра по правилам", () => {
  const tot = { caught: 0, missed: 0, halves: 0, forgiven: 0, cats: 0, games: 0, frames: 0 }, bad = [], tr = []; let scene = [], len = 0;
  for (let s = 1; s <= (process.argv.includes("long") ? 100 : 16); s++) { const w = s & 1 ? "A" : "B", m = boot(s, { dbg: 1, mute: true, fast: 1 }), J = new Judge(); m.run(sec(2.4) + s * 1234); const P = new Player(s, s % 4 < 2 ? { delay: .1, slip: .004 } : { delay: .35, slip: .06 }); for (let k = 0; k < 2; k++) { const r = game(m, w, P, J, { limit: 700, top: k ? 0 : 560, tail: 4 }); len += r.len; if (J.sceneLen) scene.push(J.sceneLen); if (!J.over) { m.keys(0, 1); m.run(1500); m.keys(0, 0); m.run(sec(.3)); if (m.look().word) bad.push("«время» не вернуло часы"); J.over = false; J.p = null; J.stat.caught = 0; tot.caught += 560; } } for (const k in tot) tot[k] += J.stat[k]; bad.push(...J.bad); tr.push(...m.trouble); }
  say(!bad.length && !tr.length, "судья", bad[0] || tr[0] || `игр ${tot.games}, ${(len / 60).toFixed(0)} минут, картинок ${tot.frames}: каждый пойманный даёт ровно очко, каждый упавший мимо — промах, лишних и невозможных картинок нет`); say(tot.missed > 60 && tot.halves > 3, "промахи", `${tot.missed}, из них при коте (половинки) ${tot.halves}; кот приходила ${tot.cats} раз`); say(tot.forgiven > 10, "прощение на 200 и 500 очках", `${tot.forgiven} раз, крестики погасли каждый раз`); say(med(scene) > sec(1) && med(scene) < sec(2), "сценка", `разбился, мышка в четыре шага: ${(med(scene) / HZ).toFixed(2)} с`);
});

part("Конец игры", () => {
  const m = boot(11, { dbg: 1 }), J = new Judge(); m.run(sec(3)); const idle = { delay: .15, look() { }, act: () => 0 }, r = game(m, "A", idle, J, { tail: 0 }); m.onFrame = () => J.frame(m.look(), m.shownAt); const nap = m.nap, t = m.t; m.run(sec(15)); say(J.over && !J.bad.length && r.score === J.score, "третий промах", J.bad[0] || `без единого нажатия игра кончилась через ${r.len.toFixed(1)} с, счёт ${r.score} стоит`); say(J.blink.size === 2 && J.blink.get(0) > 5 && J.blink.get(3) > 5, "крестики мигают", `за 15 с: горят ${J.blink.get(3)} раз, погашены ${J.blink.get(0)}; чип при этом спит ${((m.nap - nap) / (m.t - t) * 100).toFixed(0)}% времени`);
  for (const k of [1, 2, 4, 8, 15]) tap(m, k, 0, .3); const g = m.look(); say(g.word === "А" && g.score === r.score, "красные кнопки", "счёт не трогают"); tap(m, 0, KEY.time); const h = m.look(); say(!h.word && h.hour === 12, "«время»", `снова часы: ${h.hour}:${String(h.min).padStart(2, "0")}`); talk(m);
  const m2 = boot(12, { dbg: 1 }), J2 = new Judge(); m2.run(sec(3)); game(m2, "B", idle, J2, { tail: 2 }); const a = m2.look(); tapKey(m2, KEY.A); m2.run(sec(.1)); const b = m2.look(); say(a.word === "Б" && b.word === "А" && b.score === 0 && !b.miss.some(Boolean), "новая игра сразу", "после игры Б нажата «игра А»: счёт 0, крестиков нет"); talk(m2);
});

part("Часы идут во время игры", () => {
  const m = boot(21, { mute: true, fast: 1 }), t0 = zeroAt(m); let bad = "", n = 0; m.run(sec(50)); for (let k = 0; k < 6; k++) { const J = new Judge(); game(m, k & 1 ? "B" : "A", new Player(k + 5, { delay: .2, slip: .03 }), J, { limit: 1500, tail: 1 }); if (J.bad.length) bad = J.bad[0]; tap(m, 0, KEY.time); m.run(sec(1.5)); const g = m.look(), w = trueTime(m, t0, m.t); n++; if (!sameTime(g, w)) bad = `на стекле ${g.hour}:${g.min}, а прошло ${w.hour}:${w.min}`; } say(!bad, "после каждой игры", bad || `${n} игр подряд, всего ${(m.t / HZ / 60).toFixed(0)} минут: время верное, ни одна секунда не потеряна`);
});

part("Темп", () => {
  for (const w of ["A", "B"]) { const step = new Map(), falls = new Map(), rest = []; let min = 1e9, same = 0, bad = "", maxOn = 0, belts = new Set(), jit = []; for (let s = 1; s <= 6; s++) { const m = boot(s * 7, { mute: true, fast: 1 }), J = new Judge(); m.run(sec(2.2) + s * 3331); game(m, w, new Player(s, { delay: .03, hold: .05 }), J, { limit: 1500, top: 400, tail: 0 }); if (J.bad.length) bad = J.bad[0]; if (J.stat.missed) bad = bad || `игрок без задержки уронил кристалл на ${J.score} очках`; maxOn = Math.max(maxOn, J.stat.maxOn);
      J.steps.forEach(l => { for (let i = 1; i < l.length; i++) { const d = l[i][0] - l[i - 1][0], b = Math.floor(l[i][1] / 10); if (l[i - 1][1] / 10 >> 0 !== b) continue; if (d < sec(1.2)) (step.get(b) || step.set(b, []).get(b)).push(d); } }); for (let i = 1; i < J.falls.length; i++) { const d = J.falls[i][0] - J.falls[i - 1][0]; min = Math.min(min, d); if (d < 200) same++; (falls.get(Math.floor(i / 10)) || falls.set(Math.floor(i / 10), []).get(Math.floor(i / 10))).push(d); } J.spawns.slice(0, 12).forEach(q => belts.add(s + ":" + q[1])); }
    const T = b => (med(step.get(b) || [0]) / HZ).toFixed(2), C = b => ((falls.get(b) || [0]).reduce((a, v) => a + v, 0) / (falls.get(b) || [1]).length / HZ).toFixed(2); const s0 = +T(0), at = [0, 2, 5, 9, 10, 15, 19, 20, 25, 39];
    say(!bad && !same && (w === "B" || s0 >= .8 && s0 <= 1), `игра ${w === "A" ? "А" : "Б"}`, bad || `шаг ленты, секунд: ${at.map(b => `${b * 10}: ${T(b)}`).join("  ")}`); console.log(`         секунд между кристаллами: ${at.map(b => `${b * 10}: ${C(b)}`).join("  ")}; самый короткий промежуток ${(min / HZ).toFixed(2)} с; сразу на лентах до ${maxOn}; лент в начале игры ${Math.round(belts.size / 6)}`); say(+T(10) > +T(9) && +T(20) > +T(19), "передышка после сотни", `${T(9)} -> ${T(10)} и ${T(19)} -> ${T(20)} с`); }
});

part("Быстрота", () => {
  let worst = 0, n = 0, all = [], where = ""; const bad = [];
  for (let s = 1; s <= 24; s++) { const m = boot(s * 13, { dbg: 1, mute: true }), r = rng(s * 5), J = new Judge(); m.run(sec(2.2) + s * 777); m.onFrame = () => J.frame(m.look(), m.shownAt); m.keys(0, s & 1 ? 4 : 2); m.run(1200); m.keys(0, 0); m.run(sec(.4)); m.ram[0x1b] = r() * 10 | 0; m.ram[0x1a] = s % 3 ? 9 : 5; m.ram[0x19] = [1, 4, 8, 11][s % 4]; m.ram[0x12] = 3 + s % 12; J.score = NaN; let tray = m.look().tray;
    for (let i = 0; i < 260 && !J.over; i++) { let k = r() * 4 | 0; if (k === tray) k = k + 1 & 3; m.run(40 + r() * 1400 | 0); const g0 = m.look(); if (!g0.word) break; const t = m.t; m.keys(1 << k, 0); let shown = -1; const need = g => g.tray === k; while (m.t < t + 4000 && shown < 0) { m.run(20); if (need(m.look()) && m.dirtyAt < 0) shown = m.shownAt; } m.keys(0, 0); if (shown < 0) { if (m.look().word && m.look().tray !== k && !m.halt) bad.push(`нажата ${NAME[k]}, дуршлаг не пришёл (зерно ${s}, нажатие ${i})`); break; } const d = shown - t; all.push(d); n++; if (d > worst) { worst = d; where = `зерно ${s}, нажатие ${i}`; } tray = k; m.ram[0x11] = m.ram[0x11] > 3 ? 0 : m.ram[0x11]; m.run(300 + r() * 900 | 0); } bad.push(...m.trouble); }
  say(!bad.length && ms(worst) < 60, "от кнопки до дуршлага", bad[0] || `${n} нажатий в случайные мгновения: обычно ${ms(med(all)).toFixed(0)} мс, самое долгое ${ms(worst).toFixed(1)} мс (${where})`);
});

part("Много кнопок сразу", () => {
  const bad = []; let n = 0; for (let s = 1; s <= 30; s++) { const m = boot(s * 3 + 1, { dbg: 1, mute: true }), r = rng(s * 11); m.run(sec(1.5) + r() * HZ | 0); m.onFrame = () => { const g = m.look(); n++; if (g.count < 72) for (const w of require("./glass.js").wrong(g)) if (bad.length < 5) bad.push(`${w} (зерно ${s}, ${(m.t / HZ).toFixed(2)} с)`); }; for (let i = 0; i < 900; i++) { m.keys(r() < .3 ? 0 : r() * 16 | 0, r() < .93 ? 0 : r() < .5 ? 1 << (r() * 4 | 0) : r() * 16 | 0); m.run(10 + (r() < .5 ? r() * 200 : r() * 5000) | 0); } bad.push(...m.trouble.slice(0, 2)); }
  say(!bad.length, "27 000 случайных нажатий по одной, две, три и четыре", bad[0] || `картинок ${n}: два робота, две руки, рука не с той стороны, часы поверх счёта — ни разу`);
  const m = boot(3, { dbg: 1 }); m.run(sec(2)); tapKey(m, 4); m.run(sec(.4)); const tr = [], go = (k, s = .05) => { m.keys(k, 0); m.run(sec(s)); tr.push(calm(m).tray); }; go(8); go(8 | 2); go(8); go(0); go(2); go(2 | 4); go(4); go(0); go(1); go(8); go(8 | 1); go(0); say(tr.join("") === "313312220300", "побеждает последняя нажатая", tr.map(k => ["пн", "пв", "лн", "лв"][k]).join(" "));
});

part("Кнопки на стыках", () => {
  const fork = m => { const c = Object.assign(Object.create(Object.getPrototypeOf(m)), m, { ram: m.ram.slice(), o: m.o.slice(), ox: m.ox.slice(), rows: [...m.rows], trouble: [], onFrame: null }); c.lit1 = i => c.bit(i); c.look = () => read(c.lit1); return c; }, tr = [];
  // короткие нажатия вокруг мига, когда игра кончается: ни одно не должно пропасть
  const m = boot(13, { mute: true, dbg: 1 }), J = new Judge(), lost = []; let n = 0; m.run(sec(3)); const z = fork(m); game(z, "A", { delay: .15, look() { }, act: () => 0 }, J, { tail: 0 }); tapKey(m, KEY.A); m.run(z.t - 1600 - m.t);
  for (let i = 0; i < 60; i++) { for (const [k, w] of [[KEY.time, ""], [KEY.A, "А"], [KEY.B, "Б"]]) { if (w && i < 25) continue; const c = fork(m); c.keys(0, k); c.run(sec(.075)); c.keys(0, 0); c.run(sec(.3)); const g = c.look(); n++; if (g.word !== w || w && (g.score !== 0 || g.miss.some(Boolean))) lost.push(m.t - z.t); tr.push(...c.trouble); } m.run(40); }
  say(!lost.length, "миг конца игры", lost.length ? `из ${n} нажатий пропало ${lost.length}` : `${n} коротких нажатий «время», «игра А» и «игра Б», ни одно не пропало`);
  // ушёл с игры на часы, не отпустив красную кнопку: часы не должны сбиться, а следующее нажатие — подействовать
  const off = []; n = 0; for (const s of [1, 60]) for (const k of [2, 8]) for (const hold of [.1, .3, 1]) { const m = boot(14, { mute: true, dbg: 1 }), t0 = zeroAt(m); m.run(sec(2.6)); tap(m, 0, KEY.A); m.run(sec(s)); m.keys(k, 0); m.run(sec(.5)); m.keys(k, KEY.time); m.run(sec(.1)); m.keys(k, 0); m.run(sec(hold)); m.keys(0, 0); m.run(sec(.2)); const g = m.look(), w = trueTime(m, t0, m.t); n++; if (!sameTime(g, w)) off.push(`на стекле ${g.hour}:${g.min} вместо ${w.hour}:${w.min}`); tap(m, 2, 0); if (m.look().min !== (g.min + 1) % 60) off.push("потом кнопка минут не сработала"); tr.push(...m.trouble); }
  say(!off.length, "с игры на часы с зажатой красной", off[0] || `${n} раз: часы не сбились, следующее нажатие действует`);
  // короткое нажатие серой, пока держат красную, на часах и после конца игры
  let gone = 0; n = 0; for (const s of [0, 60]) { const m = boot(15, { mute: true, dbg: 1 }); m.run(sec(2.6)); if (s) { tap(m, 0, KEY.A); m.run(sec(s)); } for (const r of [1, 2, 4, 8]) for (const [k, w] of [[KEY.A, "А"], [KEY.B, "Б"]]) for (let d = 0; d < 12; d++) { const c = fork(m); c.keys(r, 0); c.run(sec(.2 + d * .0193)); c.keys(r, k); c.run(sec(.07)); c.keys(r, 0); c.run(sec(.1)); n++; if (c.look().word !== w || c.look().score !== 0) gone++; tr.push(...c.trouble); } }
  say(!gone && !tr.length, "серая, пока держат красную", tr[0] || (gone ? `из ${n} коротких нажатий пропало ${gone}` : `${n} коротких нажатий, ни одно не пропало`));
});

part("Звук", () => {
  const got = {}, sig = s => s.notes.map(n => n[0]).join(">"); let gaps = [], idle = 0, n = 0, steps = 0, mute = 0;
  for (let s = 1; s <= 10; s++) { const m = boot(s * 17, {}), J = new Judge(); m.run(sec(3)); idle += m.buzz.length; m.buzz.length = 0; game(m, s & 1 ? "A" : "B", new Player(s, s < 5 ? { delay: .05 } : { delay: .3, slip: .1 }), J, { limit: 400, top: 210, tail: 0 }); const fell = new Set(J.falls.map(f => f[0])); let at = 0; for (const [t] of J.steps.flat().sort((a, b) => a[0] - b[0])) { if (fell.has(t) || t > m.t - 700) continue; while (at < m.buzz.length && m.buzz[at] < t - 100) at++; steps++; if (!(m.buzz[at + 5] < t + 600)) mute++; } for (const q of sounds(m.buzz)) { n++; (got[sig(q)] = got[sig(q)] || []).push(q); gaps = gaps.concat(q.gaps); } }
  const name = { "1365": "шагнула верхняя лента", "1092": "шагнула нижняя лента", "1638>2048": "поймал", "819>683>546": "разбился", "2048": "мышкин шажок", "1365>1092>819>683>546": "конец игры", "819>1092>1365>1638>2048": "промахи прощены", "1092>1365>1638>2048": "начало игры" }; let known = 0;
  for (const k in name) { const l = got[k] || []; known += l.length; const mid = l.map(q => ms(q.len)).sort((a, b) => a - b); if (l.length) console.log(`         ${name[k].padEnd(24)} ${k.replace(/>/g, " > ").padEnd(34)} Гц  ${mid[mid.length >> 1].toFixed(0).padStart(5)} мс  (${l.length} раз, от ${mid[0].toFixed(0)} до ${mid[mid.length - 1].toFixed(0)})`); }
  const other = Object.entries(got).filter(([k]) => !name[k]), len = k => ms(med((got[k] || [{ len: 0 }]).map(q => q.len))); say(idle === 0, "на часах тихо", `переключений ${idle}`); say(mute === 0, "щелчок на каждый шаг", `${steps} шагов, молча ${mute}`); say(Object.keys(name).every(k => got[k]), "все восемь звуков слышны", Object.keys(name).filter(k => !got[k]).map(k => name[k]).join(", ") || `узнаны ${known} из ${n}`); say(len("1638>2048") < 100 && len("819>683>546") > 350 && len("1365") < 25 && len("1092") < 25, "длина", "щелчок короткий, «поймал» короткий и высокий, «разбился» длинный и низкий");
  say(med(gaps) <= 36 && q(gaps, .95) <= 48, "тон внутри звука", `пауза между кругами обычно ${med(gaps)} тактов (${ms(med(gaps)).toFixed(1)} мс), при смене ноты ${q(gaps, .95)}`); if (other.length) console.log("         слились или оборваны следующим звуком: " + other.sort((a, b) => b[1].length - a[1].length).slice(0, 8).map(([k, l]) => `${k || "?"} x${l.length}`).join(", "));
});

console.log(failed ? `\nНЕ ПРОШЛО: ${failed}` : "\nвсе проверки прошли", `(${((Date.now() - T0) / 1000).toFixed(0)} с)`); process.exit(failed ? 1 : 0);
