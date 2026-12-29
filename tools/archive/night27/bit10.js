// the eleventh bit of the return register (upper half of the program): when does it change?   wires 916 (bit 10), 951 970 987 1003 (page), 1654.. (place)
const { load, dis, fold } = require("./lab.js"), { RING } = require("./gen.js"); const SU = [951, 970, 987, 1003], SL = [1654, 1671, 1691, 1704, 1719, 2404]; const next = a => (a & ~63) | RING[(RING.indexOf(a & 63) + 1) % 63];
async function go(title, prog) {          // prog: { address: [bytes...] } laid along the order of the counter
  const rom = new Uint8Array(0x740); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; for (const k in prog) { let a = parseInt(k, 16); for (const v of prog[k]) { rom[a] = v; a = next(a); } }
  const c = await load({ rom, ram: Array(65).fill(5) }), v = l => l.reduce((a, n, b) => a | c.val[n] << b, 0), L = []; let on = 0; for (let i = 0; i < 400 && L.length < 22; i++) { c.run(1); c.refresh(); const ad = c.addr(); if (ad !== 0x3c0) on = 1; if (on) L.push(`${ad.toString(16)}:${c.ir().toString(16).padStart(2, "0")}[${(c.val[916] << 10 | v(SU) << 6 | v(SL)).toString(16)}]`); } console.log(title, "\n    ", L.slice(5).join(" "));
}
module.exports = { go };
if (require.main === module) (async () => {
  const I = [0x68, 0x66, 0x5f, 0x00, 0x68, 0x00];
  await go("COMCB, SSR 4, TR 22 -> 522, SKIP, RTN", { "3c0": [...I, 0x6d, 0x74, 0xa2], "522": [0, 0x6e] });
  await go("COMCB, SKIP, SSR 4, SKIP, RTN", { "3c0": [...I, 0x6d, 0, 0x74, 0, 0x6e] });
  await go("SSR 4, SKIP, COMCB, SKIP, RTN", { "3c0": [...I, 0x74, 0, 0x6d, 0, 0x6e] });
  await go("COMCB, SKIP, COMCB, SSR 4, SKIP, RTN", { "3c0": [...I, 0x6d, 0, 0x6d, 0x74, 0, 0x6e] });
  await go("COMCB, SSR 4, TR 22 -> 522, COMCB, SKIP, SSR 5, SKIP, RTN", { "3c0": [...I, 0x6d, 0x74, 0xa2], "522": [0, 0x6d, 0, 0x75, 0, 0x6e] });
  await go("call 16:05 from page 15 with cb 0: SKIP COMCB SKIP RTN", { "3c0": [...I, 0xc5], "405": [0, 0x6d, 0, 0x6e] });
  await go("COMCB, SSR 4, TR 22 -> 522, call, SKIP, RTN", { "3c0": [...I, 0x6d, 0x74, 0xa2], "522": [0, 0xc5, 0, 0], "405": [0, 0, 0x6e] });
  await go("COMCB, SSR 4, TR 22 -> 522, call, SKIP, COMCB, SKIP, RTN", { "3c0": [...I, 0x6d, 0x74, 0xa2], "522": [0, 0xc5, 0, 0], "405": [0, 0x6d, 0, 0x6e] });
})();
