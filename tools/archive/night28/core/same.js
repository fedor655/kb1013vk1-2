/* same.js : the old core (core_before.wasm) and the new one (core.wasm) side by side on the same chip.  After every step the values of ALL wires and the counts of changes of ALL wires must be the same;
   the picture on the glass, the sound, the counters and the answers of settle() as well.  Any difference ends the run with code 1.

   node same.js a                    60 000 cycles from power-on, compared after every quarter: reset, sleep and waking in the clock mode, both games, buttons
   node same.js b SEED CYCLES        other buttons, compared after every cycle
   node same.js c [FROM TO]          random programs of the exam (601 to 606) in the masks of the chip, and the factory mode in which the program comes in through the pads; after every quarter
   node same.js d all|parts|large FROM TO   random transistors taken out, burnt through and made whole again while the chip runs (all = of the whole chip, parts = without the cells of the program memory, large = of the 16 largest islands in turns: program memory, decoder, RAM...); after every quarter
   node same.js e                    20 times random levels on all wires, then 150 cycles; after every quarter
   node same.js g                    other netlists: the earlier ones of the exam, the one of the page, and that one with a program in which four of five bits are 1 (14 000 cells; the old core has room for 7000
                                     only and writes over its own memory, so it is compared with the old source built with more room, frozen/core_before_more_room.rs); after every quarter
   node same.js f                    what else the scripts may do: stepping by single units of time, counting of quiet changes, inputs that change several times or in the middle, wires of the chip forced from outside, loading a state while changes are on their way, the netlist of the page

   CORE=file: another new core.   Everything that is read lies in this folder (frozen/ = copies of the driver, the netlists and the exam tools as they were on 29 December). */
const fs = require("fs"), path = require("path"), D = __dirname + "/", F = D + "frozen/tools/dbg/night27/"; process.env.TESTNET = "1"; process.env.NETDIR = "netn"; try { require("os").setPriority(10); } catch { }
const lab = require(F + "lab.js"), { HEAD, D0, NID, NOT, headFor, SM5X, ALPHA, BETA, TPAD, snapshot, P } = lab, { make, KEYS } = require(F + "gen.js"), { Chip, unpack } = require(P + "live/chip.js");
const OLD = fs.readFileSync(D + "core_before.wasm"), NEW = fs.readFileSync(process.env.CORE || D + "core.wasm"), rng = seed => { let a = seed >>> 0; return n => { a = a + 0x6D2B79F5 >>> 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) % n; }; };

async function chip(wasm, head, more) {                          // more = further wires that are driven from outside (they must be declared before the chip is built)
  const c = new Chip(); c.head = head; c.d = unpack(head); if (more) c.d.vss = Uint32Array.from([...c.d.vss, ...more]); c.x = (await WebAssembly.instantiate(wasm, {})).instance.exports; c.build(); return c;
}
let A, B, steps = 0, where = "", watch = 0; const both = f => { const a = f(A), b = f(B); return [a, b]; };
async function pair(head = HEAD, more = null, old = OLD) { A = await chip(old, head, more); B = await chip(NEW, head, more); same("the chip has been built"); }
function stop(what, l) { console.log(`DIFFERENT ${what}: ${where}, after ${steps} comparisons, cycle ${A.x.cycles()} quarter ${A.x.quarter_no()}`, l || ""); process.exit(1); }
const mem = (c, p, n) => Buffer.from(c.x.memory.buffer, p, n);
function same(w) {
  if (w) where = w; steps++; const n = A.n, a = mem(A, A.x.vals(), n), b = mem(B, B.x.vals(), n);
  if (a.compare(b)) { const l = []; for (let i = 0; i < n; i++) if (a[i] !== b[i]) l.push(i + ":" + a[i] + b[i]); stop(l.length + " wires have other values", l.slice(0, 24).join(" ")); }
  const s = mem(A, A.x.toggles(), 4 * n), t = mem(B, B.x.toggles(), 4 * n); if (s.compare(t)) { const l = []; for (let i = 0; i < n; i++) if (s.readUInt32LE(4 * i) !== t.readUInt32LE(4 * i)) l.push(`${i}: ${s.readUInt32LE(4 * i)} ${t.readUInt32LE(4 * i)}`); stop(l.length + " wires changed another number of times", l.slice(0, 12).join("  ")); }
  for (const f of ["unsettled", "cycles", "quarter_no", "awake", "sound_n", "cuts"]) if (A.x[f]() !== B.x[f]()) stop(f, A.x[f]() + " " + B.x[f]());
  if (steps % 64 === 0) { for (const f of ["lcd_on", "lcd_total"]) if (mem(A, A.x[f](), 288).compare(mem(B, B.x[f](), 288))) stop(f); if (mem(A, A.x.probe_out(), 20).compare(mem(B, B.x.probe_out(), 20))) stop("probe"); const g = steps * 7919 % n; if (A.x.get(g) !== B.x.get(g)) stop("get"); if (steps % 4096 === 0 && mem(A, A.x.sound(), 65536).compare(mem(B, B.x.sound(), 65536))) stop("sound"); }
}
const settle = (max = 6000) => { const [a, b] = both(c => c.x.settle(max)); if (a !== b) stop("settle answers", a + " " + b); return a; };
const quarter = () => { both(c => c.x.tick()); const r = settle(); both(c => c.x.tock()); same(); return r; };
const cycles = n => { for (let i = 0; i < 4 * n; i++) quarter(); }, rows = (a, b) => both(c => c.x.rows(a, b)), power = () => { both(c => c.power()); same("power-on"); };
const tap = (a, b, on, off) => { rows(a, b); cycles(on); rows(0, 0); cycles(off); };
const load = (v, w) => { both(c => { c.x.vals(); new Uint8Array(c.x.memory.buffer, c.x.vals(), c.n).set(v); c.x.set_all(); }); same(w); };
const probes = () => { const r = HEAD.reg, io = D0.io, l = [...r.dv, r.gm, ...r.pl, ...r.pg, ...r.ir, ...r.acc, r.skp, r.cry, io[13], io[14], io[12], io[2], io[3]]; both(c => new Uint32Array(c.x.memory.buffer, c.x.probe_nets(), 37).set(l)); };

