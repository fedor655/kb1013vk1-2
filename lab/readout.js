/* node readout.js : the whole program is read out of the chip through its pads only, the way the factory could do it, without looking into the die.
   1. Pad T at 0: the chip takes its commands from eight display pads (inverted levels).  Four commands send it to the wanted page.
   2. Pad "ROM out" to 0, then T back to 1: nothing is executed any more, the step counter walks through the page and every byte appears on the same eight pads.
   The order matters: with T back first the chip would still carry out a stray command. */
"use strict";
const { chip, headFor, programInside, HEAD, REG, PAD, RING } = require("./lab.js");
(async () => {
  const rom = programInside(), got = new Uint8Array(rom.length), bus = REG.testbus, tie = v => ({ [PAD.T]: v, [PAD["ROM out"]]: 1 - v }); let cycles = 0;
  const A = await chip(HEAD, { [PAD.T]: 0, [PAD["ROM out"]]: 1, ...Object.fromEntries(bus.map(w => [w, 1])) }), B = await chip(HEAD, tie(1));          // two copies of the chip: in the first the eight pads are inputs, in the second they are left to the chip
  const send = (v, before) => { for (let q = 0; q < 4; q++) { if (q === 1) { bus.forEach((w, b) => A.x.drive(w, 1 - (v >> b & 1))); if (before) before(); } A.quarter(); } cycles++; A.refresh(); };
  for (let page = 0; page < 29; page++) {
    A.x.drive(PAD["ROM out"], 1); A.power(); A.refresh(); while (!A.x.get(REG.rst) || A.addr() === 0x3c0) send(0x00);                                 // the reset takes 256 cycles in this mode
    for (const v of [0x00, ...(page > 15 ? [0x6d] : []), 0x70 | page & 15, 0x80, 0x00]) send(v);                                                      // SKIP, (COMCB = other half), SSR page, TR 00
    send(0x00, () => A.x.drive(PAD["ROM out"], 0)); send(0x00); let at = A.addr() & 63; if (A.addr() >> 6 !== page) throw Error("page " + page + " not reached: " + A.addr().toString(16));
    B.val.set(A.val); B.val[PAD.T] = 1; B.val[PAD["ROM out"]] = 0; B.x.set_all(); B.x.phase(0); B.x.settle(200000);                                      // all levels are carried over to the second copy, T goes back to 1
    for (let i = 0; i < 64; i++) { B.run(1); cycles++; got[page << 6 | at] = bus.reduce((v, w, b) => v | B.x.get(w) << b, 0); at = RING[(RING.indexOf(at) + 1) % 63]; }
  }
  let same = 0; for (let p = 0; p < 29; p++) for (const a of RING) if (rom[p << 6 | a] === got[p << 6 | a]) same++;
  console.log(`read through the pads: ${same} of ${29 * 63} bytes are the ones in the masks; ${cycles} cycles = ${(cycles / 16384).toFixed(2)} s of a real chip`); process.exitCode = same === 29 * 63 ? 0 : 1;
})();
