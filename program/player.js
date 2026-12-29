/* player.js : игрок и судья.  Оба видят только стекло (glass.js), в память чипа не заглядывают.
   Player — кто нажимает кнопки: смотрит на стекло с опозданием delay (как человек), иногда ошибается (slip).
   Judge  — следит за правилами по картинкам: каждая новая картинка должна следовать из прошлой. */
"use strict";
const { read, wrong, NAME } = require("./glass.js"), HZ = 16384;
const rng = seed => { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 >>> 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };

/* какая лента шагнула: места сдвинулись на одно, сверху мог появиться новый; -1 — ни одна, -2 — так не бывает */
function stepped(a, b) { let k = -1; for (let i = 0; i < 4; i++) { const x = a[i].join(), y = b[i].join(); if (x === y) continue; const m = a[i].filter(p => p < 5).map(p => p + 1); if (y !== m.join() && y !== [1, ...m].join()) return -2; if (k >= 0) return -2; k = i; } return k; }

class Player {
  constructor(seed = 1, opt = {}) { this.r = rng(seed); this.delay = (opt.delay === undefined ? .15 : opt.delay) * HZ; this.slip = opt.slip || 0; this.hold = (opt.hold || .09) * HZ; this.seen = []; this.keys = 0; this.upAt = 0; this.last = -1; this.was = null; this.wish = -1; this.presses = []; }
  /* судья показывает картинку в миг t */
  look(g, t) { this.seen.push([t + this.delay * (.8 + .4 * this.r()), g]); }
  /* что нажато в миг t */
  act(t) {
    if (this.keys && t >= this.upAt) this.keys = 0; let g = null; while (this.seen.length && this.seen[0][0] <= t) g = this.seen.shift()[1];
    if (g && g.word) {
      if (this.was) { const k = stepped(this.was.belts, g.belts); if (k >= 0) this.last = k; } this.was = g; let best = 1e9, to = -1;
      g.belts.forEach((l, k) => l.forEach(p => { const beats = ((k - this.last + 7) % 4) + 1 + 4 * (5 - p); if (beats < best) { best = beats; to = k; } }));          // чей кристалл упадёт раньше всех
      if (to >= 0 && to !== g.tray) { const slip = this.slip && this.r() < this.slip; if (slip) to = Math.floor(this.r() * 4); if (this.keys !== 1 << to) { this.keys = 1 << to; this.upAt = t + this.hold * (.7 + .6 * this.r()); this.presses.push(t); } }
    }
    return this.keys;
  }
}

