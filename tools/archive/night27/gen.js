/* gen.js : programs for the exam that no game contains.  The program is written while the model carries it out: whenever the model comes to a place that is still empty, a command is drawn by lot for
   it, and jumps are led to places that are empty.  So one walk of some two thousand commands goes through nearly the whole program memory, every command in another state of the processor.
   make(seed) -> { rom, steps, cyc, covered, ram (65 digits at the start), K (the K pads: value for every eighth cycle) } */
const P = require("path").resolve(__dirname, "../../..").replace(/\\/g, "/") + "/", { SM5A, fold } = require(P + "live/ref.js");
const rng = seed => { let a = seed >>> 0; const f = () => { a = a + 0x6D2B79F5 >>> 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; const r = n => f() * n | 0; r.f = f; return r; };
const lfsr = pl => ((pl >> 1 ^ pl) & 1 ? 0 : 0x20) | (pl >> 1 & 0x1f), RING = (() => { const a = [0]; while (a.length < 63) a.push(lfsr(a[a.length - 1])); return a; })();
// ordinary commands: [weight, first byte, how many follow it, reads or writes the memory]
const OPS = [[1, 0x00, 1, 0], [2, 0x01, 1, 0], [2, 0x02, 1, 0], [1, 0x03, 1, 0], [4, 0x04, 4, 1], [2, 0x08, 1, 1], [5, 0x09, 1, 1], [2, 0x0a, 1, 0], [3, 0x0b, 1, 0], [4, 0x0c, 4, 1], [5, 0x10, 4, 1], [5, 0x14, 4, 1], [5, 0x18, 4, 1], [5, 0x1c, 4, 1], [7, 0x20, 16, 0], [7, 0x30, 16, 0], [5, 0x40, 16, 0], [1.5, 0x50, 1, 0], [1.5, 0x51, 1, 0], [2, 0x52, 1, 0], [3, 0x53, 1, 1], [4, 0x54, 4, 1],
  [1, 0x58, 1, 0], [1, 0x59, 1, 0], [2, 0x5a, 1, 0], [2, 0x5b, 1, 0], [1, 0x5c, 1, 0], [3, 0x5d, 1, 0], [6, 0x5f, 1, 0], [1, 0x5e, 1, 0], [1, 0x60, 1, 0], [2, 0x61, 1, 0], [2, 0x62, 1, 0], [2, 0x63, 1, 0], [2, 0x64, 1, 0], [.3, 0x65, 1, 0], [2, 0x66, 1, 0], [2, 0x67, 1, 0], [1, 0x68, 1, 0], [1, 0x69, 1, 0], [2, 0x6a, 1, 0], [2, 0x6b, 1, 0], [2, 0x6c, 1, 0], [2, 0x6d, 1, 0], [2, 0x70, 16, 0]];
const KEYS = [...Array(65).keys()].map(i => (i / 13 | 0) << 4 | i % 13), NUM = ["op", "prevOp", "param", "acc", "bl", "bm", "c", "cb", "mx", "skip", "halt", "rsub", "bp", "r", "gamma", "pc", "stack", "cn"];
const kTable = seed => { const r = rng(seed ^ 0x5a5a), t = new Uint8Array(256); let v = 0; for (let i = 0; i < 256; i++) { if (r(3) === 0) v = r(16); t[i] = v; } return t; };
const pTable = seed => { const r = rng(seed ^ 0x3c3c); return Uint8Array.from({ length: 256 }, () => r(4)); };          // the pins alpha and beta: a new value every fourth cycle
function make(seed, opt = {}) {
  const r = rng(seed), rom = new Uint8Array(0x740), def = new Uint8Array(0x740), m = new (opt.Model || SM5A)(rom), K = kTable(seed), W = opt.ops || OPS, TOT = W.reduce((a, o) => a + o[0], 0); let cyc = 0, kNow = 0, covered = 0, steps = 0, undone = 0, idle = 0, deepest = 0, stuck = 0; m.kval = () => kNow; const PT = pTable(seed); m.al = () => PT[(cyc - 1 & 0xffff) >> 2 & 255] & 1; m.be = () => PT[(cyc - 1 & 0xffff) >> 2 & 255] >> 1; m.gamma = 0;
  for (let p = 0; p < 29; p++) { def[p << 6 | 63] = 1; rom[p << 6 | 63] = 0x80; } const ram = KEYS.map(() => r(16)); KEYS.forEach((k, i) => { m.ram[k] = ram[i]; });
  const next = a => (a & ~63) | lfsr(a & 63), taken = a => def[a] || (m.rsub && a === home); let home = -1;                      // home: the place the subroutine comes back to; nobody else may have it
  const run = (a, lim = 63) => { let n = 0; while (n < lim && !taken(a)) { n++; a = next(a); } return n; };
  const best = (pg, low) => { let b = -1, bn = 0; pg = fold(pg << 6) >> 6; const N = low ? 16 : 63, s = r(N); for (let k = 0; k < N && bn < 16; k++) { const q = (s + k) % N, a = pg << 6 | (low ? q : RING[q]), n = run(a, 16); if (n > bn) { bn = n; b = a; } } return [b & 63, bn]; };
  let force = [0x68, 0x66, 0x5f, 0x00, 0x68, 0x00]; const log = [];
  const jump = pc => {                                          // a jump, call or return to a place with room; returns the byte for pc or -1
    const n1 = next(pc), n2 = next(n1), one = !taken(n1), two = one && !taken(n2), L = [], pg = pc >> 6; def[pc] = 1;
    const keep = (l, f) => { l.forEach(a => { def[a]++; }); const v = f(); l.forEach(a => { def[a]--; }); return v; };                  // these places are needed for the jump itself
    if (m.rsub) { const [a, n] = best(pg); if (n > 3) L.push([n / 3, [0x80 | a]]); const q = r(4), [b, k] = best(pg & ~3 | q, true); if (k > 3) L.push([k / 3, [0xc0 | q << 4 | b]]); L.push([9, [r(3) ? 0x6e : 0x6f]]); }
    else {
      const here = m.cb << 4 | m.su(), [a, n] = best(here), ssr = (m.op & 0xf0) === 0x70; if (n > 3) L.push([n / 2, [0x80 | a]]); const st = fold(m.stack & 0x7ff); if (opt.ret !== 0 && !taken(st) && run(st) > 4) L.push([12, [r(2) ? 0x6e : 0x6f]]);          // a return without a call
      if (one && run(n1) > 4) { const [c, k] = keep([n1], () => best(ssr ? here : 16)); if (k > 4) L.push([8, [0xc0 | c]]); }                 // a call needs its place to come back to
      if (one) for (let z = 0; z < 3; z++) { const s = r(16), [c, k] = keep([n1], () => best(m.cb << 4 | s)); if (k > 4) L.push([k / 3, [0x70 | s, 0x80 | c]]); if (two && run(n2) > 4) { const [c, k] = keep([n1, n2], () => best(m.cb << 4 | s)); if (k > 4) L.push([4, [0x70 | s, 0xc0 | c]]); } }
      if (two) { const s = r(16), [c, k] = keep([n1, n2], () => best((m.cb ^ 1) << 4 | s)); if (k > 4) L.push([k / 3, [0x6d, 0x70 | s, 0x80 | c]]); }
    }
    if (!L.length) return -1; let t = r.f() * L.reduce((q, l) => q + l[0], 0), l; for (l of L) if ((t -= l[0]) < 0) break; force = l[1].slice(1); return l[1][0];
  };
  const draw = pc => {                                          // an ordinary command that fits here
    const left = run(pc, 8); for (;;) { let w = r.f() * TOT, o; for (o of W) if ((w -= o[0]) < 0) break; if (o[3] && m.bl > 12 && !opt.deep) continue; const v = o[1] + r(o[2]); if ((v === 0x5e || v === 0x5f || v === 0x58) && left < 7) continue; if (v === 0x5e) force = [0x04, 0x20 | r(16)]; else if (v === 0x5f) { let p; do p = r(128); while (p === 0x5e || (p & 15) > 12 && !opt.deep); force = [p]; } else if (v === 0x58) force = [0x00]; return v; }
  };
  const goal = 1827 - (opt.leave || 60), t0 = Date.now();
  while (covered < goal) {
    const pc = fold(m.pc); let fresh = 0;
    if (!def[pc]) {
      const q = { v: NUM.map(k => m[k]), ram: m.ram.slice(), o: m.o.slice(), ox: m.ox.slice(), cyc, steps, covered, force, home, put: [] }; log.push(q); let v; const room = run(pc, 8); force = force.slice();
      if (force.length) v = force.shift(); else if (m.skip) v = [0x00, 0x30 | r(16), 0x20 | r(16), 0x80 | r(64), 0xc0 | r(64), 0x6e, 0x70 | r(16), 0x01, 0x0a, 0x5f, 0x5e][r(11)]; else { v = -1; if (room <= 5 || r(12) === 0) v = jump(pc); if (v < 0) v = draw(pc); }
      rom[pc] = v; def[pc] = 1; q.put.push(pc); fresh = 1; covered++; if ((v === 0x5e || v === 0x5f) && !m.skip) { const z = next(pc); if (!def[z]) { rom[z] = force.length ? force.shift() : 0x04; def[z] = 1; q.put.push(z); covered++; } }
    } else force = [];
    kNow = K[(cyc - 1 & 0xffff) >> 3 & 255]; m.seq = []; const sub = m.rsub; m.step(); steps++; cyc += m.seq.length; if (m.rsub && !sub) home = fold(m.stack & 0x7ff); if (m.op === 0x5e) { m.halt = false; m.acc = 0; } if (m.op === 0x58) m.skip = r(2) === 1;
    if (fresh) { idle = 0; if (covered > deepest) { deepest = covered; stuck = 0; } }
    else if (++idle > 4) {                                      // old ground: some steps are taken back and drawn again
      idle = 0; if (++undone > (opt.undo || 4000)) break; let n = 2 + r(8 + (++stuck >> 2)), q; while (n-- > 0 && log.length > 8) { q = log.pop(); for (const a of q.put) def[a] = 0; }
      if (q) { NUM.forEach((k, i) => { m[k] = q.v[i]; }); m.ram.set(q.ram); m.o.set(q.o); m.ox.set(q.ox); ({ cyc, steps, covered, force, home } = q); }
    }
  }
  // the walk ends in sleep: the picture stands still and can be compared.  If there is no room for the two bytes, some steps are taken back
  let sleeps = 0; for (let z = 0; z < 200 && log.length > 8; z++) { const pc = fold(m.pc), n = next(pc); if (!def[pc] && !taken(n) && !def[n] && !m.skip && !force.length && m.cn !== undefined | 1) { rom[pc] = 0x5e; rom[n] = 0; def[pc] = def[n] = 1; sleeps = 1; break; } const q = log.pop(); for (const a of q.put) def[a] = 0; NUM.forEach((k, i) => { m[k] = q.v[i]; }); m.ram.set(q.ram); m.o.set(q.o); m.ox.set(q.ox); ({ cyc, steps, covered, force, home } = q); }
  for (let a = 0; a < 0x740; a++) if (!def[a]) rom[a] = [0x00, 0x20 | r(16), 0x30 | r(16), 0x80 | r(64)][r(4)];
  return { rom, steps, cyc, covered, undone, ram, seed, K, pins: PT, sleeps, ms: Date.now() - t0 };
}
module.exports = { pTable, make, rng, lfsr, RING, KEYS, kTable, OPS };
if (require.main === module) for (let s = 1; s <= (+process.argv[2] || 6); s++) { const b = make(s); console.log("program", s, "commands", b.steps, "cycles", b.cyc, "places filled on the way", b.covered, "of 1827; taken back", b.undone, "times,", b.ms, "ms"); }
