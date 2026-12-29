// what does the command DTW put on the glass for every value of the accumulator, after different settings?
const { load, HEAD } = require("./lab.js"), { RING } = require("./gen.js"); const next = a => (a & ~63) | RING[(RING.indexOf(a & 63) + 1) % 63], wp = HEAD.reg.wp;
async function go(title, set, dtw = 0x5d) {
  const rom = new Uint8Array(0x740); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; let a = 0x3c0; const put = v => { rom[a] = v; a = next(a); }; [0x68, 0x66, 0x5f, 0x00, 0x68, 0x00, ...set, 0x00].forEach(put); for (let n = 0; n < 16; n++) { put(0x20 | n); put(dtw); put(0); }
  const c = await load({ rom, ram: Array(65).fill(5) }), out = []; let was = 0, k = 0; for (let i = 0; i < 400 && out.length < 16; i++) { c.run(1); if (was === dtw) k = 3; c.refresh(); was = c.ir(); if (k && !--k) { let v = 0; for (let b = 0; b < 4; b++) v |= c.val[wp[32 + b]] << b; out.push(v.toString(16)); } } console.log(title.padEnd(44), out.join(" "));
}
module.exports = { go };
if (require.main === module) (async () => {
  const D = [14, 0, 12, 8, 2, 10, 14, 2, 14, 10, 0, 0, 2, 10, 2, 2, 11, 9, 7, 15, 13, 14, 14, 11, 15, 15, 4, 0, 13, 14, 4, 0]; const h = l => l.map(v => v.toString(16)).join(" "); console.log("model, CN 0 mx 0".padEnd(44), h(D.slice(0, 16))); console.log("model, CN 0 mx 1".padEnd(44), h(D.slice(0, 16).map(v => v | 1))); console.log("model, CN 1".padEnd(44), h(D.slice(16)));
  await go("after the reset (RMF only)", []); await go("SMF", [0x69]); await go("SMF, RMF", [0x69, 0x68]); await go("COMCN", [0x60]); await go("COMCN COMCN", [0x60, 0x60]); await go("SMF COMCN", [0x69, 0x60]);
  for (const v of [0, 1, 2, 4, 8, 9, 15]) await go(`LAX ${v.toString(16)}, ATBP`, [0x20 | v, 0x03]); await go("LAX 9, ATBP, COMCN", [0x29, 3, 0x60]); await go("LAX 1, ATBP, COMCN", [0x21, 3, 0x60]); await go("LAX 9, ATBP, SMF", [0x29, 3, 0x69]); await go("SMF, TW", [0x69, 0x5c]); await go("SMF, DTW", [0x69, 0x5d]);
})();
