/* node exam.js [первая] [последняя] [outside | cold] [deep]
   Случайные программы на схеме, сравнение с эталонной моделью процессора на каждой команде.
   outside — тестовый режим: в памяти схемы записана одна программа, другая подаётся через восемь площадок индикатора, и схема должна выполнять поданную; начальные уровни всех цепей случайны
   cold — включение питания при случайных уровнях всех цепей, затем полный сброс длительностью 8171 такт
   deep — программы обращаются и к строкам D–F памяти данных, которых на кристалле нет */
"use strict";
const { bench, headFor, putMemory, REG, PAD, HEAD, rng } = require("./lab.js"), { make } = require("./random-program.js"), all = process.argv.slice(2), arg = all.includes("#") ? all.slice(0, all.indexOf("#")) : all, n = arg.map(Number).filter(v => !isNaN(v)), from = n[0] || 1, to = n[1] || from + 3, outside = arg.includes("outside"), deep = arg.includes("deep"), cold = arg.includes("cold"), odd = arg.find(v => isNaN(v) && !["outside", "cold", "deep"].includes(v));
if (odd || to < from) { console.log((odd ? `Неизвестный параметр «${odd}».` : "Второе число меньше первого.") + " Использование: node exam.js [первая] [последняя] [outside | cold] [deep]"); process.exit(2); }
(async () => {
  let bad = 0, commands = 0, cycles = 0, pictures = 0; const t0 = Date.now();
  for (let s = from; s <= to; s++) {
    const p = make(s, { deep }); let b, i = 0, asleep = -1, pic = null, w = null;
    if (outside) {
      const tie = { [PAD.T]: 0 }; for (const w of REG.testbus) tie[w] = 1; const r = rng(s * 97 + 5);
      b = await bench(p.rom, { head: headFor(make(s + 5000, { undo: 20 }).rom), tie, cold: true, levels: l => { const v = Uint8Array.from(l, () => r(2)); putMemory(v, p.ram); return v; }, K: p.K, pins: p.pins, feed: b => { const x = b.c.x; for (let q = 0; q < 4; q++) { if (q === 1) { if (b.state === "wait") b.look(); const v = b.asleep ? 0 : p.rom[b.addr]; REG.testbus.forEach((w, k) => x.drive(w, 1 - (v >> k & 1))); } x.step_quarter(); } } });
    } else { const r = rng(s * 31 + 7), o = { ram: p.ram, K: p.K, pins: p.pins }; b = await bench(p.rom, cold ? { ...o, cold: true, levels: l => { const v = Uint8Array.from(l, () => r(2)); putMemory(v, p.ram); return v; } } : o); }
    for (; i < p.cycles + (cold ? 9500 : 1200) && !w; i++) { w = b.step(); if (b.asleep && b.state === "ok" && asleep < 0) asleep = i; if (outside && asleep >= 0 && i > asleep + 60) break; if (!outside && asleep >= 0 && i === asleep + 100) b.c.lcd(); if (!outside && asleep >= 0 && i === asleep + 612) { if (b.asleep) { pic = b.picture(); pictures++; } break; } }
    commands += b.n; cycles += i; const wrong = w || b.state !== "ok" || pic && pic.length;
    if (wrong) { bad++; console.log(`программа ${s}: РАСХОЖДЕНИЕ (команд ${b.n}, тактов ${i}): ${w ? w.kind + ": " + w.text : b.state} ${pic && pic.length ? pic.slice(0, 6).join(", ") : ""}\n` + b.log.slice(-8).map(l => "    " + l).join("\n")); }
    else console.log(`программа ${s}${outside ? " (команды извне)" : ""}: расхождений нет, команд ${b.n}, пройдено мест памяти ${b.places.size}, сравнений всех регистров ${b.regs}, памяти данных ${b.mem}, изображение ${pic ? "совпало" : "не сравнивалось"}`);
  }
  console.log(`программ ${to - from + 1}, с расхождением ${bad} | команд ${commands}, тактов ${cycles}, изображений ${pictures} | ${((Date.now() - t0) / 1000).toFixed(0)} с`); process.exitCode = bad ? 1 : 0;
})();
