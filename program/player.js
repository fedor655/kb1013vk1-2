/* player.js : игрок, судья и эталон.  Все трое получают только картинку стекла (glass.js); память процессора им недоступна.
     Player     нажимает красные кнопки: видит картинку с запаздыванием delay, с вероятностью slip ошибается лотком
     Judge      проверяет правила игры: каждая новая картинка должна следовать из предыдущей
     Reference  вычисляет правильную картинку часов, будильника и рекорда для любого момента времени; составлен по описанию игры, а не по тексту программы */
"use strict";
const { read, wrong, screen, compose, NAME } = require("./glass.js"), HZ = 16384;
const rng = seed => { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 >>> 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };

/* номер лотка, на котором яйца сдвинулись на одно место (сверху могло появиться новое); -1 — сдвига нет, -2 — изменение не сводится к одному сдвигу */
function stepped(a, b) { let k = -1; for (let i = 0; i < 4; i++) { const x = a[i].join(), y = b[i].join(); if (x === y) continue; const m = a[i].filter(p => p < 5).map(p => p + 1); if (y !== m.join() && y !== [1, ...m].join()) return -2; if (k >= 0) return -2; k = i; } return k; }

class Player {
  constructor(seed = 1, opt = {}) { this.r = rng(seed); this.delay = (opt.delay === undefined ? .15 : opt.delay) * HZ; this.slip = opt.slip || 0; this.hold = (opt.hold || .09) * HZ; this.seen = []; this.keys = 0; this.upAt = 0; this.last = -1; this.was = null; this.presses = []; }
  /* новая картинка в момент t */
  look(g, t) { this.seen.push([t + this.delay * (.8 + .4 * this.r()), g]); }
  /* какие кнопки нажаты в момент t */
  act(t) {
    if (this.keys && t >= this.upAt) this.keys = 0; let g = null; while (this.seen.length && this.seen[0][0] <= t) g = this.seen.shift()[1];
    if (g && screen(g) === "игра") {
      if (this.was) { const k = stepped(this.was.chutes, g.chutes); if (k >= 0) this.last = k; } this.was = g; let best = 1e9, to = -1;
      g.chutes.forEach((l, k) => l.forEach(p => { const beats = ((k - this.last + 7) % 4) + 1 + 4 * (5 - p); if (beats < best) { best = beats; to = k; } }));          // лоток, с которого яйцо упадёт раньше других
      if (to >= 0 && to !== g.basket) { const slip = this.slip && this.r() < this.slip; if (slip) to = Math.floor(this.r() * 4); if (this.keys !== 1 << to) { this.keys = 1 << to; this.upAt = t + this.hold * (.7 + .6 * this.r()); this.presses.push(t); } }
    }
    return this.keys;
  }
}

