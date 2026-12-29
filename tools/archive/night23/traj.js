// node traj.js LIVEDIR ref.json [maxbits] : the browser core must go through exactly the same states as tools/swsim7 (check sums of all nets every 64 cycles)
const fs = require("fs"), path = require("path"), zlib = require("zlib"), dir = process.argv[2], R = JSON.parse(fs.readFileSync(process.argv[3])); globalThis.window = globalThis; for (const f of ["netlist", "core"]) (0, eval)(fs.readFileSync(path.join(dir, "data", f + ".js"), "utf8"));
const { Chip, b64 } = require(path.join(dir, "chip.js")); const crc32 = zlib.crc32 || (() => { const T = new Uint32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? n >>> 1 ^ 0xedb88320 : n >>> 1; return n; }); return (b, c) => { c = ~c; for (let i = 0; i < b.length; i++) c = T[(c ^ b[i]) & 255] ^ c >>> 8; return ~c >>> 0; }; })();
(async () => {
  const c = await Chip.create(window.CHIP, b64(process.env.WASM ? fs.readFileSync(process.env.WASM).toString("base64") : window.CORE)); if (process.argv[4]) c.x.max_bits(+process.argv[4]); c.refresh(); c.views(); c.val.set(new Uint8Array(b64(R.state))); c.x.set_all(); c.x.phase(0);
  const ev = R.events.slice(), rows = [0, 0], N = R.cycles; let crc = 0, k = 0, bad = 0, t = 0, at = 0, a0 = 0, d0 = 0; const P = Math.floor(N / 8 / 64) * 64;
  for (let i = 0; i < N; i += R.step) {
    while (ev.length && ev[0][0] <= i) { const [, r, v] = ev.shift(); rows[r] = v; } c.x.rows(rows[0], rows[1]); const t1 = performance.now(); c.run(R.step); t += performance.now() - t1; c.refresh(); if (c.val.buffer !== c.x.memory.buffer) c.views(); crc = crc32(c.val, crc);
    if ((i + R.step) % 65536 === 0) { const s = (crc >>> 0).toString(16).padStart(8, "0"); if (s !== R.sums[k++]) { console.log("DIFFERENT at cycle", i + R.step, s, R.sums[k - 1]); process.exit(1); } }
    if ((i + R.step) % P === 0) { const a = c.x.asked(), d = c.x.computed(), n = i + R.step - at; console.log(`cycle ${i + R.step}: ${Math.round(n / t * 1000)} c/s, asked ${((a - a0) / n).toFixed(0)}, computed ${((d - d0) / n).toFixed(2)}, memory ${(c.x.memory.buffer.byteLength / 1e6).toFixed(0)} MB`); a0 = a; d0 = d; at = i + R.step; t = 0; }
  }
  console.log("the same as the native core at all", k, "check points; unsettled", c.x.unsettled());
})();