class Judge {
  /* slow: картинки приходят через жидкие кристаллы, с инерцией.  Дуршлаг мог приехать или уехать перед самым падением, и этой картинки судья не увидел: тогда годится и новое место дуршлага */
  constructor(slow = false) { this.slow = slow; this.bad = []; this.n = 0; this.p = null; this.score = 0; this.half = 0; this.scene = null; this.over = false; this.stat = { caught: 0, missed: 0, halves: 0, forgiven: 0, frames: 0, games: 0, cats: 0, catFrames: 0, maxOn: 0 }; this.falls = []; this.steps = [[], [], [], []]; this.blink = new Map(); this.shots = new Set(); this.spawns = []; }
  fail(t, s) { if (this.bad.length < 12) this.bad.push(`${(t / HZ).toFixed(2)} с: ${s}`); }
  /* новая установившаяся картинка */
  frame(g, t) {
    this.stat.frames++; if (g.count === 72) return; for (const w of wrong(g)) this.fail(t, w); const p = this.p; this.p = g; if (!g.word) { this.over = false; this.scene = null; return; }
    if (!p || !p.word || this.over && this.fresh && (g.score !== p.score || g.score === 0 && !g.miss.some(Boolean))) { this.begin(g, t); return; }          // fresh: после конца игры нажали кнопку новой
    if (g.word !== p.word) this.fail(t, "слово «игра» сменилось само");
    if (g.cat && !p.cat) this.stat.cats++; if (g.cat) this.stat.catFrames++;
    const on = g.belts.reduce((a, l) => a + l.length, 0); if (on > this.stat.maxOn) this.stat.maxOn = on;
    if (this.over) { if (g.score !== this.score) this.fail(t, `после конца игры счёт изменился: ${this.score} -> ${g.score}`); if (on) this.fail(t, "кристаллы после конца игры"); this.see(g, t); return; }
    let k = stepped(p.belts, g.belts); if (k === -1 && g.score === (this.score + 1) % 1000 && p.tray >= 0 && p.belts[p.tray].length === 5) k = p.tray;          // полная лента после шага выглядит так же, как до него
    const burst = side => g.burst[side] && !p.burst[side], fresh = burst("left") ? "left" : burst("right") ? "right" : "";
    if (fresh) {                                                // что-то разбилось: по прошлой картинке там должен был лежать кристалл у края, а дуршлаг — стоять в другом месте
      const l = [0, 1, 2, 3].filter(i => p.belts[i].includes(5) && (p.tray !== i || this.slow && g.tray !== i) && (i >= 2 ? "left" : "right") === fresh); if (!l.length) this.fail(t, "разбился кристалл, которого не было"); if (on) this.fail(t, "после промаха ленты не пусты"); if (g.score !== this.score) this.fail(t, "промах изменил счёт");
      this.half += p.cat ? 1 : 2; this.stat.missed++; if (p.cat) this.stat.halves++; this.scene = { side: fresh, at: 0, t, log: ["*"] }; this.blink.clear(); this.missAt = t; this.falls.push([t, l.length ? l[0] : -1, 0]);
    } else if (this.scene) {
      const s = this.scene, m = g.mouse[s.side], o = g.mouse[s.side === "left" ? "right" : "left"]; if (o.length) this.fail(t, "мышка не с той стороны"); if (on) this.fail(t, "кристаллы катятся, пока бежит мышка"); if (g.score !== this.score) this.fail(t, "счёт изменился во время сценки");
      const w = g.burst[s.side] ? "*" : m.length ? String(m[0]) : "."; if (w !== s.log[s.log.length - 1]) s.log.push(w); if (w === ".") { if (s.log.join("") !== "*1234.") this.fail(t, `сценка с мышкой пошла не так: ${s.log.join("")}`); s.end = t; this.sceneLen = t - s.t; this.scene = null; if (this.half >= 6) { this.over = true; this.fresh = false; this.blink.clear(); this.overAt = t; } }
    } else if (k === -2) this.fail(t, `ленты сдвинулись не по одному шагу: ${JSON.stringify(p.belts)} -> ${JSON.stringify(g.belts)}`);
    else if (k >= 0) {
      if (g.belts[k][0] === 1) this.spawns.push([t, k]); this.steps[k].push([t, this.score]);
      if (p.belts[k].includes(5)) {
        if (p.tray !== k && !(this.slow && g.tray === k)) this.fail(t, `кристалл упал мимо дуршлага (${NAME[k]}), а промаха нет`); this.stat.caught++; this.falls.push([t, k, 1]); this.score = (this.score + 1) % 1000; if (g.score !== this.score) this.fail(t, `счёт ${g.score}, а поймано ${this.score}`);
        if (this.score === 200 || this.score === 500 || this.score === 0) { this.stat.forgiven++; this.half = 0; this.blink.clear(); if (g.miss.some(Boolean)) this.fail(t, `на ${this.score} очках промахи не прощены`); }
      } else if (g.score !== this.score) this.fail(t, `счёт изменился без кристалла: ${this.score} -> ${g.score}`);
    } else if (g.score !== this.score) this.fail(t, `счёт изменился сам: ${this.score} -> ${g.score}`);
    if (g.score >= 0 && (g.score < 10 ? g.text !== "  " + g.score : g.score < 100 ? g.text !== " " + g.score : false)) this.fail(t, `нули впереди: «${g.text}»`);
    this.see(g, t);
  }
  begin(g, t) { this.score = 0; this.half = 0; this.scene = null; this.over = false; this.fresh = false; this.blink.clear(); this.stat.games++; this.start = t; if (g.score !== 0) this.fail(t, `игра началась со счёта ${g.score}`); if (g.miss.some(Boolean)) this.fail(t, "игра началась с промахами"); if (g.belts.some(l => l.length > 1 || l[0] > 1)) this.fail(t, "игра началась с кристаллами на лентах"); }
  /* крестики промахов: целые горят ровно, половинка мигает, после третьего мигают все */
  see(g, t) { const n = g.miss.reduce((a, v) => a + v, 0), lo = this.over ? 0 : Math.min(3, this.half >> 1), hi = this.over ? 3 : Math.min(3, this.half + 1 >> 1); if (n !== lo && n !== hi) this.fail(t, `крестиков ${n}, а должно быть ${lo === hi ? lo : lo + " или " + hi}`); this.blink.set(n, (this.blink.get(n) || 0) + 1); }
}
module.exports = { Player, Judge, rng, stepped };
