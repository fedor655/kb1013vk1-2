/* node readout.js : чтение всей памяти программ только через площадки, в тестовых режимах.
   1. На площадку T подаётся 0: схема принимает команды с восьми площадок индикатора (уровни инвертированы). Короткая последовательность команд выбирает нужную страницу.
   2. На площадку «ROM out» подаётся 0, затем на T возвращается 1: команды не выполняются, счётчик проходит страницу, и каждый байт появляется на тех же восьми площадках.
   Порядок важен: если сначала вернуть уровень T, схема успеет выполнить случайную команду. */
"use strict";
const { chip, headFor, programInside, HEAD, REG, PAD, RING } = require("./lab.js");
(async () => {
  const rom = programInside(), got = new Uint8Array(rom.length), bus = REG.testbus, tie = v => ({ [PAD.T]: v, [PAD["ROM out"]]: 1 - v }); let cycles = 0;
  const A = await chip(HEAD, { [PAD.T]: 0, [PAD["ROM out"]]: 1, ...Object.fromEntries(bus.map(w => [w, 1])) }), B = await chip(HEAD, tie(1));          // два экземпляра схемы: в первом восемь площадок служат входами, во втором их уровень задаёт сама схема
  const send = (v, before) => { for (let q = 0; q < 4; q++) { if (q === 1) { bus.forEach((w, b) => A.x.drive(w, 1 - (v >> b & 1))); if (before) before(); } A.quarter(); } cycles++; A.refresh(); };
  for (let page = 0; page < 29; page++) {
    A.x.drive(PAD["ROM out"], 1); A.power(); A.refresh(); while (!A.x.get(REG.rst) || A.addr() === 0x3c0) send(0x00);                                 // в этом режиме сброс длится 256 тактов
    for (const v of [0x00, ...(page > 15 ? [0x6d] : []), 0x70 | page & 15, 0x80, 0x00]) send(v);                                                      // SKIP, (COMCB — вторая половина программы), SSR с номером страницы, TR 00
    send(0x00, () => A.x.drive(PAD["ROM out"], 0)); send(0x00); let at = A.addr() & 63; if (A.addr() >> 6 !== page) throw Error("страница " + page + " не достигнута, адрес " + A.addr().toString(16));
    B.val.set(A.val); B.val[PAD.T] = 1; B.val[PAD["ROM out"]] = 0; B.x.set_all(); B.x.phase(0); B.x.settle(200000);                                      // все уровни переносятся во второй экземпляр, T возвращается в 1
    for (let i = 0; i < 64; i++) { B.run(1); cycles++; got[page << 6 | at] = bus.reduce((v, w, b) => v | B.x.get(w) << b, 0); at = RING[(RING.indexOf(at) + 1) % 63]; }
  }
  let same = 0; for (let p = 0; p < 29; p++) for (const a of RING) if (rom[p << 6 | a] === got[p << 6 | a]) same++;
  console.log(`чтение через площадки: совпало байтов ${same} из ${29 * 63}; тактов ${cycles}, что соответствует ${(cycles / 16384).toFixed(2)} с работы настоящей микросхемы`); process.exitCode = same === 29 * 63 ? 0 : 1;
})();
