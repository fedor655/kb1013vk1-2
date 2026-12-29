// edges.js : the parts at the edge of the die that joined the netlist in build t114n (night28/edge28.py): do they do what they are for?   TESTNET=1 NETDIR=netn node edges.js
const path = require("path"), lab = require("../night27/lab.js"), { make } = require("../night27/gen.js"), { NID, HEAD, D0, P, Chip, WASM, SM5X, load, Exam } = lab, fs = require("fs"), { unpack } = require(P + "live/chip.js");
const J = JSON.parse(fs.readFileSync(P + "chip/chip_netlist_t114n_prom.json")), T = J.transistors, pad = Object.fromEntries(J.pads.map(p => [p.name, NID.get(p.net)])), at = (x, y, ty) => { const t = T.filter(t => t.type === ty).reduce((a, b) => (a.x - x) ** 2 + (a.y - y) ** 2 < (b.x - x) ** 2 + (b.y - y) ** 2 ? a : b); if (Math.hypot(t.x - x, t.y - y) > 3) throw Error(`${ty} ${x} ${y}`); return NID.get(t.g); };
let seed = 7; const rnd = () => (seed = seed * 1103515245 + 12345 & 0x7fffffff) / 0x7fffffff; let bad = 0; const say = (n, ok, t) => { if (!ok) bad++; console.log((ok ? "ok   " : "WRONG ") + n + ": " + t); };
(async () => {
  // 1. five pads hang in the air, all wires start at random levels
  const want = { T: 1, "ROM out": 1, BA: 1, B: 1, ACL: 0 }, count = {}; const c = new Chip(); c.head = HEAD; c.d = unpack(HEAD); c.d.io = Uint32Array.from(c.d.io); c.d.io[1] = c.d.vss[0]; const m = await WebAssembly.instantiate(WASM, {}); c.x = (m.instance || m).exports; c.build();
  for (let k = 0; k < 40; k++) { c.x.vals(); c.views(); for (let i = 0; i < c.n; i++) c.val[i] = rnd() < .5 ? 0 : 1; c.x.set_all(); c.x.settle(400000); for (const n in want) count[n] = (count[n] || 0) + (c.x.get(pad[n]) === want[n]); }
  for (const n in want) say(`pad ${n} left open`, count[n] === 40, `goes to ${want[n]} by itself ${count[n]} times of 40`);
  // 2. while random programs run: both sound pads follow the sound wire, the quartz amplifier passes the clock on, H1 and H2 stand on one level at a time
  const snd = at(9229.5, 6584.5, "n"), K = at(8632.5, 6730.5, "p"), keys = { H1: { up: [at(6468, 7051, "p"), 0], down: [at(6655, 7110, "n"), 1], mid: [at(6906, 7000, "n"), 1, at(6931, 7000, "n"), 1] }, H2: { up: [at(7320, 7038, "p"), 0], down: [at(7520.5, 7107, "n"), 1], mid: [at(7780, 7015, "n"), 1, at(7784, 7050, "n"), 1] } };
  let q = 0, s = 0, o = 0, high = 0; const lev = { H1: {}, H2: {} };
  for (const n of [601, 602, 604]) {
    const p = make(n, { undo: 1500, Model: SM5X }), c = await load(p), e = new Exam(c, p.rom, p.K), g = i => c.x.get(i); e.pins = p.pins;
    e.feed = () => { do { q++; const v = g(snd); high += v; s += g(pad["R1"]) === 1 - v && g(pad["R1 strong"]) === 1 - v; o += g(pad.OSCOUT) === 1 - g(pad.OSCIN) && g(K) === g(pad.OSCIN); for (const h in keys) { const on = Object.entries(keys[h]).filter(([, a]) => { for (let i = 0; i < a.length; i += 2) if (g(a[i]) !== a[i + 1]) return false; return true; }).map(x => x[0]).join("+") || "none"; lev[h][on] = (lev[h][on] || 0) + 1; } } while (c.x.step_quarter()); };
    for (let i = 0; i < 1500; i++) if (e.step()) { say("program " + n, false, "difference"); break; }
  }
  say("both sound pads", s === q, `opposite to the sound wire ${s} quarters of ${q}, the wire was high ${high}`); say("quartz amplifier", o === q, `out = NOT in, clock generator gets the clock ${o} of ${q}`);
  for (const h in lev) say(`common electrode ${h}`, Object.keys(lev[h]).every(k => !k.includes("+") && k !== "none"), JSON.stringify(lev[h]));
  console.log(bad ? bad + " WRONG" : "all as it should be"); process.exitCode = bad ? 1 : 0;
})();
