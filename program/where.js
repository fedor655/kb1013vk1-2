/* where.js : где лежит схема кристалла: в соседних папках web и lab.  Самой игре, ассемблеру и боту она не нужна, только chip.js, idiv.js и двум проверкам (test_model.js, test_asm.js) */
"use strict";
const fs = require("fs"), path = require("path"), web = path.join(__dirname, "..", "web"), lab = path.join(__dirname, "..", "lab");
/* схема: head — описание, chip(rom) — кристалл с этой программой, check(кристалл, rom) — сверка с моделью на каждой команде */
function harness() {
  const C = require(path.join(web, "chip.js")), R = require(path.join(web, "ref.js")); globalThis.window = globalThis; (0, eval)(fs.readFileSync(path.join(web, "data", "netlist.js"), "utf8")); const H = globalThis.CHIP, wasm = fs.readFileSync(path.join(web, "core.wasm"));
  return { name: `транзисторов ${H.nt}`, head: H, unpack: C.unpack, chip: rom => C.Chip.create(C.withProgram(H, rom), wasm), check: (c, rom) => { const k = new R.Check(c, rom); k.every = 1; return k; } };
}
/* модель процессора, обратный ассемблер и случайные программы */
const reference = () => require(path.join(web, "ref.js")), programs = () => require(path.join(lab, "random-program.js"));
module.exports = { harness, reference, programs };
