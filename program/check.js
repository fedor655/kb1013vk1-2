#!/usr/bin/env node
/* node check.js : всё, что должно быть верно для игры «Лови кристалл».  Собирается ли rom.bin из lovi.asm, та ли программа лежит в схеме, верны ли ассемблер и модель,
   соблюдаются ли правила игры и идёт ли она на транзисторах без расхождений.  Минут пять. */
"use strict";
const fs = require("fs"), path = require("path"), { spawnSync } = require("child_process"), at = f => path.join(__dirname, f), { assemble, report } = require("./asm.js"); let bad = 0;
const say = (ok, text) => { if (!ok) bad++; console.log((ok ? "  есть  " : "  НЕТ   ") + text); }, same = (a, b) => a.length === b.length && a.every((v, i) => v === b[i] || (i & 63) === 63);          // 64-го места страницы кристалл не видит
for (const f of ["lovi.asm", "robot.asm"]) { const A = assemble(fs.readFileSync(at(f), "utf8")); if (!A.ok) console.log(report(A, f)); say(A.ok, f + " собирается"); if (f === "lovi.asm" && A.ok) say(same(A.rom, fs.readFileSync(at("rom.bin"))), "rom.bin собран из этого текста"); }
say(same(require("../lab/lab.js").programInside(), fs.readFileSync(at("rom.bin"))), "та же программа лежит в схеме, web/data/netlist.js");
for (const [f, ...a] of [["test_asm.js"], ["test_model.js", "20"], ["bot.js"], ["chip.js", "games", "1"]]) { console.log("\n" + [f, ...a].join(" ")); say(spawnSync(process.execPath, [at(f), ...a], { stdio: "inherit" }).status === 0, f); }
console.log(bad ? `\nне прошло: ${bad}` : "\nвсё верно"); process.exitCode = bad ? 1 : 0;