class Judge {
  /* slow = true: картинка получена через модель жидких кристаллов, которая меняется с запаздыванием.  Если корзина сменила место непосредственно перед падением яйца, промежуточной картинки
     нет; тогда допускается и новое место корзины.
     seconds(t) — секунды часов в момент t; если функция задана, проверяется, что заяц виден только при единицах секунд 0-4 */
  constructor(slow = false, seconds = null) { this.slow = slow; this.seconds = seconds; this.bad = []; this.p = null; this.score = 0; this.half = 0; this.scene = null; this.over = false; this.stat = { caught: 0, missed: 0, halves: 0, forgiven: 0, frames: 0, games: 0, hares: 0, hareFrames: 0, maxOn: 0 }; this.falls = []; this.steps = [[], [], [], []]; this.blink = new Map(); this.spawns = []; this.turns = []; this.scenes = []; }
  fail(t, s) { if (this.bad.length < 12) this.bad.push(`${(t / HZ).toFixed(2)} с: ${s}`); }
  /* новая установившаяся картинка */
  frame(g, t) {
    this.stat.frames++; if (g.count === 72) return; for (const w of wrong(g)) this.fail(t, w); const p = this.p; this.p = g; if (screen(g) !== "игра") { this.over = false; this.scene = null; return; }
    if (!p || screen(p) !== "игра") { if (this.stat.games && p && screen(p) !== "рекорд") this.fail(t, "игра началась без показа рекорда"); this.begin(g, t); this.watch(g, t); return; }
    if (g.word !== p.word) this.fail(t, "надпись игры сменилась во время игры"); if (g.hare !== p.hare) this.turns.push([t, g.hare]); if (g.hare && !p.hare) this.stat.hares++; if (g.hare) this.stat.hareFrames++;
    const on = g.chutes.reduce((a, l) => a + l.length, 0); if (on > this.stat.maxOn) this.stat.maxOn = on;
    if (this.over) { if (g.score !== this.score) this.fail(t, `после конца игры счёт изменился: ${this.score} -> ${g.score}`); if (on) this.fail(t, "яйца после конца игры"); if (g.hare) this.fail(t, "заяц после конца игры"); this.see(g, t); return; }
    let k = stepped(p.chutes, g.chutes); if (k === -1 && g.score === (this.score + 1) % 1000 && p.basket >= 0 && p.chutes[p.basket].length === 5) k = p.basket;          // полный лоток после сдвига выглядит как до него
    const broken = side => g.broken[side] && !p.broken[side], fresh = broken("left") ? "left" : broken("right") ? "right" : "";
    if (fresh) {                                                // разбилось яйцо: на предыдущей картинке оно лежало на пятом месте, а корзина стояла у другого лотка
      const l = [0, 1, 2, 3].filter(i => p.chutes[i].includes(5) && (p.basket !== i || this.slow && g.basket !== i) && (i >= 2 ? "left" : "right") === fresh); if (!l.length) this.fail(t, "разбилось яйцо, которого не было"); if (on) this.fail(t, "после промаха лотки не пусты"); if (g.score !== this.score) this.fail(t, "промах изменил счёт");
      this.half += p.hare ? 1 : 2; this.stat.missed++; if (p.hare) this.stat.halves++; this.scene = { side: fresh, t, log: ["*"] }; this.blink.clear(); this.missAt = t; this.falls.push([t, l.length ? l[0] : -1, 0]);
    } else if (this.scene) {
      const s = this.scene, m = g.chick[s.side], o = g.chick[s.side === "left" ? "right" : "left"]; if (o.length) this.fail(t, "цыплёнок не с той стороны"); if (on) this.fail(t, "яйца катятся во время сценки"); if (g.score !== this.score) this.fail(t, "счёт изменился во время сценки");
      const w = g.broken[s.side] ? "*" : m.length ? String(m[0]) : "."; if (w !== s.log[s.log.length - 1]) s.log.push(w); if (w === ".") { if (s.log.join("") !== "*1234.") this.fail(t, `порядок сценки нарушен: ${s.log.join("")}`); this.scenes.push([t - s.t, this.half >= 6]); this.scene = null; if (this.half >= 6) { this.over = true; this.blink.clear(); this.overAt = t; } }
    } else if (k === -2) this.fail(t, `яйца сдвинулись не на одном лотке: ${JSON.stringify(p.chutes)} -> ${JSON.stringify(g.chutes)}`);
    else if (k >= 0) {
      if (g.chutes[k][0] === 1) this.spawns.push([t, k]); this.steps[k].push([t, this.score]);
      if (p.chutes[k].includes(5)) {
        if (p.basket !== k && !(this.slow && g.basket === k)) this.fail(t, `яйцо упало мимо корзины (${NAME[k]} лоток), а промах не засчитан`); this.stat.caught++; this.falls.push([t, k, 1]); this.score = (this.score + 1) % 1000; if (g.score !== this.score) this.fail(t, `счёт ${g.score}, поймано ${this.score}`);
        if (this.score === 200 || this.score === 500 || this.score === 0) { this.stat.forgiven++; this.half = 0; this.blink.clear(); this.forgivenAt = t; if (g.miss.some(Boolean)) this.fail(t, `при счёте ${this.score} промахи не прощены`); }
      } else if (g.score !== this.score) this.fail(t, `счёт изменился без пойманного яйца: ${this.score} -> ${g.score}`);
    } else if (g.score !== this.score) this.fail(t, `счёт изменился без падения яйца: ${this.score} -> ${g.score}`);
    if (!this.over) this.watch(g, t); this.see(g, t);
  }
  begin(g, t) { this.score = 0; this.half = 0; this.scene = null; this.over = false; this.blink.clear(); this.stat.games++; this.start = t; if (g.score !== 0) this.fail(t, `игра началась со счёта ${g.score}`); if (g.miss.some(Boolean)) this.fail(t, "игра началась с промахами"); if (g.chutes.some(l => l.length > 1 || l[0] > 1)) this.fail(t, "игра началась с яйцами на лотках"); }
  /* заяц: допуск 0,07 с около смены */
  watch(g, t) { if (!this.seconds) return; const s = this.seconds(t) % 10, d = Math.min(s % 5, 5 - s % 5); if (d > .07 && !!g.hare !== s < 5) this.fail(t, `единицы секунд ${s.toFixed(2)}, а заяц ${g.hare ? "виден" : "не виден"}`); }
  /* знаки промахов: целые горят постоянно, половина мигает, после третьего промаха мигают все */
  see(g, t) { const n = g.miss.reduce((a, v) => a + v, 0), lo = this.over ? 0 : Math.min(3, this.half >> 1), hi = this.over ? 3 : Math.min(3, this.half + 1 >> 1); if (n !== lo && n !== hi) this.fail(t, `промахов на стекле ${n}, а должно быть ${lo === hi ? lo : lo + " или " + hi}`); this.blink.set(n, (this.blink.get(n) || 0) + 1); }
}

