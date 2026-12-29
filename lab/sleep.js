/* node sleep.js [all] : сохранность памяти данных при переходе в сон: разные адреса, случайное содержимое, разные команды непосредственно перед CEND. С параметром all проверяются все адреса */
"use strict";
const { bench, program, REG, rng } = require("./lab.js"), all = process.argv.includes("all"), read = c => { c.refresh(); return REG.ram.map(l => l.reduce((a, n, b) => a | c.val[n] << b, 0)); };
(async () => {
  const r = rng(77), bad = []; let tests = 0;
  for (const pre of [[], [0x0a], [0x18], [0, 0]]) for (const bank of all ? [0, 1, 2, 3, 4] : [0, 3]) for (let l = 0; l < 13; l += all ? 1 : 2) {
    const b = await bench(program([0x00, 0x66, 0x68, 0x5f, 0x00, 0x00, 0x65, 0x58, 0x00, 0x5f, bank << 4 | l, ...pre, 0x5e, 0x00]), { ram: Array.from({ length: 65 }, () => r(16)) }), c = b.c, was = read(c); let at = -1;
    for (let i = 0; i < 260 && (at < 0 || i < at + 7); i++) { c.run(1); if (at < 0 && c.asleep()) at = i; } const now = read(c); tests++; if (at < 0) bad.push(`адрес ${bank}.${l.toString(16)}: переход в сон не произошёл`); was.forEach((v, i) => { if (v !== now[i]) bad.push(`адрес ${bank}.${l.toString(16)}: ячейка ${(REG.ramkey[i] >> 4)}.${(REG.ramkey[i] & 15).toString(16)} ${v.toString(16)} -> ${now[i].toString(16)}`); });
  }
  console.log(`сон: испытаний ${tests}, нарушений ${bad.length}`, bad.slice(0, 10).join(" | ")); process.exitCode = bad.length ? 1 : 0;
})();
