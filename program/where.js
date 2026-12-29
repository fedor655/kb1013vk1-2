/* where.js : расположение схемы кристалла и средств её проверки — соседние папки web и lab.  Другие файлы этой папки обращаются к ним только отсюда.
     web    схема, модель процессора и обратный ассемблер: для chip.js, idiv.js, test_model.js, check.js и первого пункта test_asm.js
     lab    случайные программы для test_model.js и чтение программы, записанной в схеме, для check.js
   Ассемблеру и bot.js не нужна ни одна из этих папок */
"use strict";
const fs = require("fs"), path = require("path"), web = path.join(__dirname, "..", "web"), lab = path.join(__dirname, "..", "lab");
/* схема: head — описание, chip(rom) — схема с этой программой в памяти, check(схема, rom) — сверка с моделью после каждой команды */
function harness() {
  const C = require(path.join(web, "chip.js")), R = require(path.join(web, "ref.js")); globalThis.window = globalThis; (0, eval)(fs.readFileSync(path.join(web, "data", "netlist.js"), "utf8")); const H = globalThis.CHIP, wasm = fs.readFileSync(path.join(web, "core.wasm"));
  return { name: `транзисторов ${H.nt}`, head: H, unpack: C.unpack, chip: rom => C.Chip.create(C.withProgram(H, rom), wasm), check: (c, rom) => { const k = new R.Check(c, rom); k.every = 1; return k; } };
}
/* модель процессора, обратный ассемблер и случайные программы */
const reference = () => require(path.join(web, "ref.js")), programs = () => require(path.join(lab, "random-program.js"));
/* программа, которая записана в схеме (web/data/netlist.js) */
const programInside = () => require(path.join(lab, "lab.js")).programInside();
module.exports = { harness, reference, programs, programInside };
