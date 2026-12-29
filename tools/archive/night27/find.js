// which wires hold the return address (the register the calls save the place into)?  every wire is compared with every bit of the stack of the model over many moments
const { load, Exam, fold } = require("./lab.js"), { make } = require("./gen.js"), fs = require("fs");
(async () => {
  let S = null, M = 0; const W = 11; 
  for (let s = 1; s <= 30; s++) { const p = make(s, { undo: 60 }), c = await load(p), e = new Exam(c, p.rom, p.K); if (!S) S = Array.from({ length: W }, () => new Int32Array(c.n)); let prev = -1, dirty = 0; for (let i = 0; i < p.cyc + 300; i++) { if (e.step()) break; if (e.state !== "ok") continue; if (!e.r.rsub) { dirty = 0; prev = -1; continue; } if ((e.r.op & 0xf0) === 0x70) dirty = 1; if (dirty) continue; const st = e.r.stack; if (st !== prev) { prev = st; continue; } c.refresh(); M++; for (let b = 0; b < W; b++) { const v = st >> b & 1, q = S[b]; for (let n = 0; n < c.n; n++) if (c.val[n] === v) q[n]++; } } }
  const out = {}; for (let b = 0; b < W; b++) { const l = [...S[b]].map((v, n) => [Math.max(v, M - v) / M, n, v > M - v ? "=" : "!"]).sort((x, y) => y[0] - x[0]).slice(0, 8); out[b] = l; console.log("bit", b, l.map(([f, n, k]) => `${k}${n} ${(100 * f).toFixed(1)}%`).join("  ")); } console.log("moments", M); fs.writeFileSync("stackwires.json", JSON.stringify(out));
})();
