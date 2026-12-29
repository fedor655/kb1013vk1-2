/* node divider.js : сравнение четырнадцати ступеней делителя времени с двоичным счётчиком, ступени, которые обнуляет команда IDIV, и особенность её кода 65 */
"use strict";
const { bench, program, REG, RING, rng } = require("./lab.js"), S = REG.sys.div, val = c => S.reduce((a, w, k) => a | c.x.get(w) << k, 0);
(async () => {
  let wrong = 0; { const b = await bench(program([0x66, 0x68, 0x5f, 0x00])); const c = b.c; c.run(300); let v = val(c); for (let i = 0; i < 40000; i++) { c.run(1); const u = val(c); if (u !== (v + 1 & 16383)) wrong++; v = u; } }
  // цикл, который ожидает нажатия кнопки и затем выполняет одну команду IDIV (65)
  const loop = program([0x00, 0x66, 0x68, 0x5f, 0x00, 0x00, 0x6a, 0x5a, 0x80 | RING[40]]); const put = (i, v) => { loop[15 << 6 | RING[i]] = v; }; put(39, 0x80 | RING[6]); put(40, 0x65); put(41, 0x80 | RING[41]);
  const r = rng(4), keep = Array(14).fill(0), clear = Array(14).fill(0); let tests = 0; const b = await bench(loop), c = b.c; c.refresh(); const start = c.val.slice();
  for (let q = 0; q < 60; q++) { c.val.set(start); c.x.set_all(); c.x.phase(0); c.x.settle(200000); c.x.drive(c.io[4], 0); c.run(300 + r(15000)); c.x.drive(c.io[4], 1); let v = val(c); for (let i = 0; i < 200; i++) { c.run(1); c.refresh(); const u = val(c); if (c.ir() === 0x65) { tests++; S.forEach((_, k) => { if (v + 1 >> k & 1) u >> k & 1 ? keep[k]++ : clear[k]++; }); break; } v = u; } }
  const kept = keep.map((n, k) => n && !clear[k] ? k + 1 : 0).filter(Boolean), gone = clear.map((n, k) => n && !keep[k] ? k + 1 : 0).filter(Boolean); console.log(`делитель: ступеней 14, тактов 40000, отличий от двоичного счётчика ${wrong}; выполнений IDIV ${tests}: обнуляются ступени ${gone.join(" ")}, сохраняют значение ступени ${kept.join(" ")}`); // особенность: байт 65 обнуляет эти ступени и тогда, когда он служит вторым байтом команды или пропускается (гонка сигналов, docs/instructions.md); байты 64 и 61 — контрольные
  const odd = {}; for (const [name, code] of [["IDIV", [0x65, 0]], ["LBL 65", [0x5f, 0x65]], ["5E 65", [0x5e, 0x65]], ["пропущенная IDIV", [0x66, 0x52, 0x65]], ["LBL 64", [0x5f, 0x64]], ["5E 61", [0x5e, 0x61]], ["пропущенная INCB", [0x66, 0x52, 0x64]]]) {
    const b = await bench(program([0x68, 0x66, ...Array(20).fill(0), ...code, ...Array(20).fill(0), 0x80])); let v = val(b.c); odd[name] = false; for (let i = 0; i < 400 && !b.step(); i++) { const u = val(b.c); if (u !== (v + 1 & 16383)) odd[name] = true; v = u; } }
  const names = Object.keys(odd); console.log("отсчёт времени меняется после: " + names.filter(n => odd[n]).join(", ") + "; не меняется после: " + names.filter(n => !odd[n]).join(", "));
  process.exitCode = wrong || gone.join() !== "6,7,8,9,10,11,12,13,14" || names.filter(n => odd[n]).length !== 4 ? 1 : 0;
})();
