// TESTNET=1 node exam3.js from to [lines] [q] : the exam in the factory test mode.  Inside the chip lies one program, through the pads comes another one, and the chip must carry out the one from outside
const L = require("./lab.js"), { HEAD, NID, NOT, create, headFor, Exam, SM5X, fold } = L, { make, KEYS, rng } = require("./gen.js"), { PADS, bitOf } = require("./tmode.js"); const pads = Array(8); for (const p in PADS) pads[bitOf[p]] = NID.get(+p);
(async () => {
  let bad = 0, n = 0, cyc = 0; const t0 = Date.now(), [from, to, lines = 9] = process.argv.slice(2).map(Number), q = process.argv.includes("q");
  for (let s = from; s <= to; s++) {
    const p = make(s, { undo: 1500, Model: SM5X }), inside = make(s + 5000, { undo: 20, Model: SM5X }).rom, c = await create(headFor(inside), pads), st = c.first.slice(), k = HEAD.reg.ramkey; HEAD.reg.ram.forEach((l, i) => { const v = p.ram[KEYS.indexOf(k[i])]; l.forEach((w, b) => { st[w] = v >> b & 1; st[NOT[i][b]] = 1 - (v >> b & 1); }); }); if (process.env.RAND) { const r = rng(s * 97 + 5); for (let w = 0; w < st.length; w++) st[w] = r(2); } c.first = st; for (const w of pads) c.x.drive(w, 1); c.power();
    const e = new Exam(c, p.rom, p.K); e.pins = p.pins; if (p.sleeps) e.end = p.cyc; const x = c.x; let w = null, i = 0; const ext = p.rom;
    const run = () => { for (let z = 0; z < 4; z++) { if (z === 1) { const v = e.asleep ? 0 : ext[e.addr === undefined ? 0x3c0 : e.addr]; for (let b = 0; b < 8; b++) x.drive(pads[b], 1 - (v >> b & 1)); } x.step_quarter(); } };
    e.feed = run;
    for (; i < p.cyc + 900 && !w; i++) { w = e.step(); if (e.state === "wait") e.look(); if (e.asleep && !e.at0) e.at0 = i; if (e.at0 && i > e.at0 + 60) break; } n += e.n; cyc += i;
    if (w || e.state !== "ok") { bad++; console.log(`program ${s}: DIFFERENCE after ${e.n} commands (${i} cycles, state ${e.state}): ${w ? w.kind + ": " + w.text : ""}; chip at ${(e.addr || 0).toString(16)}:${(e.ir || 0).toString(16)}`); if (w) console.log(e.log.slice(-lines).map(l => "    " + l).join("\n")); }
    else if (!q) console.log(`program ${s} from outside: no difference, ${e.n} commands, places ${e.cov.size} (walk ${p.covered}), memory checks ${e.mem}, unsettled ${x.unsettled()}`);
  }
  console.log("test mode: programs", to - from + 1, "with a difference", bad, "| commands", n, "cycles", cyc, "|", ((Date.now() - t0) / 1000).toFixed(0) + " s");
})();
