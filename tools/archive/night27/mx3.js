// SMF, one command, SKIP, LAX 1, DTW: does the command clear the flag of the digits?  (the picture of a one is 1 with the flag and 0 without it).  Every command in both ways: carried out and skipped
const { load, HEAD, dis } = require("./lab.js"), { RING } = require("./gen.js"), wp = HEAD.reg.wp;
(async () => {
  const ops = []; for (let o = 0; o < 0x80; o++) if (![0x5e, 0x5f, 0x6e, 0x6f, 0x60, 0x69].includes(o)) ops.push(o);
  for (const skipped of [0, 1]) {
    const lost = [], kept = []; for (let from = 0; from < ops.length; from += 96) {
      const part = ops.slice(from, from + 96), rom = new Uint8Array(0x740); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; let pg = 15, i = 0; const put = v => { rom[pg << 6 | RING[i++]] = v; }; [0x68, 0x66, 0x5f, 0x00, 0x68, 0x00].forEach(put); let np = 0;
      for (const o of part) { if (i > 50) { put(0x70 | np); put(0x80 | RING[0]); pg = np++; i = 0; } put(0x66); put(0x69); if (skipped) { put(0x52); } put(o); put(0x00); put(0x00); put(0x6b); put(0x21); put(0x5d); put(0x00); }       // RC, SMF, (TC skips when the carry is 0,) command, two SKIP, RBM, LAX 1, DTW
      const c = await load({ rom, ram: Array(65).fill(5) }); let was = 0, k = 0, n = 0; for (let t = 0; t < 2200 && n < part.length; t++) { c.run(1); if (was === 0x5d && !k) k = 2; c.refresh(); was = c.ir(); if (k && !--k) { let v = 0; for (let b = 0; b < 4; b++) v |= c.val[wp[32 + b]] << b; (v & 1 ? kept : lost).push(part[n]); n++; } } if (n < part.length) console.log("only", n, "of", part.length);
    }
    console.log(skipped ? "skipped:" : "carried out:", "flag kept by", kept.length, "commands, lost by", lost.length, ":", lost.map(o => o.toString(16) + " " + dis(o, 0)).join(", "));
  }
})();
