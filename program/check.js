#!/usr/bin/env node
/* node check.js : полная проверка программы «Волк и яйца»: собираются ли game.asm и example.asm, совпадает ли rom.bin с текстом, та ли программа записана в схеме, верны ли ассемблер и модель,
   соблюдаются ли правила на модели и совпадает ли работа транзисторов с моделью.  Занимает несколько минут. */
"use strict";
const fs = require("fs"), path = require("path"), { spawnSync } = require("child_process"), at = f => path.join(__dirname, f), { assemble, report } = require("./asm.js"); let bad = 0;
const say = (ok, text) => { if (!ok) bad++; console.log((ok ? "  верно   " : "  ОШИБКА  ") + text); }, same = (a, b) => a.length === b.length && a.every((v, i) => v === b[i] || (i & 63) === 63);          // 64-е место каждой страницы недостижимо и не сравнивается
for (const f of ["game.asm", "example.asm"]) { const A = assemble(fs.readFileSync(at(f), "utf8")); if (!A.ok) console.log(report(A, f)); say(A.ok, f + " собирается"); if (f === "game.asm" && A.ok) say(same(A.rom, fs.readFileSync(at("rom.bin"))), "rom.bin совпадает с собранной программой"); }
say(same(require("./where.js").programInside(), fs.readFileSync(at("rom.bin"))), "в схеме, web/data/netlist.js, записана эта же программа");
{ const about = JSON.parse(fs.readFileSync(at("about.json"), "utf8")), A = assemble(fs.readFileSync(at("game.asm"), "utf8")), used = new Set(Object.values(A.cells).map(a => `${a >= 0x50 ? 4 : a >> 4}.${(a & 15).toString(16).toUpperCase()}`)), lost = [...used].filter(k => !about.notes[k]), extra = Object.keys(about.notes).filter(k => !used.has(k)); say(!lost.length && !extra.length, `about.json описывает все ячейки программы, ${used.size}${lost.length ? "; нет описания: " + lost.join(", ") : ""}${extra.length ? "; лишние: " + extra.join(", ") : ""}`); }
for (const [f, ...a] of [["test_asm.js"], ["test_model.js", "20"], ["bot.js"], ["chip.js"]]) { console.log("\n" + [f, ...a].join(" ")); say(spawnSync(process.execPath, [at(f), ...a], { stdio: "inherit" }).status === 0, f); }
console.log(bad ? `\nне прошло проверок: ${bad}` : "\nвсе проверки прошли"); process.exitCode = bad ? 1 : 0;
