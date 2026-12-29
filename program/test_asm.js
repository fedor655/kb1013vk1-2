/* node test_asm.js : проверка ассемблера.  1) каждая команда против обратного ассемблера проекта (web/ref.js); 2) порядок мест на странице против модели; 3) переходы, вызовы, раскладка;
   4) каждая ошибка, о которой он обещает сказать.  Схема нужна только для первого пункта: без неё он пропускается */
const { assemble, report, RING } = require("./asm.js"), { Machine } = require("./model.js"); let n = 0, bad = 0;
const ok = (v, what) => { n++; if (!v) { bad++; console.log("НЕ ТАК:", what); } };
const S = "\n.part start page=15\n.org\n";

/* 1. каждая команда */
let dis = null; try { const d = require("./where.js").reference().dis, one = s => s.toUpperCase().replace(/ 0+(?=[0-9A-F])/, " "); dis = (a, b) => one(d(a, b)); } catch (e) { console.log("обратного ассемблера нет, пункт 1 пропущен"); }
if (dis) {
  const L = []; for (const o of ["SKIP", "ATR", "SBM", "ATBP", "ADD", "ADDC", "COMA", "EXBLA", "TAL", "TB", "TC", "TAM", "TIS", "PTW", "TA0", "TABL", "TW", "DTW", "COMCN", "PDTW", "WR", "WS", "INCB", "IDIV", "RC", "SC", "RMF", "SMF", "KTA", "RBM", "DECB", "COMCB", "CEND", "DTA"]) L.push([o, o]);
  for (const o of ["RM", "SM", "EXC", "EXCI", "LDA", "EXCD", "TM"]) for (let i = 0; i < 4; i++) L.push([`${o} ${i}`, `${o} ${i}`]);
  for (const o of ["LAX", "ADX"]) for (let i = 0; i < 16; i++) L.push([`${o} ${i}`, `${o} ${i.toString(16).toUpperCase()}`]);
  for (let b = 0; b < 4; b++) for (const d of ["0", "9", "A", "B"]) L.push([`LB ${b}.${d}`, null, b << 4 | parseInt(d, 16)], [`AT ${b}.${d}`, null, b << 4 | parseInt(d, 16)]);
  for (let b = 0; b < 8; b++) for (let d = 0; d < 13; d++) if (b !== 6 || d !== 5) L.push([`LBL ${b}.${d.toString(16).toUpperCase()}`, `LBL ${(b << 4 | d).toString(16).toUpperCase()}`]);
  for (const [text, want, cell] of L) {
    const r = assemble(`${S}  ${text}!\nz: SKIP\n TR z\n`.replace(/^(\s*\S+)( [^\n]*)?!$/m, (_, a, b = "") => a + "!" + b), {}); if (!r.ok) { ok(false, text + ": " + report(r)); continue; } const a = 15 << 6, b = [r.rom[a | RING[0]], r.rom[a | RING[1]]];
    if (want) ok(dis(b[0], b[1]) === want, `${text} -> ${dis(b[0], b[1])}`); else { const m = new Machine(r.rom); m.step(); ok((m.bm << 4 | m.bl) === cell && r.code.get(a).len === 1, `${text} ставит B на ${m.bm}.${m.bl}`); }
  }
}

/* 2. порядок мест: 62 команды подряд, модель должна пройти их по одной */
{ const T = Array.from({ length: 20 }, (_, i) => ` LAX ${i % 16}\n ADX! 0\n SKIP`).join("\n"), r = assemble(`${S}${T}\n CEND\n`); ok(r.ok, report(r)); const m = new Machine(r.rom); let good = true; for (let i = 0; i < 20; i++) { m.step(); good = good && m.acc === i % 16; m.step(); m.step(); } m.step(); ok(good && m.halt, "команды идут не по порядку"); ok(!RING.includes(63) && new Set(RING).size === 63, "места страницы"); }

