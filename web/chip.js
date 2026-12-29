/* chip.js : the transistor netlist of the KB1013VK1-2 running in the browser (or Node): core.wasm + data/netlist.js.
   chipLib()    -> { Chip, b64 }      const c = await Chip.create(head, wasmBytes); c.power(); c.run(100); c.addr(); c.lcd();
   chipWorker() -> the same in a background thread; it posts the state of all wires about sixty times a second and compares the chip with the model of ref.js */
function chipLib() {
  "use strict";
  const b64 = s => { if (typeof Buffer !== "undefined") { const b = Buffer.from(s, "base64"); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); } const t = atob(s), a = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) a[i] = t.charCodeAt(i); return a.buffer; };
  const TA = { uint8: Uint8Array, uint16: Uint16Array, uint32: Uint32Array, int32: Int32Array, float32: Float32Array };
  function unpack(head) { const H = head.blocks, raw = typeof head.data === "string" ? b64(head.data) : head.data, d = {}; for (const k in H) d[k] = new TA[H[k][2]](raw, H[k][0], H[k][1]); return d; }
  /* The program memory: 232 pairs of strips, each pair is one bit of one page; a p transistor between them on row r = this bit of byte r of the page is 1.
     programOf(head) -> the 1856 bytes in the masks;  withProgram(head, bytes) -> the same chip with another program.  The 64th place of a page lies outside the way of the step counter and always holds 80 */
  function programOf(head) { const d = unpack(head), rom = new Uint8Array(0x740); for (let p = 0; p < head.np; p++) { const g = d.rombit[p] & 7, pg = d.rombit[p] >> 3; for (let r = 0; r < 64; r++) if (d.rm[2 * p + (r >> 5)] >>> (r & 31) & 1) rom[pg << 6 | r] |= 1 << g; } return rom; }
  function withProgram(head, rom) {
    const d = unpack(head), nd = head.nd, rm = new Uint32Array(2 * head.np), C = [], [sx, sy] = head.reg.slope;
    for (let p = 0; p < head.np; p++) { const g = d.rombit[p] & 7, pg = d.rombit[p] >> 3; for (let r = 0; r < 64; r++) if ((r === 63 ? 0x80 : rom[pg << 6 | r]) >> g & 1) { rm[2 * p + (r >> 5)] |= 1 << (r & 31); const x = d.romx[p] + sx * (d.romy[r] - 5750); C.push([0, d.wl[r], d.ra[p], d.rb[p], Math.round(x), Math.round(d.romy[r] + sy * (x - 4640)), 8, 3]); } }
    const all = { rm }; ["type", "gate", "a", "b", "x", "y", "w", "h"].forEach((k, i) => { const v = new d[k].constructor(nd + C.length); v.set(d[k].subarray(0, nd)); C.forEach((c, n) => { v[nd + n] = c[i]; }); all[k] = v; });
    const blocks = {}; let at = 0; for (const k in head.blocks) { const v = all[k] || d[k]; at = at + 7 & ~7; blocks[k] = [at, v.length, head.blocks[k][2]]; at += v.byteLength; } const data = new ArrayBuffer(at); for (const k in blocks) new TA[blocks[k][2]](data, blocks[k][0], blocks[k][1]).set(all[k] || d[k]);
    return { ...head, nt: nd + C.length, blocks, data };
  }
  class Chip {
    static async create(head, wasm) { const c = new Chip(); c.head = head; c.d = unpack(head); const m = await WebAssembly.instantiate(wasm, {}); c.x = m.instance ? m.instance.exports : m.exports; c.build(); return c; }
    put(a, T) { const p = this.x.alloc(a.length * T.BYTES_PER_ELEMENT); new T(this.x.memory.buffer, p, a.length).set(a); return p; }
    build() {
      const x = this.x, d = this.d, h = this.head, nd = h.nd; this.n = h.n; this.nt = h.nt; this.io = d.io;
      x.init(h.n, nd, this.put(d.type.subarray(0, nd), Uint8Array), this.put(d.gate.subarray(0, nd), Uint32Array), this.put(d.a.subarray(0, nd), Uint32Array), this.put(d.b.subarray(0, nd), Uint32Array), this.put(d.cond, Float32Array), this.put(d.cap, Float32Array), this.put(d.delay, Uint32Array));
      const lo = new Uint32Array(h.np), hi = new Uint32Array(h.np); for (let i = 0; i < h.np; i++) { lo[i] = d.rm[2 * i]; hi[i] = d.rm[2 * i + 1]; }
      x.rom(h.np, this.put(d.ra, Uint32Array), this.put(d.rb, Uint32Array), this.put(lo, Uint32Array), this.put(hi, Uint32Array), this.put(d.wl, Int32Array), h.romc);
      new Uint32Array(x.memory.buffer, x.io(), d.io.length).set(d.io); 
      for (const n of d.vdd) x.drive(n, 1); for (const n of [...d.vss, d.io[0], d.io[1], d.io[4], d.io[5], d.io[6], d.io[7]]) x.drive(n, 0);          // supplies and inputs; the first settle cuts the chip into islands
      x.settle(200000); this.views(); this.refresh(); this.first = this.val.slice(); this.broken = new Map();
    }
    /* the ROM cells stand in the core pair by pair of strips, from the lowest word line to the highest; everywhere else in the order of the transistors */
    place(i) {
      const h = this.head, d = this.d; if (i < h.nd) return i; if (!this.romAt) { this.romAt = new Map(); let k = h.nd; for (let p = 0; p < h.np; p++) for (let j = 0; j < 64; j++) if (d.rm[2 * p + (j >> 5)] >>> (j & 31) & 1) this.romAt.set(d.ra[p] + "," + d.rb[p] + "," + d.wl[j], k++); }
      const a = Math.min(d.a[i], d.b[i]), b = Math.max(d.a[i], d.b[i]); return this.romAt.get(a + "," + b + "," + d.gate[i]);
    }
    /* breaks transistor i: 1 = taken out, 2 = burnt through, 0 = whole again */
    cut(i, mode) { const k = this.place(i); if (k === undefined) return false; this.x.cut(k, mode); if (mode) this.broken.set(i, mode); else this.broken.delete(i); return true; }
    views() { const x = this.x, b = x.memory.buffer; this.val = new Uint8Array(b, x.vals(), this.n); this.tog = new Uint32Array(b, x.toggles(), this.n); this.on = new Uint32Array(b, x.lcd_on(), 72); this.tot = new Uint32Array(b, x.lcd_total(), 72); this.snd = new Uint8Array(b, x.sound(), 65536); }
    /* power-on: the reset pad is held high for six machine cycles; the chip counts the rest of the reset with its own divider (8171 cycles) */
    power() {
      const x = this.x, io = this.io; this.refresh(); if (this.val.buffer !== x.memory.buffer) this.views(); this.val.set(this.first); x.set_all(); x.phase(0); x.drive(io[0], 0); x.settle(200000);          // as if the battery had just been put in
      x.drive(io[1], 1); x.run(6); for (let q = 0; q < 4 && (x.get(io[13]) || x.get(io[14])); q++) { x.tick(); x.settle(6000); x.tock(); }
      x.phase(0); x.drive(io[1], 0);
    }
    run(n) { this.x.run(n); if (this.val.buffer !== this.x.memory.buffer) this.views(); }
    quarter() { const x = this.x; x.tick(); x.settle(6000); x.tock(); }
    bits(l, inv) { let v = 0; for (let i = 0; i < l.length; i++) v |= (this.val[l[i]] ^ (inv ? 1 : 0)) << i; return v; }
    addr() { const r = this.head.reg, g = this.bits(r.pg); return ((g >> 4 ^ 1) << 10) | (g & 15) << 6 | this.bits(r.pl, true); }
    ir() { return this.bits(this.head.reg.ir); }
    acc() { return this.bits(this.head.reg.acc, true); }
    ram() { const r = this.head.reg; return r.ram.map(l => this.bits(l)); }
    /* the values live inside the islands of the core: this brings them into val (and the counts of changes into tog); addr(), ir(), acc(), ram() read val */
    refresh() { this.x.vals(); if (this.val.buffer !== this.x.memory.buffer) this.views(); }
    asleep() { return this.x.get(this.io[13]) === 1 && this.x.get(this.io[14]) === 1; }
    /* what the LCD glass saw since the last call: the share of the time every segment had voltage against its common electrode */
    lcd() { if (this.on.buffer !== this.x.memory.buffer) this.views(); const o = new Float32Array(72); for (let i = 0; i < 72; i++) o[i] = this.tot[i] ? this.on[i] / this.tot[i] : 0; this.on.fill(0); this.tot.fill(0); return o; }
  }
  return { Chip, b64, unpack, withProgram, programOf };
}
function chipWorker() {
  "use strict";
  const { Chip, b64 } = chipLib(), { Check } = refLib(), HZ = 16384, FRAME = 256; let c = null, mode = { kind: "run", rate: 1 }, free = true, t0 = 0, done = 0, posted = 0, qAcc = 0, stepQ = 0, spent = 0, spentT = 0, rate = 0, tog = null, rows = [0, 0];
  let check = null, checking = true, rom = null, seek = null, sndPort = null, sndAt = 0;
  const ch = new MessageChannel(); ch.port1.onmessage = tick; const again = ms => ms ? setTimeout(tick, ms) : ch.port2.postMessage(0);
  function sync() { t0 = performance.now(); done = 0; }
  // the glass.  Every frame of the display (256 cycles, 1/64 s) gives the share of the time a segment had voltage; liquid crystal needs some 50 ms to turn, so the
  // few milliseconds in which the program refills the display registers stay invisible, as on the real game
  const lp = new Float32Array(72), shade = new Uint8Array(72); let lcdFrom = 0, lit = "";
  function glass() {
    const cyc = c.x.cycles(); if (cyc < lcdFrom) lcdFrom = cyc; if (cyc - lcdFrom < FRAME) return false; const v = c.lcd(), k = 1 - Math.exp(-(cyc - lcdFrom) / 900); lcdFrom = cyc; let s = "";
    for (let i = 0; i < 72; i++) { lp[i] += (v[i] - lp[i]) * k; const q = Math.max(0, Math.min(1, (lp[i] - .3) / .4)); shade[i] = Math.round(255 * q * q * (3 - 2 * q)); s += lp[i] > .5 ? 1 : 0; } if (check) check.picture(shade); const was = lit; lit = s; return was !== s;
  }
  function sound() {                                            // the counter of the core turns over after 36 hours, so only differences are used
    if (!sndPort) return; const n = c.x.sound_n(); let k = n - sndAt >>> 0; if (!k) return; if (k > 16384) { k = 16384; sndAt = n - k; }
    const w = new Uint8Array(k); for (let i = 0; i < k; i++) w[i] = c.snd[sndAt + i & 65535]; sndPort.postMessage({ w, at: sndAt, speed: mode.kind === "run" ? mode.rate : 0 }, [w.buffer]); sndAt = n;
  }
  function cycles(n) {                                          // n whole machine cycles
    if (check && check.state !== "bad") { for (let i = 0; i < n; i++) { c.x.step_cycle(); if (check.cycle(rows[0], rows[1])) { c.x.run(n - i - 1); break; } } } else c.x.run(n); if (c.val.buffer !== c.x.memory.buffer) c.views();
  }
  function quarters(n) { while (n-- > 0) { if (check && check.state !== "bad") { if (c.x.step_quarter() === 0) check.cycle(rows[0], rows[1]); } else c.quarter(); } if (c.val.buffer !== c.x.memory.buffer) c.views(); }
  function watch() { check = checking && rom ? new Check(c, rom) : null; }
  // the buttons stand in line and every state of them lasts long enough for the program to notice it (a press 700 cycles = 0.04 s, a pause between presses 250, before the same button once more 640),
  // counted in cycles of the chip: however late the messages of a busy computer arrive, no press is lost.  If somebody hammers faster than that, the oldest presses in the line are left out
  let line = [], keyAt = 0, keyMin = 0, was = [0, 0], early = [];
  function keys() {
    while (line.length) {
      while (line.length > 3) line.shift(); const at = c.x.cycles(), [r3, r4] = line[0], twice = !rows[0] && !rows[1] && r3 === was[0] && r4 === was[1]; if (at >= keyAt && at - keyAt < (twice ? 640 : keyMin)) return;
      line.shift(); if (r3 === rows[0] && r4 === rows[1]) continue; was = rows; rows = [r3, r4]; c.x.rows(r3, r4); keyAt = at; keyMin = r4 ? 1000 : r3 ? 700 : 250;
    }
  }
  function post(force) {
    if (!c || (!free && !force)) return; c.refresh(); const n = c.n, act = new Uint16Array(n), cyc = c.x.cycles(); for (let i = 0; i < n; i++) { const d = c.tog[i] - tog[i]; act[i] = d > 65535 ? 65535 : d; tog[i] = c.tog[i]; }
    free = false; const k = check; postMessage({ t: "state", val: c.val.slice(), act, cyc, dcyc: cyc - posted, lcd: shade.slice(), addr: c.addr(), ir: c.ir(), acc: c.acc(), ram: c.ram(), asleep: c.asleep(), q: c.x.quarter_no(), rate, bad: c.x.unsettled(), awake: c.x.awake(), check: k ? { state: k.state, n: k.n, cyc: k.cyc, bad: k.bad } : null }); posted = cyc;
  }
  function tick() {
    if (!c) return; const t = performance.now(); let k = 0;
    if (seek) {                                                 // at full speed until the picture changes; then the picture is allowed to settle and the chip stops
      while (performance.now() - t < 14 && !seek.done) { cycles(16); keys(); if (glass()) { if (lit !== seek.lit) seek.at = c.x.cycles(); } if (seek.at >= 0 && c.x.cycles() - seek.at > 1500 || c.x.cycles() - seek.from > 40 * HZ) seek.done = true; }
      if (seek.done) { seek = null; mode = { kind: "step" }; post(true); postMessage({ t: "stopped" }); } else post(); rate = 0; sound(); again(0); return;
    }
    const rq = mode.rate * HZ * 4;                              // quarters of a cycle per second
    if (mode.kind === "run" && rq >= 2400) {                    // as fast as it goes, but not faster than the real chip x rate
      const per = HZ / 1000 * mode.rate, late = (t - t0) * per - done; if (late > 200 * per) t0 += late / per - 200;            // never more than 0.2 s of catching up
      if (c.x.quarter_no()) quarters(4 - c.x.quarter_no()); const goal = (t - t0) * per; while (done < goal && performance.now() - t < 14) { const m = Math.min(16, Math.ceil(goal - done)); cycles(m); keys(); glass(); done += m; k += m; }
      spent += k; if (t - spentT > 500) { rate = spent * 1000 / (t - spentT); spent = 0; spentT = t; } sound(); post(); again(done >= goal ? 4 : 0);
    } else if (mode.kind === "run") {                           // so slow that single quarters of a cycle can be seen
      qAcc += Math.min(200, t - t0) / 1000 * rq; t0 = t; const m = Math.floor(qAcc); qAcc -= m; if (m) { quarters(m); keys(); glass(); sound(); post(); } rate = mode.rate * HZ; again(8);
    } else { if (stepQ) { quarters(stepQ); stepQ = 0; keys(); glass(); post(true); } rate = 0; again(20); }
  }
  function restart() { c.power(); keyAt = keyMin = 0; watch(); lp.fill(0); lcdFrom = c.x.cycles(); c.lcd(); sync(); post(true); }
  onunhandledrejection = e => { throw e.reason; };          // no WebAssembly, no SIMD: the page hears of it through onerror
  onmessage = async e => {
    const m = e.data;
    if (m.t === "init") { c = await Chip.create(m.head, m.wasm); rom = m.rom || null; tog = c.tog.slice(); c.power(); watch(); sync(); spentT = performance.now(); postMessage({ t: "ready", n: c.n, nt: c.nt }); again(0); for (const q of early.splice(0)) onmessage(q); }
    else if (!c) early.push(e);
    else if (m.t === "ack") free = true;
    else if (m.t === "keys") { line.push([m.r3, m.r4]); keys(); }
    else if (m.t === "mode") { mode = m.mode; seek = null; sync(); qAcc = 0; spent = 0; spentT = performance.now(); rate = mode.kind === "run" ? mode.rate * HZ : 0; if (mode.kind === "step") post(true); }
    else if (m.t === "step") stepQ += m.n;
    else if (m.t === "seek") { if (c.x.quarter_no()) quarters(4 - c.x.quarter_no()); glass(); seek = { lit, at: -1, from: c.x.cycles(), done: false }; }
    else if (m.t === "quiet") c.x.count_quiet(m.on ? 1 : 0);
    else if (m.t === "cut") { for (const [i, how] of m.list) c.cut(i, how); post(true); }
    else if (m.t === "check") { checking = m.on; if (!checking) check = null; else if (!check) watch(); }
    else if (m.t === "sound") { sndPort = m.port; sndAt = c.x.sound_n(); }
    else if (m.t === "reset") restart();
  };
}
if (typeof module !== "undefined") module.exports = Object.assign(chipLib(), { chipLib, chipWorker });
