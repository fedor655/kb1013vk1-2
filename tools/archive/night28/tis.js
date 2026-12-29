// tis.js seed : what happens round the difference at TIS in the factory test mode (the second is over at the very moment of the command)
const L = require("../night27/lab.js"), { HEAD, NID, NOT, create, headFor, Exam, SM5X } = L, { make, KEYS } = require("../night27/gen.js"), { PADS, bitOf } = require("../night27/tmode.js"); const pads = Array(8); for (const p in PADS) pads[bitOf[p]] = NID.get(+p);
(async () => {
  const s = +process.argv[2], p = make(s, { undo: 1500, Model: SM5X }), inside = make(s + 5000, { undo: 20, Model: SM5X }).rom, c = await create(headFor(inside), pads), st = c.first.slice(), k = HEAD.reg.ramkey; HEAD.reg.ram.forEach((l, i) => { const v = p.ram[KEYS.indexOf(k[i])]; l.forEach((w, b) => { st[w] = v >> b & 1; st[NOT[i][b]] = 1 - (v >> b & 1); }); }); c.first = st; for (const w of pads) c.x.drive(w, 1); c.power();
  const e = new Exam(c, p.rom, p.K); e.pins = p.pins; if (p.sleeps) e.end = p.cyc; const x = c.x, g = HEAD.reg; let w = null, i = 0; const log = []; let row;
  e.feed = () => { row = []; for (let z = 0; z < 4; z++) { if (z === 1) { const v = e.asleep ? 0 : p.rom[e.addr === undefined ? 0x3c0 : e.addr]; for (let b = 0; b < 8; b++) x.drive(pads[b], 1 - (v >> b & 1)); } x.step_quarter(); row.push(g.dv.map(n => x.get(n)).reverse().join("") + "/" + (1 - x.get(g.gm))); } };
  for (; i < p.cyc + 900 && !w; i++) { w = e.step(); if (e.state === "wait") e.look(); if (e.r) log.push(`${e.cyc} ${(e.addr || 0).toString(16)}:${(e.ir || 0).toString(16).padStart(2, "0")} dv/flag by quarters ${row.join(" ")} | model flag ${e.r.gamma} fell ${e.fell} tf ${e.tf} skip chip ${e.skp} model ${e.r.skip}`); }
  let pf = ""; const out = []; for (const l of log) { const f = [...l.matchAll(/(\d{4})\/(\d)/g)].map(q => q[1][0] + q[2]).join(" "), m = l.match(/model flag (\d) fell (\w+) tf (-?\d+)/).slice(1).join(), k = f + m; if (k !== pf || /:(65|58) /.test(l)) out.push(l); pf = k; }
  console.log(out.slice(-40).join("\n")); console.log(w && w.text);
})();
