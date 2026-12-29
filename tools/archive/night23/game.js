// speed of the WebAssembly core while the game is being played: node game.js LIVEDIR CYCLES
const fs = require("fs"), path = require("path"), dir = process.argv[2], N = +process.argv[3]; globalThis.window = globalThis; for (const f of ["netlist", "core"]) eval(fs.readFileSync(path.join(dir, "data", f + ".js"), "utf8"));
const { Chip, b64 } = require(path.join(dir, "chip.js")); (async () => {
  const c = await Chip.create(window.CHIP, b64(window.CORE)); c.power(); let seed = 5, held = 0, row = 0; const rnd = n => (seed = (seed * 1103515245 + 12345) & 0x7fffffff, (seed >> 8) % n); let t = performance.now(), a0 = 0, d0 = 0;
  for (let k = 0; k < N; k += 256) {
    if (k === 40960) c.x.rows(0, 4); if (k === 48128) c.x.rows(0, 0); if (k > 60000 && k % 8192 === 0) c.x.rows(1 << rnd(4), 0); if (k > 60000 && k % 8192 === 4096) c.x.rows(0, 0); if (k > 60000 && k % 655360 === 1024) c.x.rows(0, 4); 
    c.run(256); if ((k + 256) % 131072 === 0) { const q = performance.now(), a = c.x.asked(), d = c.x.computed(); console.log(`cycle ${k + 256}: ${Math.round(131072e3 / (q - t))} c/s, asked ${((a - a0) / 131072).toFixed(0)}, computed ${((d - d0) / 131072).toFixed(1)} per cycle, asleep ${c.asleep()}, ram ${c.ram().map(v => v.toString(16)).join("").slice(0, 16)}`); t = q; a0 = a; d0 = d; }
  } })();
