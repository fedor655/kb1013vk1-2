/* node test_model.js [программ] : сверка быстрой модели (model.js) с моделью проекта (web/ref.js) на случайных программах.  После каждой команды сравниваются регистры, память и экран */
const { reference, programs } = require("./where.js"), Ref = reference().Model, { make } = programs(), { Core } = require("./model.js");
const N = +process.argv[2] || 40; let cmds = 0, bad = 0; const t0 = Date.now(), seen = new Set();
for (let s = 1; s <= N && !bad; s++) {
  const p = make(s, { undo: 300, Model: Ref }), a = new Ref(p.rom), b = new Core(p.rom); b.pins = +!!a.al() | +!!a.be() << 1; let k = 0, z = s * 7919 | 1, d = 0; const rnd = () => (z = Math.imul(z, 48271) >>> 0) >>> 8;
  a.kval = b.kval = () => k; a.dta = b.dta = () => d; for (let i = 0; i < 128; i++) { const v = rnd() & 15; a.ram[i] = b.ram[i] = (i & 15) > 12 ? 0 : v; } a.gamma = b.gamma = 0;
  const cell = i => i >= 0x50 ? 0x40 | (i & 15) : i;
  for (let i = 0; i < 4000; i++) {
    if (rnd() % 7 === 0) k = rnd() & 15; if (rnd() % 11 === 0) a.gamma = b.gamma = rnd() & 1; d = rnd() & 15; if (a.bl > 12) a.bl = b.bl = rnd() % 13;          // строк D-F на кристалле нет, результат их чтения не определён
    a.seq = []; a.step(); b.step(); cmds++; seen.add(b.op); if (a.op === 0x5e && a.param & 4) a.acc = d;
    const A = [a.op, a.acc, a.bl, a.bm, a.c, a.cb, a.mx, +!!a.cn, +a.skip, +a.halt, +a.rsub, a.bp & 9, a.r, +a.gamma, a.pc & 0x7ff, a.stack & 0x7ff, ...a.o, ...a.ox], B = [b.op, b.acc, b.bl, b.bm, b.c, b.cb, b.mx, b.cn, +b.skip, +b.halt, +b.rsub, b.bp & 9, b.r, b.gamma, b.pc, b.stack, ...b.o, ...b.ox];
    let w = A.findIndex((v, j) => v !== B[j]); for (let j = 0; w < 0 && j < 80; j++) if (a.ram[cell(j)] !== b.ram[cell(j)]) w = 100 + j;
    if (w >= 0) { bad++; console.log(`программа ${s}, команда ${i}: расхождение в поле ${w}\n  web/ref.js ${A}\n  model.js   ${B}`); break; }
    if (a.halt) { a.halt = b.halt = false; if (rnd() & 1) { b.wake(); a.pc = a.stack = 0; a.acc = 15; a.bl = a.bm = a.c = a.cb = 0; a.skip = a.rsub = false; a.op = a.prevOp = 0; } }
  }
}
console.log(bad ? "МОДЕЛИ РАСХОДЯТСЯ" : "модели совпадают", "| программ", N, "| команд", cmds, "| разных команд", seen.size, "|", ((Date.now() - t0) / 1000).toFixed(1), "с"); process.exit(bad);
