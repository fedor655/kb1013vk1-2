// node exam2.js from to [lines of the log] [q] [deep] : the transistors carry out programs that are in no game; the model goes along step by step, at the end the chip falls asleep and its picture is compared
const { load, Exam, dis, SM5X } = require("./lab.js"), { make } = require("./gen.js");
(async () => {
  let bad = 0, n = 0, cyc = 0, pics = 0; const t0 = Date.now(), [from, to, lines = 9] = process.argv.slice(2).map(Number), q = process.argv.includes("q"), deep = process.argv.includes("deep"), cov = new Uint32Array(256), S = {};
  for (let s = from; s <= to; s++) {
    const p = make(s, { undo: 1500, Model: SM5X, deep }), c = await load(p), e = new Exam(c, p.rom, p.K); e.pins = p.pins; if (p.sleeps && !deep) e.end = p.cyc; let w = null, i = 0, pic = null; for (; i < p.cyc + 900 && !w; i++) { w = e.step(); if (e.asleep && !e.at0) e.at0 = i; if (e.at0 && i === e.at0 + 100) c.lcd(); if (e.at0 && i === e.at0 + 612) { if (e.asleep) { pic = e.picture2(); pics++; } break; } } n += e.n; cyc += i; for (const k in e.st) S[k] = (S[k] || 0) + e.st[k];
    if (w || e.state !== "ok" || pic && pic.length) { bad++; console.log(`program ${s}: DIFFERENCE after ${e.n} commands (${i} cycles, state ${e.state}): ${w ? w.kind + ": " + w.text : ""} ${pic && pic.length ? "picture, bp " + e.r.bp + ": " + pic.length + " figures: " + pic.slice(0, 6).join(", ") : ""}; chip at ${(e.addr || 0).toString(16)}:${(e.ir || 0).toString(16)}`); if (w && w.kind === "экран") console.log("     W' of the chip", e.wp(), "model", Array.from(e.r.ox).map(v => v.toString(16)).join(""), "mx", e.r.mx, "cn", +!!e.r.cn); if (w) console.log(e.log.slice(-lines).map(l => "    " + l).join("\n")); }
    else if (!q) console.log(`program ${s}: no difference, ${e.n} commands, places ${e.cov.size} (walk ${p.covered}), memory checks ${e.mem}, picture ${pic ? "same, bp " + e.r.bp : "-"}, unsettled ${c.x.unsettled()}`);
  }
  console.log("programs", to - from + 1, "with a difference", bad, "| commands", n, "cycles", cyc, "pictures", pics, "|", ((Date.now() - t0) / 1000).toFixed(0) + " s", JSON.stringify(S));
})();