/* the transistors of the n largest islands (wires that hang together through transistors, cut at everything that is driven) in the numbers of the core: first those of the netlist, then the cells of the program memory pair by pair */
function largest(n) {
  const d = D0, ea = Array.from(d.a.subarray(0, HEAD.nd)), eb = Array.from(d.b.subarray(0, HEAD.nd)); for (let p = 0; p < HEAD.np; p++) for (let j = 0; j < 64; j++) if (d.rm[2 * p + (j >> 5)] >>> (j & 31) & 1) { ea.push(d.ra[p]); eb.push(d.rb[p]); }
  const up = Int32Array.from({ length: A.n }, (_, i) => i), find = x => { while (up[x] !== x) x = up[x] = up[up[x]]; return x; }, io = d.io, driven = new Uint8Array(A.n), l = new Map(); for (const w of [...d.vdd, ...d.vss, io[0], io[1], io[4], io[5], io[6], io[7]]) driven[w] = 1;
  ea.forEach((a, t) => { const b = eb[t]; if (!driven[a] && !driven[b]) up[find(a)] = find(b); }); ea.forEach((a, t) => { const w = driven[a] ? eb[t] : a; if (driven[w]) return; const k = find(w); if (!l.has(k)) l.set(k, []); l.get(k).push(t); });
  const o = [...l.values()].sort((x, y) => y.length - x.length).slice(0, n); console.log(`  ${ea.length} transistors (${HEAD.nt}); the largest islands have ${o.map(x => x.length).join(" ")}`); return o;
}
const parts = {
  async a() {
    await pair(); probes(); power(); where = "reset"; cycles(8300); where = "clock mode: the chip sleeps and wakes up every second"; cycles(12000); const s = A.x.awake() / A.x.cycles(); where = "game B"; tap(0, 1, 1500, 1500); tap(0, 2, 1500, 1500); const r = rng(1);
    for (let i = 0; A.x.cycles() < 42000; i++) tap(1 << r(4), 0, 300 + r(1200), 200 + r(900)); where = "back to the time, asleep again"; tap(0, 4, 1500, 5000); where = "game A"; tap(0, 1, 1500, 2500); while (A.x.cycles() < 60000) tap(1 << r(4), 0, 300 + r(900), 200 + r(700));
    return `awake ${(100 * s).toFixed(0)} % of the time before the first game, ${(100 * A.x.awake() / A.x.cycles()).toFixed(0)} % in all`;
  },
  async b(seed = 2, n = 100000) {
    await pair(); probes(); const r = rng(+seed); power(); const run = m => { for (let i = 0; i < m; i += 1) { if (r(2)) both(c => c.x.run(1)); else both(c => c.x.step_cycle()); same(); } }; where = "buttons by lot, seed " + seed; run(8300 + r(3000)); let was = 0, slept = 0;
    while (A.x.cycles() < n) { const k = r(12), hold = 60 + r(1400); if (k < 8) rows(1 << r(4), 0); else if (k < 10) rows(r(16), 0); else rows(r(3) ? 0 : 1 << r(4), 1 << r(4)); run(hold); rows(0, 0); run(k === 11 ? 200 + r(9000) : 40 + r(700)); } return `awake ${(100 * A.x.awake() / A.x.cycles()).toFixed(0)} % of the time`;
  },
  async c(from = 601, to = 606) {
    const snap = await snapshot(); let n = 0; const ramOf = (st, p) => { HEAD.reg.ram.forEach((l, i) => { const v = p.ram[KEYS.indexOf(HEAD.reg.ramkey[i])]; l.forEach((q, b) => { st[q] = v >> b & 1; st[NOT[i][b]] = 1 - (v >> b & 1); }); }); return st; };
    for (let s = +from; s <= +to; s++) for (const outside of s % 3 === 0 ? [false, true] : [false]) {                       // every third program once more in the factory mode
      const p = make(s, { undo: 1500, Model: SM5X }), pads = Array(8); if (outside) { const { PADS, bitOf } = require(F + "tmode.js"); for (const q in PADS) pads[bitOf[q]] = NID.get(+q); }
      await pair(headFor(outside ? make(s + 5000, { undo: 20, Model: SM5X }).rom : p.rom), [ALPHA, BETA, TPAD, ...(outside ? pads : [])]); probes(); where = `program ${s}${outside ? " through the pads" : ""}`; both(c => c.x.drive(TPAD, outside ? 0 : 1)); settle(200000); same();
      if (outside) { for (const w of pads) both(c => c.x.drive(w, 1)); both(c => { c.refresh(); c.first = ramOf(c.val.slice(), p); }); power(); where = `program ${s} through the pads`; } else { load(ramOf(snap.slice(), p), where); both(c => c.x.phase(0)); settle(200000); same(); }
      const N = p.cyc + (outside ? 1200 : 900), io = D0.io; let slept = 0; for (let t = 0; t < N; t++) {
        const k = t < p.cyc ? p.K[t >> 3 & 255] : t > p.cyc + 400 ? 5 : 0, q = p.pins[t >> 2 & 255]; both(c => { for (let i = 0; i < 4; i++) c.x.drive(io[4 + i], k >> i & 1); c.x.drive(ALPHA, q & 1); c.x.drive(BETA, q >> 1); });
        for (let z = 0; z < 4; z++) { if (outside && z === 1) { A.refresh(); const a = A.addr(), v = A.asleep() ? 0 : p.rom[a < 0x700 ? a : 0x700 | a & 63]; both(c => { for (let b = 0; b < 8; b++) c.x.drive(pads[b], 1 - (v >> b & 1)); }); } both(c => c.x.step_quarter()); same(); } slept += A.asleep(); }
      n++; console.log(`  ${where}: ${N} cycles, asleep ${slept}, the same`);
    } return n + " runs";
  },
  async d(which = "all", from = 0, to = 64) {
    await pair(); probes(); power(); cycles(8300); tap(0, 1, 1500, 1500); tap(0, 2, 1500, 700); A.refresh(); const good = A.val.slice(), r = rng(which === "all" ? 77 : 78); let odd = 0;
    const big = which === "large" ? largest(16) : null, list = Array.from({ length: +to }, (_, i) => big ? big[i % 16][r(big[i % 16].length)] : r(which === "all" ? HEAD.nt : HEAD.nd));
    for (let i = +from; i < +to; i++) {
      const t = list[i], w = `transistor ${t} (${i})`; load(good, w + ": a healthy chip"); both(c => c.x.phase(0)); const q = rng(1000 + i), go = n => { rows(1 << q(4), 0); for (let z = 0; z < n; z++) quarter(); rows(0, 0); for (let z = 0; z < n / 2; z++) quarter(); }; go(20 + q(30)); const bad = A.x.unsettled();
      for (const [m, what] of [[1, "taken out"], [2, "burnt through"], [1, "taken out again"], [0, "whole again"]]) { where = `${w} ${what}`; both(c => c.cut(t, m)); same(); go(m ? 60 + q(60) : 90 + q(60)); } if (A.x.unsettled() !== bad) odd++;
    } return `${to - from} transistors, ${odd} of them made the chip restless`;
  },
  async e() {
    await pair(); probes(); power(); let still = 0; for (let i = 0; i < 20; i++) { const r = rng(500 + i), v = new Uint8Array(A.n).map(() => r(2)); cycles(r(40)); for (let z = r(4); z; z--) quarter(); load(v, `random levels ${i}`); both(c => c.x.phase(0)); const u = settle(200000); same(); still += !u; rows(r(3) ? 1 << r(4) : 0, 0); cycles(150); rows(0, 0); if (i % 4 === 3) { power(); cycles(200); } } return `${still} of 20 came to rest at once`;
  },
  async f() {
    await pair(); probes(); power(); cycles(8300); tap(0, 1, 1500, 900); tap(0, 2, 1500, 900); const r = rng(9);
    where = "single units of time"; for (let i = 0; i < 400; i++) { both(c => c.x.tick()); let u = 1, n = 0; while (u && n++ < 6000) { u = settle(1); same(); } both(c => c.x.tock()); }
    where = "pieces of a quarter"; for (let i = 0; i < 2000; i++) { if (i % 100 === 0) both(c => c.x.max_bits(6 + r(12))); both(c => c.x.tick()); while (settle(1 + r(60))) same(); both(c => c.x.tock()); same(); }
    both(c => c.x.max_bits(16)); where = "quiet changes are counted"; both(c => c.x.count_quiet(1)); tap(1, 0, 900, 900); both(c => c.x.count_quiet(0)); tap(2, 0, 200, 200); both(c => c.x.count_quiet(1)); tap(4, 0, 200, 200);
    where = "inputs change several times or in the middle of a quarter"; const io = D0.io; for (let i = 0; i < 1500; i++) { both(c => c.x.tick()); settle(r(3) ? 6000 : r(90)); for (let z = r(4); z; z--) { const k = 4 + r(4), v = r(2); both(c => c.x.drive(io[k], v)); if (r(3) === 0) settle(r(40)); } if (r(40) === 0) { const v = r(2); both(c => c.x.drive(io[1], v)); } settle(); both(c => c.x.tock()); same(); } both(c => c.x.drive(io[1], 0)); power(); cycles(8300);
    where = "wires of the chip forced from outside"; const all = Array.from({ length: A.n }, (_, i) => i); for (let i = 0; i < 260; i++) { const n = all[r(A.n)], v = r(2); if (D0.vdd.includes(n) || D0.vss.includes(n)) continue; where = `wire ${n} forced to ${v} (${i})`; both(c => c.x.tick()); settle(r(130)); both(c => c.x.drive(n, v)); same(); if (r(2)) { settle(r(30)); both(c => c.x.drive(n, 1 - v)); same(); } settle(); both(c => c.x.tock()); same(); cycles(3); if (i % 20 === 19) { A.refresh(); load(A.val.slice(), "loaded again"); both(c => c.x.phase(0)); cycles(5); } }
    await pair(); probes(); power(); cycles(8300); tap(0, 1, 1500, 600); where = "a state is loaded while changes are on their way"; for (let i = 0; i < 300; i++) { both(c => c.x.tick()); settle(r(100)); A.refresh(); const v = A.val.slice(); for (let z = r(30); z; z--) v[r(A.n)] ^= 1; load(v); settle(); both(c => c.x.tock()); same(); cycles(2); }
    return "";
  },
  async g() {
    const r = rng(11), { withProgram, programOf } = require(P + "live/chip.js"), read = f => { eval(fs.readFileSync(P + f, "utf8")); return window.CHIP; }, out = [];
    const go = (name, head) => { where = name; power(); cycles(8300); tap(0, 1, 1500, 900); tap(0, 4, 1500, 900); for (let i = 0; i < 4; i++) tap(1 << r(4), 0, 500, 500); out.push(`${name}: ${head.n} wires, ${head.nt} transistors`); console.log("  " + out[out.length - 1] + ", the same"); };
    for (const [name, f] of [["net", "tools/dbg/night27/net/data/netlist.js"], ["net, usual", "tools/dbg/night27/net/data/netlist_usual.js"], ["netn, usual", "tools/dbg/night27/netn/data/netlist_usual.js"], ["the netlist of the page", "live/data/netlist.js"]]) { const h = read(f); await pair(h); go(name, h); }
    const page = read("live/data/netlist.js"), own = programOf(page), dense = withProgram(page, own.map(v => { for (let i = 0; i < 3; i++) if (r(4)) v |= r(256); return v | r(256); })); await pair(dense, null, fs.readFileSync(D + "frozen/core_before_more_room.wasm")); go("a dense program", dense); return out.length + " chips";
  },
};
(async () => { const t0 = Date.now(), [w = "a", ...a] = process.argv.slice(2), r = await parts[w](...a); if (mem(A, A.x.sound(), 65536).compare(mem(B, B.x.sound(), 65536))) stop("sound"); console.log(`${[w, ...a].join(" ")}: the same after every one of ${steps} comparisons, ${A.x.cycles()} cycles, unsettled ${A.x.unsettled()} ${B.x.unsettled()}; ${r || ""}  (${((Date.now() - t0) / 1000).toFixed(0)} s, memory of the new core ${(B.x.memory.buffer.byteLength / 1e6).toFixed(1)} MB, of the old one ${(A.x.memory.buffer.byteLength / 1e6).toFixed(1)} MB)`); })();
