/* node break.js x y [short]  or  node break.js 5307 [short] : takes one transistor out of the chip (or burns it through) and tells what goes wrong first.
   x y = its place, 5307 = its number (id), both as in netlist/transistors.csv */
"use strict";
const fs = require("fs"), path = require("path"), { bench, D } = require("./lab.js"), { make } = require("./random-program.js"), a = process.argv.slice(2), n = a.map(Number).filter(v => !isNaN(v)), short = a.includes("short");
if (!n.length) { console.log("node break.js x y [short]  or  node break.js id [short], see netlist/transistors.csv"); process.exit(1); }
const T = fs.readFileSync(path.join(__dirname, "..", "netlist", "transistors.csv"), "utf8").trim().split("\n").slice(1).map(l => l.trim().split(",")), far = q => (q[2] - n[0]) ** 2 + (q[3] - n[1]) ** 2, row = n.length > 1 ? T.reduce((b, q) => far(q) < far(b) ? q : b) : T.find(q => +q[0] === n[0]);
if (!row || row[10] === "program") { console.log(row ? `transistor ${row[0]} is a bit of the program memory; the four test programs have other bits there, so it cannot be tried here` : `there is no transistor ${n[0]} in netlist/transistors.csv`); process.exit(1); }
const t = T.filter(q => q[10] !== "program").indexOf(row);                                                                // the simulator has the same transistors in the same order, the program memory after them
(async () => {
  console.log(`transistor ${row[0]}: ${D.type[t] ? "n" : "p"} at (${row[2]}, ${row[3]}), gate on wire ${D.netid[D.gate[t]]}, between wires ${D.netid[D.a[t]]} and ${D.netid[D.b[t]]}`);
  for (const s of [1, 3, 4, 5]) { const p = make(s), b = await bench(p.rom, { ram: p.ram, K: p.K, pins: p.pins }); b.c.cut(t, short ? 2 : 1); const w = b.run(p.cycles + 200); console.log(`program ${s}: ` + (w ? `after ${b.n} commands, ${b.cyc} cycles: ${w.kind} - ${w.text}` : b.state === "ok" ? "nothing noticed" : "the chip does not start")); }
})();
