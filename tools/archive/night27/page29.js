// what does the chip read from the pages 29, 30, 31 that have no columns in the program memory?
const { load } = require("./lab.js"), { RING, rng } = require("./gen.js");
(async () => {
  const r = rng(5), base = new Uint8Array(0x740); for (let p = 0; p < 29; p++) for (let i = 0; i < 64; i++) base[p << 6 | i] = i === 63 ? 0x80 : [0x00, 0x01, 0x02, 0x08, 0x0a, 0x0b, 0x40 | r(16), 0x20 | r(16), 0x62, 0x63, 0x66, 0x67, 0x6b][r(13)];          // only commands that do not jump
  for (const s of [12, 13, 14, 15]) {
    const rom = base.slice(); [0x68, 0x66, 0x5f, 0x00, 0x6d, 0x70 | s, 0x80].forEach((v, i) => { rom[15 << 6 | RING[i]] = v; }); const c = await load({ rom, ram: Array(65).fill(5) }); let a = [], started = 0;
    for (let i = 0; i < 260 && a.length < 26; i++) { c.run(1); c.refresh(); if (c.addr() >> 6 === 16 + s) started = 1; if (started) a.push([c.addr(), c.ir()]); }
    // the instruction register shows the byte of the address before
    const got = a.slice(1).map((q, i) => [a[i][0], q[1]]), like = [...Array(29).keys()].map(p => got.filter(([ad, v]) => rom[p << 6 | ad & 63] === v).length); const b = like.map((v, p) => [v, p]).sort((x, y) => y[0] - x[0]).slice(0, 3); console.log("page", 16 + s, "read", got.slice(0, 12).map(([ad, v]) => ad.toString(16) + ":" + v.toString(16).padStart(2, "0")).join(" "), "| like page", b.map(([v, p]) => `${p} (${v} of ${got.length})`).join(", "));
  }
})();
