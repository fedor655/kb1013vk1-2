// does the memory live through falling asleep?   every address of the memory, several contents, several commands right before CEND
const { load, HEAD } = require("./lab.js"), { RING, KEYS, rng } = require("./gen.js"), g = HEAD.reg; const rd = c => { c.refresh(); return g.ram.map(l => l.reduce((a, n, b) => a | c.val[n] << b, 0)); }, order = g.ramkey;
(async () => {
  const r = rng(+(process.env.ALL || 77)); let tests = 0, lost = {}, where = {};
  for (const [name, pre] of [["LBL CEND", []], ["LBL COMA CEND", [0x0a]], ["LBL LDA 0 CEND", [0x18]], ["LBL SKIP SKIP CEND", [0, 0]]]) for (const bank of (process.env.ALL ? [0, 1, 2, 3, 4] : [0, 3, 4])) for (let l = 0; l < 13; l++) {
    const rom = new Uint8Array(0x740); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; [0x68, 0x66, 0x5f, 0x00, 0x68, 0x00, 0x65, 0x58, 0x00, 0x5f, bank << 4 | l, ...pre, 0x5e, 0x00].forEach((v, i) => { rom[15 << 6 | RING[i]] = v; });
    const ram = Array.from({ length: 65 }, () => r(16)); const c = await load({ rom, ram }); let at = -1; const a = rd(c); for (let i = 0; i < 260; i++) { c.run(1); if (at < 0 && c.x.get(c.io[13]) && c.x.get(c.io[14])) at = i; if (at >= 0 && i > at + 6) break; } const b = rd(c); tests++; const ch = order.map((k, i) => a[i] !== b[i] ? `${k >> 4}.${(k & 15).toString(16)}: ${a[i].toString(16)}->${b[i].toString(16)}` : "").filter(Boolean); if (ch.length) { lost[name] = (lost[name] || 0) + 1; (where[name] = where[name] || []).push(`B ${bank}.${l.toString(16)} ${ch.join(" ")}`); }
  }
  console.log("tests", tests, "with a loss", lost); for (const k in where) console.log(k, "|", where[k].slice(0, 12).join(" | "));
})();
