// what does the chip do at 5E xx?   node ext.js list of xx (hex) [K value]
const { load, dis, HEAD } = require("./lab.js"), { RING } = require("./gen.js");
async function one(x, K, pre = [0x25]) {
  const rom = new Uint8Array(0x740); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; const main = [0x68, 0x66, 0x5f, 0x00, 0x68, 0x00, 0x00, 0x00, ...pre, 0x5e, x, 0x01, 0x02, 0x66, 0x67, 0x66, 0x67]; main.forEach((v, i) => { rom[15 << 6 | RING[i]] = v; }); [0x66, 0x67, 0x00, 0x66, 0x67].forEach((v, i) => { rom[RING[i]] = v; });
  const c = await load({ rom, ram: Array(65).fill(5) }), io = c.io, L = []; let on = 0, k = 0; for (let i = 0; i < 400 && k < 26; i++) { for (let b = 0; b < 4; b++) c.x.drive(io[4 + b], on && k >= 6 ? K >> b & 1 : 0); c.run(1); c.refresh(); const ad = c.addr(); if (ad !== 0x3c0) on = 1; if (on) { k++; L.push(`${ad.toString(16)}:${c.ir().toString(16).padStart(2, "0")}${c.x.get(io[13])}${c.x.get(io[14])}${c.acc().toString(16)}`); } } return L.slice(6);
}
module.exports = { one };
if (require.main === module) (async () => { const K = parseInt(process.argv[3] || "0", 16); for (const h of (process.argv[2] || "00,01,02,03,04,08,16,38,6d,78").split(",")) console.log("5E", h, "K", K, "|", (await one(parseInt(h, 16), K)).join(" ")); })();
