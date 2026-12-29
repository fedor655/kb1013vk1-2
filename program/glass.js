/* glass.js : значение 72 фигурок стекла.
     read(lit)     картинка словами: лотки, волк, корзина, цыплята, промахи, заяц, цифры и знаки
     screen(g)     какой это экран: "проверка", "часы", "будильник", "рекорд" или "игра" (к ней относится и итог игры)
     wrong(g)      недопустимые сочетания фигурок; пустой список — картинка правильна
     compose(what) обратное действие: список из 72 нулей и единиц по описанию картинки
     view(lit)     рисунок из букв
   lit(i) -> 0/1, i = (ряд H - 1) * 36 + группа * 4 + бит: та же нумерация, что на странице модели.
   Лотки нумеруются в порядке красных кнопок K1-K4: 0 — правый нижний, 1 — правый верхний, 2 — левый нижний, 3 — левый верхний. */
"use strict";
const { index: I } = require("./model.js");
const L = s => s.split(" ").map(I);
/* места лотка перечислены от верхнего к крайнему */
const CHUTES = [L("H1.o8.1 H2.o8.1 H1.o8.0 H2.o8.0 H2.o0.3"), L("H2.o7.0 H2.o8.3 H1.o8.3 H1.o8.2 H2.o8.2"), L("H1.o3.2 H1.o3.3 H2.o3.3 H2.o2.0 H1.o2.0"), L("H2.o3.0 H1.o3.0 H1.o3.1 H2.o3.1 H2.o3.2")];
const NAME = ["правый нижний", "правый верхний", "левый нижний", "левый верхний"];
const ARMS = L("H1.o1.3 H2.o1.3 H1.o1.0 H2.o1.1"), BODY = { left: I("H1.o1.1"), right: I("H2.o1.2") };
const CHICK = { left: L("H2.o1.0 H2.o2.2 H2.o2.1 H1.o2.1"), right: L("H1.o0.3 H1.o0.1 H1.o0.2 H2.o0.2") }, BROKEN = { left: I("H2.o2.3"), right: I("H1.o0.0") }, SHELL = { left: I("H1.o2.3"), right: I("H2.o0.0") };
const MISS = L("H2.o6.0 H2.o4.1 H2.o4.0"), HARE = { body: I("H2.o4.3"), up: I("H2.o4.2"), bell: I("H1.o4.2"), down: I("H1.o4.3") };
const WORDS = { "А": I("H1.o2.2"), "Б": I("H2.o0.1") }, ONE = I("H1.o4.0"), COLON = I("H2.o5.0"), AM = I("H1.o4.1"), PM = I("H1.o1.2");
const strokes = g => [`H1.o${g}.1`, `H1.o${g}.0`, `H1.o${g}.3`, `H2.o${g}.3`, `H2.o${g}.2`, `H2.o${g}.1`, `H1.o${g}.2`].map(I), DIG = [5, 6, 7].map(strokes);          // черты цифры a b c d e f g
const SHAPE = { abcdef: 0, bc: 1, abdeg: 2, abcdg: 3, bcfg: 4, acdfg: 5, acdefg: 6, abcf: 7, abcdefg: 8, abcdfg: 9, "": " " }, STROKES = Object.fromEntries(Object.entries(SHAPE).map(([k, v]) => [v, k]));
const digit = (lit, k) => { const s = DIG[k].map((i, n) => lit(i) ? "abcdefg"[n] : "").join(""); return s in SHAPE ? SHAPE[s] : "?"; };

function read(lit) {
  const on = l => l.map((i, k) => lit(i) ? k + 1 : 0).filter(Boolean), g = {}; let n = 0; for (let i = 0; i < 72; i++) n += lit(i);
  g.count = n; g.chutes = CHUTES.map(on); g.arms = on(ARMS).map(k => k - 1); g.body = [lit(BODY.left) ? "left" : "", lit(BODY.right) ? "right" : ""].filter(Boolean); g.basket = g.arms.length === 1 ? g.arms[0] : -1;
  g.chick = { left: on(CHICK.left), right: on(CHICK.right) }; g.broken = { left: lit(BROKEN.left), right: lit(BROKEN.right) }; g.shell = { left: lit(SHELL.left), right: lit(SHELL.right) };
  g.miss = MISS.map(i => lit(i)); g.hare = lit(HARE.body); g.paw = { up: lit(HARE.up), down: lit(HARE.down) }; g.bell = lit(HARE.bell); g.word = (lit(WORDS["А"]) ? "А" : "") + (lit(WORDS["Б"]) ? "Б" : "");
  g.one = lit(ONE); g.colon = lit(COLON); g.am = lit(AM); g.pm = lit(PM); g.digits = [0, 1, 2].map(k => digit(lit, k)); g.text = g.digits.join(""); g.score = /^ *\d+$/.test(g.text) && !g.one ? +g.text : -1;
  g.hour = g.digits[0] === " " || g.digits[0] === "?" ? -1 : g.one * 10 + g.digits[0]; g.min = /^\d\d$/.test(g.text.slice(1)) ? +g.text.slice(1) : -1; return g;
}
const screen = g => g.count === 72 ? "проверка" : g.word ? (g.body.length || g.arms.length ? "игра" : "рекорд") : g.body.length || g.arms.length ? "часы" : "будильник";

