// the live check of the page in Node: node chk.js core.wasm cycles seed [cut=transistor[:mode]@cycle]
const fs = require("fs"), P = "D:/kb1013vk1-2/live/"; global.window = global; require(P + "data/netlist.js"); require(P + "data/rom.js"); const { Chip } = require(P + "chip.js"), { Check } = require(P + "ref.js");
const BTN = { time: [1, 1], gameb: [1, 2], gamea: [1, 4], alarm: [1, 8], rd: [0, 1], ru: [0, 2], ld: [0, 4], lu: [0, 8] }, names = Object.keys(BTN), wt = { ru: 10, rd: 10, lu: 10, ld: 10, gamea: 2, gameb: 2, time: 1, alarm: 1 };
(async () => {
  const c = await Chip.create(window.CHIP, fs.readFileSync(process.argv[2])), x = c.x, N = +process.argv[3]; let seed = +process.argv[4] || 1; const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff; const pick = () => { let q = rnd() * 46; for (const n in wt) if ((q -= wt[n]) < 0) return n; return "ru"; };
  c.power(); const k = new Check(c, new Uint8Array(Buffer.from(window.ROM, "base64"))); const rows = [0, 0]; let next = 12000, held = null, presses = 0, bad = null; const cutArg = (process.argv[5] || "").match(/cut=(\d+)(?::(\d))?@(\d+)/); const t0 = Date.now(); let i = 0;
  for (; i < N && !bad; i++) {
    if (cutArg && i === +cutArg[3]) x.cut(+cutArg[1], +(cutArg[2] || 1));
    if (i >= next) { if (held) { const [r, b] = BTN[held]; rows[r] &= ~b; held = null; next = i + 200 + rnd() * 8800 | 0; } else { held = pick(); const [r, b] = BTN[held]; rows[r] |= b; presses++; next = i + 1500 + rnd() * 7500 | 0; } x.rows(rows[0], rows[1]); }
    x.step_cycle(); bad = k.cycle(rows[0], rows[1]);
  }
  console.log(k.state, "cycles", i, "commands", k.n, "memory", k.mem, "screen", k.disp, "woke", k.woke, "presses", presses, Math.round(i / (Date.now() - t0)), "k/s", bad ? JSON.stringify(bad) + (cutArg ? " | " + (bad.cyc - cutArg[3] + (i - bad.cyc)) + " cycles after the cut" : "") : "", "unsettled", x.unsettled());
})();
