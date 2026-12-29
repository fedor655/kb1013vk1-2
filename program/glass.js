/* glass.js : что видно на стекле.  72 фигурки -> слова (read) и рисунок из букв (view).
   lit(i) -> 0/1, i = (строка H - 1) * 36 + группа * 4 + бит: так же нумерует их страница «Живой кристалл» */
"use strict";
const { index: I } = require("./model.js");
const L = s => s.split(" ").map(I);
/* ленты в порядке красных кнопок K1..K4: правая нижняя, правая верхняя, левая нижняя, левая верхняя; места от верхнего к краю */
const BELTS = [L("H1.o8.1 H2.o8.1 H1.o8.0 H2.o8.0 H2.o0.3"), L("H2.o7.0 H2.o8.3 H1.o8.3 H1.o8.2 H2.o8.2"), L("H1.o3.2 H1.o3.3 H2.o3.3 H2.o2.0 H1.o2.0"), L("H2.o3.0 H1.o3.0 H1.o3.1 H2.o3.1 H2.o3.2")];
const NAME = ["правая нижняя", "правая верхняя", "левая нижняя", "левая верхняя"];
const ARMS = L("H1.o1.3 H2.o1.3 H1.o1.0 H2.o1.1"), BODY = { left: I("H1.o1.1"), right: I("H2.o1.2") };
const MOUSE = { left: L("H2.o1.0 H2.o2.2 H2.o2.1 H1.o2.1"), right: L("H1.o0.3 H1.o0.1 H1.o0.2 H2.o0.2") }, BURST = { left: I("H2.o2.3"), right: I("H1.o0.0") }, SHARDS = { left: I("H1.o2.3"), right: I("H2.o0.0") };
const MISS = L("H2.o6.0 H2.o4.1 H2.o4.0"), CAT = { body: I("H2.o4.3"), up: I("H2.o4.2"), bellUp: I("H1.o4.2"), down: I("H1.o4.3") };
const WORDS = { A: I("H1.o2.2"), B: I("H2.o0.1") }, ONE = I("H1.o4.0"), COLON = I("H2.o5.0"), AM = I("H1.o4.1"), PM = I("H1.o1.2");
const strokes = g => [`H1.o${g}.1`, `H1.o${g}.0`, `H1.o${g}.3`, `H2.o${g}.3`, `H2.o${g}.2`, `H2.o${g}.1`, `H1.o${g}.2`].map(I), DIG = [5, 6, 7].map(strokes);          // a b c d e f g
const SHAPE = { abcdef: 0, bc: 1, abdeg: 2, abcdg: 3, bcfg: 4, acdfg: 5, acdefg: 6, abcf: 7, abcdefg: 8, abcdfg: 9, "": " " };
const digit = (lit, k) => { const s = DIG[k].map((i, n) => lit(i) ? "abcdefg"[n] : "").join(""); return s in SHAPE ? SHAPE[s] : "?"; };