class Reference {
  /* zero — такт, в который началась секунда start (секунды от полуночи) */
  constructor(zero, start = 0) { this.zero = zero; this.start = start; this.alarm = 720; this.on = false; this.screen = "часы"; this.best = { "А": 0, "Б": 0 }; this.word = ""; }
  now(t) { return this.start + (t - this.zero) / HZ; }
  minute(t) { return Math.floor(this.now(t) / 60) % 1440; }
  ringing(t) { return this.on && this.minute(t) === this.alarm; }
  /* минута вперёд без изменения часов, секунды с нуля (такт at); час вперёд */
  addMinute(at) { const m = this.minute(at); this.start = (m - m % 60 + (m + 1) % 60) * 60; this.zero = at; }
  addHour() { this.start += 3600; }
  alarmMinute() { this.alarm += (this.alarm + 1) % 60 ? 1 : -59; }
  alarmHour() { this.alarm = (this.alarm + 60) % 1440; }
  /* 72 значения фигурок в момент t */
  bits(t) {
    if (this.screen === "рекорд") return compose({ word: this.word, digits: this.best[this.word] }); const face = m => { const h = Math.floor(m / 60) % 12 || 12; return { digits: h % 10 * 100 + m % 60 < 100 ? "0" + String(m % 60).padStart(2, "0") : h % 10 * 100 + m % 60, one: h > 9, am: m < 720, pm: m >= 720 }; };
    if (this.screen === "будильник") return compose({ ...face(this.alarm), colon: 1, bell: this.on }); const s = Math.floor(this.now(t)), even = s % 2 === 0, half = this.now(t) - s >= .5, ring = this.ringing(t);
    return compose({ ...face(this.minute(t)), colon: even, basket: even ? 1 : 3, hare: ring, paw: ring ? (half ? "down" : "up") : "", bell: this.on && !(ring && half) });
  }
  /* сходится ли картинка с эталоном; программе даётся lag секунд на рисование.  "" — сходится */
  differs(lit, t, lag = .07) { const same = v => v.every((q, i) => q === +lit(i)); if (same(this.bits(t)) || same(this.bits(t - lag * HZ))) return ""; const v = this.bits(t), g = read(lit), w = read(i => v[i]), f = q => `${screen(q)} ${q.word}${q.one ? "1" : " "}${q.text}${q.colon ? ":" : ""}${q.am ? " до полудня" : ""}${q.pm ? " после полудня" : ""}${q.basket >= 0 ? ", корзина " + NAME[q.basket] : ""}${q.hare ? ", заяц" : ""}${q.paw.up ? ", лапа вверх" : ""}${q.paw.down ? ", лапа вниз" : ""}${q.bell ? ", колокольчик" : ""}`; return `на стекле «${f(g)}», а должно быть «${f(w)}»`; }
}
module.exports = { Player, Judge, Reference, rng, stepped, HZ };
