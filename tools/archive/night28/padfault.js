// padfault.js part of : the transistors that stayed silent in the fault test, and the 11 new ones, cut out once more; this time the levels of the PADS are compared (the earlier test looked at the wires in front of the last keys).
// The middle level VM is driven once low and once high: while a common electrode stands on the middle level it must follow VM.   TESTNET=1 NETDIR=netn node padfault.js 0 3
const fs = require("fs"), lab = require("../night27/lab.js"), { make } = require("../night27/gen.js"), { NID, HEAD, RAW, D0, P, Chip, WASM, SM5X, headFor, snapshot } = lab, { unpack } = require(P + "live/chip.js");
const J = JSON.parse(fs.readFileSync(P + "chip/chip_netlist_t114n_prom.json")), pad = J.pads.filter(p => !["VDD", "VSS", "VM"].includes(p.name)), id = n => NID.get(n), idx = pad.map(p => id(p.net)), VM = id(J.pads.find(p => p.name === "VM").net), PULL = ["T", "ROM out", "BA", "B", "ACL"];
const F = JSON.parse(fs.readFileSync(P + "live/data/faults.js", "utf8").replace(/^[^{]*/, "").replace(/;?\s*$/, "")), kind = Buffer.from(F.kind, "base64"), part = +process.argv[2], of = +process.argv[3], N = 1400;
const near = i => !process.env.NEAR || D0.x[i] > 6300 && D0.x[i] < 7900 && D0.y[i] > 6800 && D0.y[i] < 7150; let list = []; for (let i = 0; i < 8464; i++) if (kind[i] === 0) list.push(i); for (let i = 8464; i < HEAD.nd; i++) list.push(i); list = list.filter(near);
async function chip(head, vm) {                                  // all five service pads hang in the air, K and the reset are held as in the handheld
  const c = new Chip(); c.head = head; c.d = unpack(head); { const k = vm ? "vdd" : "vss"; c.d[k] = Uint32Array.from([...c.d[k], VM]); }          // VM has no gate on it: the core takes the level of such a wire once and for all when it is built
  const m = await WebAssembly.instantiate(WASM, {}); c.x = (m.instance || m).exports; c.build(); c.x.drive(VM, vm); return c; }
(async () => {
  const snap = await snapshot(), out = {}, progs = [601, 604].map(s => make(s, { undo: 1500, Model: SM5X }));
  for (const vm of [0, 1]) for (const p of progs) {
    const c = await chip(headFor(p.rom), vm), x = c.x, start = () => { c.views(); c.x.vals(); c.val.set(snap); for (const v of [VM]) c.val[v] = vm; x.set_all(); x.phase(0); x.settle(200000); };
    const run = ref => { const a = ref ? null : new Uint8Array(N * 4 * idx.length); start(); for (let q = 0; q < N * 4; q++) { if (!(q & 3)) { const k = p.K[q >> 5 & 255]; for (let i = 0; i < 4; i++) x.drive(c.io[4 + i], k >> i & 1); } x.step_quarter(); for (let j = 0; j < idx.length; j++) { const v = x.get(idx[j]); if (a) a[q * idx.length + j] = v; else if (ref[q * idx.length + j] !== v) return [q >> 2, pad[j].name]; } } return a; };
    const ref = run(null); let mid = 0; { const j = pad.findIndex(p => p.name === "H1"); for (let q = 0; q < N * 4; q++) mid += ref[q * idx.length + j] === vm; } if (part === 0) console.log(`VM ${vm}: H1 on this level ${mid} quarters of ${N * 4}`);
    list.forEach((i, n) => { if (n % of !== part || out[i]) return; c.cut(i, 1); const r = run(ref); c.cut(i, 0); if (Array.isArray(r)) out[i] = r; });
  }
  console.log(JSON.stringify(out));
})();