/* описание картинки -> 72 значения.  what: word, digits (три знака), one, colon, am, pm, basket (номер лотка), hare, paw ("up" или "down"), bell, miss (сколько промахов видно) */
function compose(what) {
  const v = new Uint8Array(72), on = i => { v[i] = 1; }; if (what.word) on(WORDS[what.word]); String(what.digits).padStart(3, " ").split("").forEach((c, k) => STROKES[c === " " ? " " : +c].split("").forEach(s => on(DIG[k]["abcdefg".indexOf(s)])));
  if (what.one) on(ONE); if (what.colon) on(COLON); if (what.am) on(AM); if (what.pm) on(PM); if (what.basket >= 0) { on(ARMS[what.basket]); on(what.basket >= 2 ? BODY.left : BODY.right); }
  if (what.hare) on(HARE.body); if (what.paw) on(HARE[what.paw]); if (what.bell) on(HARE.bell); for (let k = 0; k < (what.miss || 0); k++) on(MISS[k]); return v;
}

/* рисунок: слева и справа лотки (o — яйцо), посередине волк, внизу разбитые яйца (*), скорлупа (,) и цыплята (ц) */
function view(lit) {
  const g = read(lit), row = (k, rev) => { const a = [1, 2, 3, 4, 5].map(p => g.chutes[k].includes(p) ? "o" : "."); return (rev ? a.reverse() : a).join(""); }, arm = k => g.arms.includes(k), side = s => (g.broken[s] ? "*" : " ") + (g.shell[s] ? "," : " ") + [1, 2, 3, 4].map(k => g.chick[s].includes(k) ? "ц" : "_").join("");
  const top = `${g.word ? "ИГРА " + g.word : "      "}  ${g.am ? "до полудня " : ""}${g.pm ? "после полудня " : ""}${g.one ? "1" : " "}${g.digits[0]}${g.colon ? ":" : " "}${g.digits[1]}${g.digits[2]}   промахи ${g.miss.map(v => v ? "X" : "-").join("")}  ${g.hare ? "заяц " : ""}${g.paw.up ? "лапа вверх " : ""}${g.paw.down ? "лапа вниз " : ""}${g.bell ? "колокольчик" : ""}`;
  return [top, `  ${row(3)} ${arm(3) ? "\\_" : "  "} ${g.body.includes("left") ? "<В" : "  "}${g.body.includes("right") ? "В>" : "  "} ${arm(1) ? "_/" : "  "} ${row(1, true)}`, `  ${row(2)} ${arm(2) ? "/_" : "  "}      ${arm(0) ? "_\\" : "  "} ${row(0, true)}`, `  ${side("left")}            ${side("right")}`].join("\n");
}

/* сочетания, которых на стекле быть не должно */
function wrong(g) {
  const w = [], sum = l => l.reduce((a, v) => a + (v ? 1 : 0), 0), what = screen(g), eggs = sum(g.chutes.map(l => l.length)), scene = g.chick.left.length + g.chick.right.length + g.broken.left + g.broken.right + g.shell.left + g.shell.right; if (what === "проверка") return w;
  if (g.digits.includes("?")) w.push("цифра не читается"); if (g.word === "АБ") w.push("надписи обеих игр сразу"); if (g.am && g.pm) w.push("оба знака полудня сразу");
  if (what === "игра" || what === "часы") {
    if (g.body.length !== 1) w.push(`фигур волка ${g.body.length}`); if (g.arms.length !== 1) w.push(`корзин ${g.arms.length}`); if (g.body.length === 1 && g.arms.some(a => (a >= 2 ? "left" : "right") !== g.body[0])) w.push("корзина не с той стороны");
    if (g.hare && g.paw.up + g.paw.down !== 1) w.push("у зайца не одна лапа"); if (!g.hare && (g.paw.up || g.paw.down)) w.push("лапа без зайца"); if (g.hare && g.paw.up !== g.bell) w.push("колокольчик не при поднятой лапе");
  } else if (g.hare || g.paw.up || g.paw.down) w.push("заяц на экране без волка");
  if (g.word) { if (g.one || g.colon || g.am || g.pm) w.push("знаки часов при счёте"); if (g.score < 0) w.push(`счёт не читается: «${g.text}»`); if (g.score >= 0 && g.text !== String(g.score).padStart(3, " ")) w.push(`нули перед счётом: «${g.text}»`); if (g.bell && !g.hare) w.push("колокольчик без зайца при счёте"); }
  else { if (g.am + g.pm !== 1) w.push("нет знака полудня"); if (g.hour < 1 || g.hour > 12 || g.min < 0 || g.min > 59) w.push(`не время: ${g.hour}:${g.min}`); if (what === "часы" && !g.arms.includes(1) && !g.arms.includes(3)) w.push("на часах корзина опущена"); if (what === "будильник" && !g.colon) w.push("нет двоеточия при времени будильника"); }
  if (what !== "игра") { if (eggs) w.push("яйца вне игры"); if (scene) w.push("цыплёнок или скорлупа вне игры"); if (sum(g.miss)) w.push("промахи вне игры"); }
  if (g.chick.left.length + g.chick.right.length > 1) w.push("два цыплёнка"); if (g.broken.left && g.broken.right) w.push("два разбитых яйца"); if (g.shell.left && g.shell.right) w.push("скорлупа с двух сторон");
  for (const s of ["left", "right"]) { if (g.chick[s].length && !g.shell[s]) w.push("цыплёнок без скорлупы"); if (g.broken[s] && !g.shell[s]) w.push("разбитое яйцо без скорлупы"); if (g.broken[s] && g.chick[s].length) w.push("цыплёнок рядом с целой картинкой разбитого яйца"); }
  if (!(g.miss[0] >= g.miss[1] && g.miss[1] >= g.miss[2])) w.push("промахи не по порядку"); return w;
}
module.exports = { read, view, wrong, screen, compose, CHUTES, NAME, ARMS };
