/* speed.js : processor time per machine cycle of the old core (core_before.wasm) and the new one (core.wasm), in turns on the same stretch of the game.

   node speed.js [ROUNDS] [a.wasm b.wasm ...]      ROUNDS = 12;  LEN=cycles of one slice (2000), WARM=cycles before the first slice (20 000), NET=another netlist file

   Every core plays the same game with the same buttons.  A round gives every core one slice of the same cycles; who begins changes from round to round.  What counts is the time the processor spent on this process
   (process.cpuUsage), not the time on the clock, because other programs load the computer; they still make the slices slower (shared caches, two threads on one core), so the median and the worst slice are shown as well.
   The comparison that counts is "times as fast": the median over the rounds of (old slice : new slice). */
const fs = require("fs"), path = require("path"), D = __dirname + "/"; global.window = global; require(path.resolve(process.env.NET || D + "frozen/tools/dbg/night27/netn/data/netlist.js")); const { Chip } = require(D + "frozen/live/chip.js");
const args = process.argv.slice(2), R = /^\d+$/.test(args[0]) ? +args.shift() : 12, files = args.length ? args : [D + "core_before.wasm", D + "core.wasm"], LEN = +process.env.LEN || 2000, WARM = +process.env.WARM || 20000;
const cpu = () => { const a = process.cpuUsage(); return a.user + a.system; }, rng = s => n => (s = Math.imul(s, 1103515245) + 12345 & 0x7fffffff) % n, at = (a, p) => { a = a.slice().sort((x, y) => x - y); return a[Math.min(a.length - 1, Math.floor(p * a.length))]; }, sum = a => a.reduce((x, y) => x + y, 0);
(async () => {
  const C = [];
  for (const f of files) {
    let a = cpu(); const c = await Chip.create(window.CHIP, fs.readFileSync(f)), x = c.x, r = rng(5), S = { f: path.basename(f), x, w: [], build: cpu() - a }; let left = 0, on = 0;
    S.play = n => { while (n) { if (!left) { on ^= 1; left = on ? 600 : 400; x.rows(on ? 1 << r(4) : 0, 0); } const m = Math.min(n, left); x.run(m); n -= m; left -= m; } };
    a = cpu(); c.power(); x.run(9000); for (const [p, q] of [[0, 1], [0, 2]]) { x.rows(p, q); x.run(1500); x.rows(0, 0); x.run(1500); } S.play(WARM - 15000); S.learn = cpu() - a; C.push(S);
  }
  for (const S of C) { S.a0 = S.x.asked(); S.c0 = S.x.computed(); }
  for (let i = 0; i < R; i++) for (let j = 0; j < C.length; j++) { const S = C[(i + j) % C.length], a = cpu(); S.play(LEN); S.w.push((cpu() - a) / LEN); }
  const n = R * LEN, o = C[0], pad = (v, k, d = 1) => v.toFixed(d).padStart(k);
  console.log(`${R} rounds of ${LEN} cycles each after ${WARM} cycles; microseconds of the processor per cycle (the real chip: 61.0)\n${"".padEnd(18)}  best  median   worst | times as fast as ${o.f}: median of the rounds, all rounds together, best to best | cutting into islands  first ${WARM} cycles  memory | looks, full walks per cycle`);
  for (const S of C) console.log(`${S.f.padEnd(18)}${pad(at(S.w, 0), 6)}${pad(at(S.w, .5), 8)}${pad(at(S.w, 1), 8)} | ${pad(at(S.w.map((v, i) => o.w[i] / v), .5), 5, 2)} ${pad(sum(o.w) / sum(S.w), 5, 2)} ${pad(at(o.w, 0) / at(S.w, 0), 5, 2)} | ${pad(S.build / 1e6, 5, 2)} s ${pad(S.learn / 1e6, 6, 2)} s ${pad(S.x.memory.buffer.byteLength / 1e6, 6)} MB | ${pad((S.x.asked() - S.a0) / n, 6)} ${pad((S.x.computed() - S.c0) / n, 6, 2)}`);
  let same = true; const v = C.map(S => { const p = S.x.vals(); return Buffer.from(S.x.memory.buffer, p, window.CHIP.n); }); for (const b of v) same = same && !v[0].compare(b); console.log(same ? "all cores ended with the same values on all wires" : "THE CORES ENDED WITH DIFFERENT VALUES"); process.exit(same ? 0 : 1);
})();
