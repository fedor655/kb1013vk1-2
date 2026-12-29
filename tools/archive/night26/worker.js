// the worker of the page itself in Node (messages instead of a window): long run with a player, the check and the picture included
const fs = require("fs"), P = "D:/kb1013vk1-2/live/"; global.window = global; require(P + "data/netlist.js"); require(P + "data/rom.js"); require(P + "data/names.js"); const { chipLib, Chip } = require(P + "chip.js"), { refLib, Check } = require(P + "ref.js");
const BTN = { time: [1, 1], gameb: [1, 2], gamea: [1, 4], alarm: [1, 8], rd: [0, 1], ru: [0, 2], ld: [0, 4], lu: [0, 8] }, wt = { ru: 10, rd: 10, lu: 10, ld: 10, gamea: 2, gameb: 2, time: 1, alarm: 1 };
(async () => {
  const c = await Chip.create(window.CHIP, fs.readFileSync(P + "core.wasm")), x = c.x, N = +process.argv[2]; let seed = +process.argv[3] || 1; const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff, pick = () => { let q = rnd() * 46; for (const n in wt) if ((q -= wt[n]) < 0) return n; return "ru"; };
  c.power(); const k = new Check(c, new Uint8Array(Buffer.from(window.ROM, "base64"))), rows = [0, 0]; let next = 12000, held = null, from = 0, bad = null; const lp = new Float32Array(72), shade = new Uint8Array(72); const cut = (process.argv[4] || "").match(/(\d+)@(\d+)/); let i = 0, half = 0;
  for (; i < N && !bad; i++) {
    if (cut && i === +cut[2]) c.cut(+cut[1], 1); if (i >= next) { if (held) { const [r, b] = BTN[held]; rows[r] &= ~b; held = null; next = i + 60 + rnd() * 9000 | 0; } else { held = pick(); const [r, b] = BTN[held]; rows[r] |= b; next = i + 300 + rnd() * 6000 | 0; } x.rows(rows[0], rows[1]); }
    x.step_cycle(); bad = k.cycle(rows[0], rows[1]); if (i - from >= 256) { const v = c.lcd(), q = 1 - Math.exp(-(i - from) / 900); from = i; for (let j = 0; j < 72; j++) { lp[j] += (v[j] - lp[j]) * q; const z = Math.max(0, Math.min(1, (lp[j] - .3) / .4)); shade[j] = Math.round(255 * z * z * (3 - 2 * z)); } bad = bad || k.picture(shade); }
  }
  console.log(k.state, "cycles", i, "commands", k.n, "memory", k.mem, "registers of the screen", k.disp, "pictures", k.pics, "woke", k.woke, "sounds", k.sounds, bad ? JSON.stringify(bad) : "");
})();
