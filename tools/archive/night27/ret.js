// where does a subroutine come back to, if it contains SSR or a jump of the kind TRS?
const { load, dis } = require("./lab.js"), { RING } = require("./gen.js"); const next = a => (a & ~63) | RING[(RING.indexOf(a & 63) + 1) % 63], at = (pg, i) => pg << 6 | RING[i % 63];
async function go(title, sub, call = [0xc5]) {
  // page 15: six quiet commands, SSR 15 so that the page of the stack is known, then the call of page 16 address 5; the subroutine is laid from 0x405 on; E jumps land at the places given in the list
  const rom = new Uint8Array(0x740).fill(0x00); for (let p = 0; p < 29; p++) rom[p << 6 | 63] = 0x80; const main = [0x68, 0x66, 0x5f, 0x00, 0x68, 0x00, 0x7f, 0x00, 0x00, ...call, 0x66, 0x67, 0x66, 0x67]; main.forEach((v, i) => { rom[at(15, i)] = v; }); let a = 0x405; for (const q of sub) { if (typeof q === "string") { a = parseInt(q, 16); continue; } rom[a] = q; a = next(a); }
  const c = await load({ rom, ram: Array(65).fill(5) }); let tr = [], on = 0; for (let i = 0; i < 300 && tr.length < 24; i++) { c.run(1); c.refresh(); const ad = c.addr(); if (ad !== 0x3c0) on = 1; if (on) tr.push(ad); } const k = 9, ret = next(at(15, k)); console.log(title.padEnd(44), "| call at", at(15, k).toString(16), "should come back to", ret.toString(16), "| way:", tr.slice(8).map(v => v.toString(16)).join(" "));
}
(async () => {
  await go("plain: SKIP SKIP RTN", [0, 0, 0x6e]);
  await go("SSR F, SKIP, RTN", [0x7f, 0, 0x6e]);
  await go("SKIP SKIP SSR F SKIP RTN", [0, 0, 0x7f, 0, 0x6e]);
  await go("SSR 3, SKIP, RTN", [0x73, 0, 0x6e]);
  await go("SSR F, RTN", [0x7f, 0x6e]);
  await go("E jump to 409 (TRS 09), SKIP, RTN", [0, 0xc9, "409", 0, 0x6e]);
  await go("SSR F, E jump to 409, SKIP, RTN", [0x7f, 0xc9, "409", 0, 0x6e]);
  await go("SKIP SSR F, E jump to 409, SKIP, RTN", [0, 0x7f, 0xc9, "409", 0, 0x6e]);
  await go("SSR 3, E jump to 409, SKIP, RTN", [0x73, 0xc9, "409", 0, 0x6e]);
  await go("SSR F, TR 09, SKIP, RTN", [0x7f, 0x89, "409", 0, 0x6e]);
  await go("SSR F, SKIP, E jump to 409, RTN", [0x7f, 0, 0xc9, "409", 0, 0x6e]);
})();
