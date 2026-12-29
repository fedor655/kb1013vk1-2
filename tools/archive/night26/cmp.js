// the browser core with the same transistor broken must go wrong at the same cycle as the native program
const fs = require("fs"), P = "D:/kb1013vk1-2/live/"; global.window = global; require(P + "data/netlist.js"); const { Chip } = require(P + "chip.js");
(async () => {
  const c = await Chip.create(window.CHIP, fs.readFileSync(process.argv[2])), x = c.x, r = c.head.reg; c.power(); c.run(8100); c.refresh(); const snap = c.val.slice(); const sc = fs.readFileSync("scen_e.bin"), N = sc.readInt32LE(0), rows = sc.subarray(8, 8 + 2 * N);
  const prog = () => { let v = 0; r.pl.forEach((n, i) => { v |= (1 - x.get(n)) << i; }); r.pg.forEach((n, i) => { v |= x.get(n) << 6 + i; }); r.ir.forEach((n, i) => { v |= x.get(n) << 11 + i; }); return v | x.get(c.io[13]) << 19 | x.get(c.io[14]) << 20; };
  const start = () => { if (c.val.buffer !== x.memory.buffer) c.views(); for (let i = 0; i < 4; i++) x.drive(c.io[4 + i], 0); x.drive(c.io[0], 0); c.val.set(snap); x.set_all(); x.phase(0); x.rows(0, 0); };
  const run = (ref, n) => { const o = ref ? null : []; for (let i = 0; i < n; i++) { x.rows(rows[2 * i], rows[2 * i + 1]); x.run(1); const p = prog(); if (ref) { if (p !== ref[i]) return i; } else o.push(p); } return ref ? -1 : o; };
  start(); const ref = run(null, N); start(); console.log("the same chip twice:", run(ref, N)); const nat = m => Object.fromEntries(fs.readFileSync(`try_e_out${m}.txt`, "utf8").trim().split("\n").map(l => { const [t, , at, k] = l.split(" "); return [t, [+at, k]]; })); let same = 0, all = 0, bad = [];
  for (const m of [1, 2]) { const n = nat(m); for (const t in n) { if (n[t][1] !== "program" && n[t][1] !== "none") continue; start(); x.cut(+t, m); x.settle(6000); start(); const at = run(ref, n[t][0] < 0 ? 6000 : Math.min(N, n[t][0] + 50)); x.cut(+t, 0); all++; if (at === n[t][0]) same++; else bad.push([m, t, n[t], at]); } }
  start(); console.log("repaired chip:", run(ref, N), "| broken transistors compared", all, "same cycle", same, JSON.stringify(bad).slice(0, 600));
})();
