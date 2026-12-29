#!/usr/bin/env node
/* idiv.js : опыт на схеме кристалла.  Байт 65 — команда IDIV, она сбрасывает делитель секунды.  Опыт показывает, что делитель сбрасывается и тогда, когда этот байт — вторая половина
   другой команды или когда IDIV пропущена.  Причина — гонка сигналов: новая команда поступает на дешифратор раньше признака пропуска.
     node idiv.js        (расположение схемы указано в where.js) */
"use strict";
const { RING } = require("./asm.js"), { harness } = require("./where.js"), h = harness(), dv = h.head.reg.dv[3], HZ = 16384;
const TESTS = [["SKIP", [0x00, 0x00]], ["LBL 64", [0x5f, 0x64]], ["LBL 65", [0x5f, 0x65]], ["5E 64 (DTA)", [0x5e, 0x64]], ["5E 65 (DTA)", [0x5e, 0x65]], ["TC с C = 0, за ней пропускается SKIP", [0x52, 0x00]], ["TC с C = 0, за ней пропускается IDIV", [0x52, 0x65]]];
(async () => {
  console.log(`схема: ${h.name}\nповторяется цикл из 40 тактов, в нём стоит:`.padEnd(48)); for (const [name, two] of TESTS) {
    const rom = new Uint8Array(0x740), put = (i, v) => { rom[15 << 6 | RING[i]] = v; }; [0x68, 0x66, 0x5f, 0x00, 0x68].forEach((v, i) => put(i, v)); two.forEach((v, i) => put(10 + i, v)); put(49, 0x80 | RING[10]);          // цикл: места 10-49
    const c = await h.chip(rom); c.power(); c.run(8171 + 100); let was = c.x.get(dv), last = -1, len = -1; for (let t = 0; t < 2.2 * HZ && len < 0; t++) { c.run(1); const v = c.x.get(dv); if (was && !v) { if (last >= 0) len = t - last; last = t; } was = v; }
    console.log(`  ${name.padEnd(40)} ${len === HZ ? "секунда ровно 16384 такта" : len > 0 ? `секунда ${len} тактов` : "секунда не кончается: делитель сбрасывается в каждом повторении"}`);
  }
})().catch(e => { console.log(e.message || e); process.exit(1); });
