/* node break.js x y [short]  или  node break.js 5307 [short] : испытание удалением транзистора. Из схемы удаляется один транзистор, затем она выполняет четыре случайные программы;
   для каждой выводится первое расхождение с эталонной моделью процессора. С параметром short транзистор не удаляется, а остаётся постоянно открытым.
   x y — координаты, 5307 — номер (id); то и другое указано в netlist/transistors.csv */
"use strict";
const fs = require("fs"), path = require("path"), { bench, D } = require("./lab.js"), { make } = require("./random-program.js"), a = process.argv.slice(2), n = a.map(Number).filter(v => !isNaN(v)), short = a.includes("short");
if (!n.length) { console.log("Использование: node break.js x y [short]  или  node break.js id [short]. Координаты и номера указаны в netlist/transistors.csv"); process.exit(1); }
const T = fs.readFileSync(path.join(__dirname, "..", "netlist", "transistors.csv"), "utf8").trim().split("\n").slice(1).map(l => l.trim().split(",")), far = q => (q[2] - n[0]) ** 2 + (q[3] - n[1]) ** 2, row = n.length > 1 ? T.reduce((b, q) => far(q) < far(b) ? q : b) : T.find(q => +q[0] === n[0]);
if (!row || row[10] === "program") { console.log(row ? `Транзистор ${row[0]} хранит бит памяти программ. В проверочных программах на этих местах записаны другие биты, поэтому его удаление здесь не проверяется.` : `Транзистора ${n[0]} в netlist/transistors.csv нет.`); process.exit(1); }
const t = T.filter(q => q[10] !== "program").indexOf(row);                                                                // в модели те же транзисторы в том же порядке, транзисторы памяти программ стоят после них
(async () => {
  console.log(`транзистор ${row[0]}: тип ${D.type[t] ? "n" : "p"}, координаты (${row[2]}, ${row[3]}), цепь затвора ${D.netid[D.gate[t]]}, цепи истока и стока ${D.netid[D.a[t]]} и ${D.netid[D.b[t]]}`);
  for (const s of [1, 3, 4, 5]) { const p = make(s), b = await bench(p.rom, { ram: p.ram, K: p.K, pins: p.pins }); b.c.cut(t, short ? 2 : 1); const w = b.run(p.cycles + 200); console.log(`программа ${s}: ` + (w ? `расхождение (команд ${b.n}, тактов ${b.cyc}): ${w.kind} — ${w.text}` : b.state === "ok" ? "расхождений нет" : "выполнение программы не начинается")); }
})();