function read(lit) {
  const on = l => l.map((i, k) => lit(i) ? k + 1 : 0).filter(Boolean), g = {}; let n = 0; for (let i = 0; i < 72; i++) n += lit(i);
  g.count = n; g.belts = BELTS.map(on); g.arms = on(ARMS).map(k => k - 1); g.body = [lit(BODY.left) ? "left" : "", lit(BODY.right) ? "right" : ""].filter(Boolean); g.tray = g.arms.length === 1 ? g.arms[0] : -1;
  g.mouse = { left: on(MOUSE.left), right: on(MOUSE.right) }; g.burst = { left: lit(BURST.left), right: lit(BURST.right) }; g.shards = { left: lit(SHARDS.left), right: lit(SHARDS.right) };
  g.miss = MISS.map(i => lit(i)); g.cat = lit(CAT.body); g.paw = { up: lit(CAT.up), bell: lit(CAT.bellUp), down: lit(CAT.down) }; g.word = (lit(WORDS.A) ? "А" : "") + (lit(WORDS.B) ? "Б" : "");
  g.one = lit(ONE); g.colon = lit(COLON); g.am = lit(AM); g.pm = lit(PM); g.digits = [0, 1, 2].map(k => digit(lit, k)); g.text = g.digits.join(""); g.score = /^ *\d+$/.test(g.text) && !g.one ? +g.text : -1;
  g.hour = g.digits[0] === " " || g.digits[0] === "?" ? -1 : g.one * 10 + g.digits[0]; g.min = /^\d\d$/.test(g.text.slice(1)) ? +g.text.slice(1) : -1; return g;
}
/* рисунок: слева и справа ленты (o — кристалл), посередине робот, внизу пол */
function view(lit) {
  const g = read(lit), b = (k, rev) => { const a = [1, 2, 3, 4, 5].map(p => g.belts[k].includes(p) ? "o" : "."); return (rev ? a.reverse() : a).join(""); }, arm = k => g.arms.includes(k), side = s => (g.burst[s] ? "*" : " ") + (g.shards[s] ? "," : " ") + [1, 2, 3, 4].map(k => g.mouse[s].includes(k) ? "m" : "_").join("");
  const top = `${g.word ? "ИГРА " + g.word : "      "}  ${g.am ? "утро " : ""}${g.pm ? "вечер " : ""}${g.one ? "1" : " "}${g.digits[0]}${g.colon ? ":" : " "}${g.digits[1]}${g.digits[2]}   промахи ${g.miss.map(v => v ? "X" : "-").join("")}  ${g.cat ? "кот " + (g.paw.up ? "лапа вверх" : "") + (g.paw.bell ? " колокольчик" : "") + (g.paw.down ? "лапа вниз" : "") : ""}`;
  return [top, `  ${b(3)} ${arm(3) ? "\\_" : "  "} ${g.body.includes("left") ? "<R" : "  "}${g.body.includes("right") ? "R>" : "  "} ${arm(1) ? "_/" : "  "} ${b(1, true)}`, `  ${b(2)} ${arm(2) ? "/_" : "  "}      ${arm(0) ? "_\\" : "  "} ${b(0, true)}`, `  ${side("left")}            ${side("right")}`].join("\n");
}
/* сочетания, которых на стекле быть не должно; [] — всё в порядке */
function wrong(g) {
  const w = [], sum = l => l.reduce((a, v) => a + (v ? 1 : 0), 0); if (g.body.length !== 1) w.push(`туловищ ${g.body.length}`); if (g.arms.length !== 1) w.push(`рук с дуршлагом ${g.arms.length}`); if (g.body.length === 1 && g.arms.some(a => (a >= 2 ? "left" : "right") !== g.body[0])) w.push("рука не с той стороны");
  if (g.digits.includes("?")) w.push("цифра не похожа на цифру"); if (g.word === "АБ") w.push("обе игры сразу"); if (g.am && g.pm) w.push("утро и вечер сразу"); if (g.mouse.left.length + g.mouse.right.length > 1) w.push("две мышки"); if (g.burst.left && g.burst.right) w.push("два разбитых сразу");
  for (const s of ["left", "right"]) { if (g.mouse[s].length && !g.shards[s]) w.push("мышка без осколков"); if (g.burst[s] && !g.shards[s]) w.push("разбитый без осколков"); if (g.burst[s] && g.mouse[s].length) w.push("мышка, пока осколки ещё летят"); } if (g.shards.left && g.shards.right) w.push("осколки с двух сторон");
  if (g.cat) { if (g.paw.up + g.paw.down !== 1) w.push("у кота лапа не там"); if (g.paw.up !== g.paw.bell) w.push("колокольчик без лапы"); } else if (g.paw.up || g.paw.bell || g.paw.down) w.push("лапа без кота");
  if (g.word) { if (g.one || g.colon || g.am || g.pm) w.push("часы поверх счёта"); if (g.score < 0) w.push(`счёт не читается: «${g.text}»`); } else { if (g.am + g.pm !== 1) w.push("нет знака утра или вечера"); if (g.hour < 1 || g.hour > 12 || g.min < 0 || g.min > 59) w.push(`не время: ${g.hour}:${g.min}`); if (g.miss.some(Boolean) || g.cat) w.push("промахи или кот на часах"); }
  if (sum(g.miss) && !(g.miss[0] >= g.miss[1] && g.miss[1] >= g.miss[2])) w.push("промахи не по порядку"); return w;
}
module.exports = { read, view, wrong, BELTS, NAME, ARMS };
