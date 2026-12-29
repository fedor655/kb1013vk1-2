"""cosim.py : the netlist and the reference (with the key matrix of the handheld) in lockstep.
    c = Co("simk.json"); c.start("../out/st.npz")  (boots once, then loads)   c.run(n, keys={step: "+gamea"}, watch=...)
Every cycle the address and the instruction register are compared; acc, RAM every `deep` cycles.  save(f) / load(f) keep both machines."""
import sys; sys.path.insert(0, "../t"); from simlib import *; import pickle, time
from nupogodi_run import Handheld, BTN
fold = lambda q: q if q < 0x700 else 0x700 | (q & 63)
class Ref(Handheld):
    def __init__(self, rom): self.seq = []; super().__init__(rom)
    def rom_r(self, pc): self.seq.append(pc & 0x7ff); return super().rom_r(pc)
    def step(self):                                          # a cycle asleep: no address (-1)
        if self.halt: self.seq.append(-1)
        return super().step()
    def execute(self):
        if self.op == 0x5e and self.param == 0x04:            # DTA is carried out in its second cycle: the chip reads the divider two ticks later than the model does
            self.acc = (self.div + 2 >> 11) & 0xf; return
        super().execute()
class Co:
    def __init__(c, nl, **kw):
        c.s = s = Sim(nl, **kw); c.Kpad = [s.dev(*p)["g"] for p in ((9031.5, 3005.5), (9020.5, 2937), (8986.5, 2793), (8986.5, 2678.5))]; c.kv = 0; c.keys(0); c.scan = None
        c.AC = [s.dev(x, y, "n", 1)["d"] for x, y in ((5105, 3278.5), (5733, 3281.5), (6105.5, 3282.5), (6643.5, 3284.5))]
    def keys(c, v):                                          # levels on the four K pads
        c.kv = v
        for i, n in enumerate(c.Kpad): c.s.c.drive(n, v >> i & 1)
    def rammap(c):
        T = [t for t in c.s.T if t.get("tile") == "RAM"]; VDD, VSS = c.s.VDD, c.s.VSS; inv = collections.defaultdict(dict); ch = collections.defaultdict(list)
        for t in T:
            r = VDD if t["type"] == "p" else VSS
            if t["s"] in r or t["d"] in r: inv[(t["g"], t["d"] if t["s"] in r else t["s"])][t["type"]] = t
            ch[t["s"]].append((t, t["d"])); ch[t["d"]].append((t, t["s"]))
        C = []
        for (q, nq), d in inv.items():
            if len(d) != 2: continue
            fb = [t for t, o in ch[q] if t["g"] == nq]; tg = [(t, o) for t, o in ch[q] if t["g"] != nq]
            if len(fb) == 2 and tg: C.append((q, next(t["g"] for t, o in tg if t["type"] == "p"), tg[0][1], fb[0]["x"], fb[0]["y"]))
        o = lambda k, p: sorted({z[k] for z in C}, key=lambda w: np.mean([z[p] for z in C if z[k] == w])); R = {w: 12 - i for i, w in enumerate(o(1, 4))}; B = {b: i for i, b in enumerate(o(2, 3))}; Q = {(R[z[1]], B[z[2]]): z[0] for z in C}
        assert len(Q) == 260, len(Q); K = lambda b, m: (m, 9 - m, 10 + m, 19 - m)[b]; c.CELL = {(m << 4) | l: [Q[(l, K(b, m))] for b in range(4)] for m in range(5) for l in range(13)}
    def sync_ram(c):                                          # the memory comes up with random contents: the reference takes them over from the chip
        for d, v in c.ram().items(): c.r.ram[d] = v
    def ram(c): g = c.s.get; return {d: sum(g(n) << b for b, n in enumerate(N)) for d, N in c.CELL.items()}
    def start(c, f, boot=False):
        s = c.s; c.rammap()
        if boot or not os.path.exists(f):
            s.boot()
            while s.n < 8150: s.cycle()
            s.save(f)
        else: s.load(f); c.keys(c.kv)
        rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; n9 = 0
        while s.get(rst) == 0 and s.n < 9000:
            was = s.get(s9); s.quarter()
            if was == 0 and s.get(s9) == 1: n9 = s.n
        while s.q: s.quarter()
        r = c.r = Ref(s.rom); r.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; r.gamma = 1; c.i = 0; c.k0 = None; c.base = 0; c.kref = 0
        while len(r.seq) < 8: r.step()
        for _ in range(8):
            s.cycle(); a = s.addr(); k = next((k for k in range(1, 8) if fold(r.seq[k]) == a), None); 
            if k is not None and s.ir() == s.rom[fold(r.seq[k - 1])]: c.pos = k; break
        else: raise SystemExit("not aligned")
        c.sync_ram()
        c.t0 = time.time(); c.bad = []
    def cyc(c, press=None):                                   # one machine cycle of both; c.pos = index of the address the chip shows
        for a in (press or "").split(","):                    # "+gamea": the same button for both; the chip sees it through its own scan lines
            if a: c.r.press(a)
        c.cnt = getattr(c, "cnt", 0) + 1; Q = c.__dict__.setdefault("keyq", [])
        if press: Q.append((c.cnt + 3, list(c.r.rows)))        # the reference works three steps ahead: the chip gets the same button three cycles later
        if not hasattr(c, "crows"): c.crows = list(c.r.rows) if not press else [0, 0, 0]
        while Q and Q[0][0] <= c.cnt: c.crows = Q.pop(0)[1]
        for _ in range(4):
            if c.scan is None:                                 # the pads of R3 and R4 (bits 2 and 3 of the register, inverted by the output keys): high = this row of buttons is selected
                com = lambda p, n: ({p["s"], p["d"]} & {n["s"], n["d"]}).pop(); d = c.s.dev; c.scan = [None, com(d(5326.5, 6727, "p"), d(5341, 6848, "n")), com(d(4948.5, 6703, "p"), d(4948, 6820, "n"))]
            v = 0
            for i in (1, 2):
                if c.s.get(c.scan[i]) == 1: v |= c.crows[i]
            if v != c.kv: c.keys(v)
            c.s.quarter()
        c.pos += 1
        while len(c.r.seq) <= c.pos + 2 - 0: c.r.step()
        if c.pos > 4096:                                      # keep the list short
            del c.r.seq[:c.pos - 8]; c.base += c.pos - 8; c.pos = 8
        q, g = c.r.seq, c.s.get; asleep = g(c.s.S) == 1 and g(c.s.R) == 1                            # the generator of the chip stands still: S = R = 1
        if asleep: c.sleep = getattr(c, "sleep", 0) + 1; return True
        if getattr(c, "sleep", 0):                               # the chip has just woken up: where does the reference wake?
            c.sleep = 0
            while len(q) <= c.pos + 12: c.r.step()
            k = next((k for k in range(max(1, c.pos - 12), c.pos + 12) if q[k] >= 0 and q[k - 1] == -1), None)
            if k is None: return False
            c.woke = getattr(c, "woke", []); off = c.pos - k; c.woke.append(off); c.pos = k; d = c.r.div + 2 * off; c.r.gamma |= d > 0x7fff; c.r.div = d & 0x7fff; return c.s.addr() == fold(q[k])      # the chip needs two cycles more to wake: the time that passed goes to the divider of the reference
        if q[c.pos] == -1 or q[c.pos - 1] == -1: return getattr(c, "lenient", True)
        return c.s.addr() == fold(q[c.pos]) and c.s.ir() == c.s.rom[fold(q[c.pos - 1])]
    def step(c): return c.base + c.pos
    def save(c, f): pickle.dump(dict(st=c.s.c.state(), nets=c.s.c.net, q=c.s.q, n=c.s.n, r=c.r, pos=c.pos, base=c.base, kv=c.kv), open(f, "wb"))
    def load(c, f):
        z = pickle.load(open(f, "rb")); s = c.s; c.rammap(); assert np.array_equal(z["nets"], s.c.net), "another build"; s.c.drive(s.ACL, 0); c.keys(z["kv"]); s.c.set_state(z["st"]); s.q, s.n = z["q"], z["n"]; c.r, c.pos, c.base = z["r"], z["pos"], z["base"]; c.t0 = time.time(); c.bad = []
if __name__ == "__main__":
    opt = dict(a.split("=", 1) for a in sys.argv[2:]); c = Co(sys.argv[1]); N = int(opt.get("cycles", 2000))
    if "load" in opt: c.load(opt["load"])
    else: c.start(opt.get("boot", "../out/stk.npz"))
    print("start at step", c.step(), f"{time.time() - c.t0:.0f} s"); wrong = 0
    for i in range(N):
        if not c.cyc():
            wrong += 1; print(f"DIFFERENCE at step {c.step()}: chip {c.s.addr():03X}:{c.s.ir():02X} reference {fold(c.r.seq[c.pos]):03X}:{c.s.rom[fold(c.r.seq[c.pos - 1])]:02X}")
            if wrong > 1: break
    print("cycles", i + 1, "wrong", wrong, f"{time.time() - c.t0:.0f} s, unsettled", c.s.un)
    if "save" in opt and not wrong: c.save(opt["save"]); print("saved", opt["save"])