/* 3. переходы, вызовы, возврат с пропуском, половины памяти, раскладка */
{
  const r = assemble(`
.cell a 2.9
.cell b 0.4
K = 3 + 2*2
.part start page=15
.org
      LAX K
      AT  a
      EXC 0
      CALL two            ; вернётся с пропуском
      TR  bad
      GO  far
bad:  CEND
.part more
far:  AT  b     @a
      LAX K-6             ; 1
      CALL one  @b
      SKIP
      GO  up
.part up hi
      CALL one
      SKIP
      GO  down
.part down
      LAX 9
      ATR
z:    TR  z
.part one fast
      ADX! 1
      RTN
.part two fast
      RTNS
`); ok(r.ok, report(r)); const m = new Machine(r.rom, { dbg: r.code }); m.run(60); ok(m.r === 9 && m.cb === 0 && m.ram[0x29] === 7 && m.rsub === false, `прогон переходов: R ${m.r}, cb ${m.cb}, a ${m.ram[0x29]}`); ok(m.trouble.length === 1 && /B = 2.9/.test(m.trouble[0]) === false || m.trouble.length === 0, m.trouble.join("; "));
  const big = assemble(S + " GO p0\n" + Array.from({ length: 24 }, (_, i) => `.part p${i}\n${" SKIP\n".repeat(20 + i)} GO p${(i + 1) % 24}\n`).join("")); ok(big.ok, report(big)); const at = big.pages; ok(at.every(v => v <= 63) && at.reduce((a, b) => a + b, 0) === big.total, "раскладка");
  const mm = new Machine(big.rom, { dbg: big.code }); mm.run(5000); ok(!mm.trouble.length, "ход по раскладке: " + mm.trouble[0]);
}

/* 4. ошибки */
const E = [["  LXA 5", /не знаю команды LXA.*LAX/], ["  LAX 16", /от 0 до 15/], ["  LAX", /нужен аргумент/], ["  TR nowhere", /нет такой метки/], ["  AT nocell", /нет такой ячейки/], ["  LB 1.4", /LB не дотягивается/], ["  TM 4", /от 0 до 3/], ["  ATR 3", /нет аргумента/], ["  LAX Q+1", /нет такой постоянной/], ["  RTN", /возвращаться некуда/],
  ["  SKIP", /а дальше ничего нет/], ["  TM 1\n  LBL 1.4\n  CEND", /пропустится только первый/], ["  ADX 1\n  GO start", /пропустится только первый/], ["x: SKIP\nx: TR x", /уже есть в строке/], [" SKIP\n".repeat(63) + " TR start", /63 места/], ["  CALL s\n  CEND\n.part s fast\n  GO start", /портит адрес возврата/], ["  CALL s\n  CEND\n.part s fast\n  CALL s", /портит адрес возврата|один адрес возврата/],
  ["  CALL s\n  CEND\n.part s fast\n  RTNS", /пропустится только первый/], ["  TR o\n.part o\n  CEND", /TR не выходит из своего куска/], [".cell a 1.4\n.cell b 1.4\n CEND", /уже занята/], [".cell a 1.D\n CEND", /банк\.цифра/], [".cell a 4.4\n.cell b 6.4\n CEND", /уже занята/], ["  COUNT 16\n CEND", /от 0 до 15/], ["  LBL 6.5\n CEND", /за IDIV/], ["  TM 1\n  IDIV\n  CEND", /когда IDIV пропущен/], ["  LAX (2\n CEND", /скобки/], ["  AT 1.4\n  TRS o\n  CEND\n.part o\n  RTN", /TRS без SSR/]];
for (const [t, want] of E) { const r = assemble(S + t + "\n"), m = report(r); ok(!r.ok && want.test(m), `на «${t.slice(0, 40).replace(/\n/g, " | ")}» он сказал: ${m || "ничего"}`); }
{ const r = assemble(S + "  LAX 1\n  LAX 2\n  CEND\n  SKIP\n"); ok(r.ok && /LAX сразу после LAX/.test(report(r)) && /сюда программа не приходит/.test(report(r)), "предупреждения: " + report(r)); }
{ const r = assemble(S + "  ADX 10\n  LBL 1.4\n  ADX! 1\n  LBL 1.4\n  CEND\n"); ok(r.ok, "ADX 10 и ADX! не пропускают: " + report(r)); }
console.log(bad ? `проверок ${n}, не прошло ${bad}` : `ассемблер: все ${n} проверок прошли`); process.exit(bad ? 1 : 0);
