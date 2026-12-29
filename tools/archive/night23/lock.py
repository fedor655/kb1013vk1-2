"""lock.py : strict lockstep.  Every machine cycle the chip works first, then the reference carries out the same instruction byte with the
   same buttons; the time of the reference is the divider of the chip itself (its four upper stages), so nothing can drift apart.
   Compared: address and instruction register every cycle; accumulator, skip flag and carry at every instruction; the whole memory every `deep` cycles; display registers
   and R pads every `display` cycles.  scramble=n: at every n-th memory check random digits are written into both memories, so that the program also goes to places it seldom sees.
   python lock.py nl cycles seed [deep=50] [from=12000] [trace=n]   a seeded player on all eight buttons"""
import sys; sys.path.insert(0, "../t"); from cosim import *; import random
class Ref2(Ref):
    """the memory of the real chip: there are rows 0-C only; at D, E, F nothing is written and what is read is the charge left on the bit lines"""
    unk = False
    def ram_r(self):
        if self.bl > 12: self.unk = True
        return super().ram_r()
    def ram_w(self, v):
        if self.bl <= 12: super().ram_w(v)
class Lock(Co):
    def begin(c, f="../out/stk.npz"):
        c.start(f); s = c.s; d = s.dev; r = c.r = Ref2(s.rom); r.seq = []; c.DV = [d(*p, "p")["g"] for p in ((8363, 4269), (8385, 4133), (8408, 4178), (8430, 4315))]; c.GM = d(8462, 4906.5, "p")["g"]; c.SKP = d(7952, 1218, "p")["g"]; c.CRY = d(8028, 3666, "p")["g"]; c.cnt = 0
        # put the reference exactly where the chip is: the chip has just carried out the byte in its instruction register
        r.reset(); r.gamma = 1; r.seq = []; c.exp = []; n = 0
        while True:
            c.ref(); n += 1
            while c.exp and len(c.exp) > 1: c.exp.pop(0)
            if c.exp[-1][0] == s.addr() and c.exp[-1][1] == s.ir(): break
            assert n < 12, "not aligned"
        c.exp = []; r.ram = [0] * 0x80
        for k, v in c.ram().items(): r.ram[k] = v
        c.top = c.div4(); c.tf = -99; c.st = collections.Counter(); c.log = collections.deque(maxlen=36); c.crows = [0, 0, 0]; c.keyq = []; c.t0 = time.time(); c.hist = collections.deque(maxlen=6)
        r.c = type(r.c)(s.get(c.CRY))                         # the carry comes up with any value, like the memory
        r.r = 0                                               # the register R of the chip holds 0 until the program writes it (the model starts with F)
    def div4(c): g = c.s.get; return sum(g(n) << b for b, n in enumerate(c.DV))
    def ref(c):                                               # one instruction of the reference -> what the chip must show after each of its bytes
        r = c.r; r.seq = []; pc0 = r.pc; sk = r.skip; r.div = 0; r.step(); a = [fold(q) for q in r.seq]; c.last = ("(skip) " if sk else "") + disasm(r.op, r.param).split(";")[0].strip()
        c.exp = [((a[i + 1] if i + 1 < len(a) else fold(r.pc)), int(c.s.rom[a[i]])) for i in range(len(a))]
    def one(c, press=None):
        s, r, g = c.s, c.r, c.s.get; c.cnt += 1
        for a in c.press_:                                    # the chip samples the K pads one cycle before the instruction uses them
            r.press(a)
        c.press_ = [a for a in (press or "").split(",") if a]; c.crows = list(r.rows); was = c.top; dv = set(); gq = []
        for a in c.press_: row, bit = BTN[a[1:]]; c.crows[row] = c.crows[row] | bit if a[0] == "+" else c.crows[row] & ~bit
        for _ in range(4):
            if c.scan is None:
                com = lambda p, n: ({p["s"], p["d"]} & {n["s"], n["d"]}).pop(); d = s.dev; c.scan = [None, com(d(5326.5, 6727, "p"), d(5341, 6848, "n")), com(d(4948.5, 6703, "p"), d(4948, 6820, "n"))]
            v = 0
            for i in (1, 2):
                if g(c.scan[i]) == 1: v |= c.crows[i]
            if v != c.kv: c.keys(v)
            s.quarter(); dv.add(c.div4()); gq.append(1 - g(c.GM))
        c.top = c.div4(); c.seen = getattr(c, "seen", set()) | dv
        if was >> 3 and not c.top >> 3: c.tf = c.cnt; c.fell = True          # the last stage falls: a second is over
        if g(s.S) == 1 and g(s.R) == 1:                       # asleep
            c.st["asleep"] += 1; c.slept = True; c.exp = []
            if not r.halt: return "the chip sleeps, the reference does not"
            if getattr(c, "fell", False): r.gamma = 1; c.fell = False
            return None
        if r.halt and not c.exp:                              # the chip has woken up: the reason must be there
            if not c.slept: return "the chip does not fall asleep"
            c.slept = False
            if not (r.gamma or r.kval()): return "the chip woke up without a reason"
            c.st["wake by timer" if r.gamma else "wake by button"] += 1; r.halt = False; r.cb = 0; r.do_branch(0, 0, 0); r.unk = True; c.exp = [];        # the accumulator does not survive the sleep (it lives on charge that is renewed every cycle)
            a, x = s.addr(), s.ir(); return None if a == fold(r.pc) else f"woke at {a:03X}"
        ac = sum((1 - g(n)) << b for b, n in enumerate(c.AC))    # the accumulator of the chip: the result of the instruction before
        if not c.exp:
            if c.dta_wait:                                    # DTA is over: the accumulator must hold a value the divider had during the instruction
                c.dta_wait = 0; c.st["DTA"] += 1; c.st["DTA at a change"] += len(c.dta_seen) > 1
                if ac not in c.dta_seen: return f"DTA gave {ac:X}, the divider was {sorted(c.dta_seen)}"
                r.acc = ac
            if r.unk:                                         # the instruction before read a row that does not exist: take what the chip found there
                r.unk = False; c.st['reads outside the memory'] += ac != r.acc or bool(g(c.SKP)) != bool(r.skip) or g(c.CRY) != int(r.c); r.acc = ac; r.skip = bool(g(c.SKP)); r.c = type(r.c)(g(c.CRY))
            if bool(g(c.SKP)) != bool(r.skip): return f"skip flag {g(c.SKP)}, reference {int(r.skip)} after {c.last}"
            if g(c.CRY) != int(r.c): return f"carry {g(c.CRY)}, reference {int(r.c)} after {c.last}"
            if ac != r.acc: return f"accumulator {ac:X}, reference {r.acc:X} after {c.last}"
            if int(s.rom[fold(r.pc)]) == 0x58 and not r.skip and c.cnt - c.tf <= 5: r.gamma = gq[1]; c.st["TIS at the very moment"] += 1; c.fell = c.fell and not r.gamma     # the second ended a few cycles ago: ask the chip
            c.ref(); c.dta = r.op == 0x5e and r.param == 4 and not c.last.startswith("(skip)"); c.dta_seen = set()
            c.st["instructions"] += 1
        if c.dta: c.dta_seen |= dv; c.dta_wait = 1
        if c.fell and c.cnt - c.tf >= 2: r.gamma = 1; c.fell = False
        c.gamma_was = 1 - g(c.GM); a, x = c.exp.pop(0); ok = a == s.addr() and x == s.ir()
        if c.tracing: c.log.append(f"{c.cnt:8d} chip next {s.addr():03X} IR {s.ir():02X} acc(before) {ac:X} K {c.kv:X} g {''.join(map(str, gq))} | ref next {a:03X} {x:02X} {c.last:14s} acc {r.acc:X} B {r.bm}.{r.bl:X} M {r.ram[r.ram_addr(r.bm, r.bl)]:X} skip {int(r.skip)} C {r.c} g {r.gamma} r {r.r:X} div {c.top:X}")
        if not ok: return f"chip {s.addr():03X}:{s.ir():02X}, reference {a:03X}:{x:02X}"
        if c.cnt % c.deep == 0 and not c.exp:
            c.st["memory checks"] += 1; m = c.ram(); w = {f"{k >> 4}.{k & 15:X}": (v, r.ram[k]) for k, v in m.items() if v != r.ram[k]}
            if w: return f"memory (chip, reference): {w}"
            if c.scr and c.st["memory checks"] % c.scr == 0: return c.scramble()
        return None
    def scramble(c):
        """the same random digits into the memory of the chip and of the reference: the program goes to places it seldom sees"""
        s = c.s; R = c.rnd; st = s.c.state().copy(); ix = s.c.idx; new = {}
        if not hasattr(c, "NOT"):                             # the other node of every cell: its transistors with gate q give nq
            rail = s.VDD | s.VSS; c.NOT = {}
            for t in s.T:
                if t.get("tile") == "RAM" and (t["s"] in rail or t["d"] in rail): c.NOT[t["g"]] = t["d"] if t["s"] in rail else t["s"]
        for d in R.sample(sorted(c.CELL), R.choice((1, 2, 4, 8, 20, 65))):
            v = R.choice((0, 1, 2, 4, 8, 15, R.randrange(16))); new[d] = v
            for b, q in enumerate(c.CELL[d]): st[ix[q]] = v >> b & 1; st[ix[c.NOT[q]]] = 1 - (v >> b & 1)
        s.c.set_state(st); s.c.settle(6000); m = c.ram(); lost = {f"{d:02X}": (m[d], v) for d, v in new.items() if m[d] != v}
        for d in new: c.r.ram[d] = m[d]                       # a cell that is just being written keeps what the chip put there
        c.st["scrambled"] += 1; c.st["cells not taken"] += len(lost); return None
    scr = 0; press_ = (); slept = False; tracing = False; deep = 50; fell = False; dta = False; dta_wait = 0; gamma_was = 0
    def display(c):                                           # registers W' and W, pads R1-R4 against the reference (which may be up to two instructions ahead)
        g, r = c.s.get, c.r
        if not hasattr(c, "W1"):
            d = c.s.dev; at = lambda v: d(v[1], v[2], v[0])[v[3]]; com = lambda p, n: ({p["s"], p["d"]} & {n["s"], n["d"]}).pop(); c.W1, c.W0 = ([[at(q[f"{j}.{b}"]) for b in range(4)] for j in range(9)] for q in (json.load(open("../out/wprime.json")), json.load(open("../out/wout.json"))))
            c.RP = [d(9229.5, 6584.5, "n")["g"], com(d(5705, 6748, "p"), d(5726, 6857, "n")), com(d(5326.5, 6727, "p"), d(5341, 6848, "n")), com(d(4948.5, 6703, "p"), d(4948, 6820, "n"))]
        w1, w0 = (tuple(sum(g(n) << b for b, n in enumerate(l)) for l in W) for W in (c.W1, c.W0)); rv = sum(g(n) << b for b, n in enumerate(c.RP)) ^ 14; c.st["display checks"] += 1
        if all(w1 != h[0] for h in c.hist): return f"W' {w1} reference {c.hist[-1][0]}"
        if all(w0 != h[1] for h in c.hist): return f"W {w0} reference {c.hist[-1][1]}"
        if all(rv != h[2] for h in c.hist): return f"R {rv:X} reference {c.hist[-1][2]:X}"
        return None
def player(seed, N, fr=12000, names=("ru", "rd", "lu", "ld", "gamea", "gameb", "time", "alarm"), w=(10, 10, 10, 10, 2, 2, 1, 1)):
    rnd = random.Random(seed); K = {}; t = fr
    while t < N - 12000: b = rnd.choices(names, w)[0]; d = rnd.randint(1500, 9000); K[t] = "+" + b; K[t + d] = "-" + b; t += d + rnd.randint(200, 9000)
    return K
if __name__ == "__main__":
    N, seed = int(sys.argv[2]), int(sys.argv[3]); opt = dict(a.split("=", 1) for a in sys.argv[4:]); K = player(seed, N, int(opt.get("from", 12000))); c = Lock(sys.argv[1]); c.deep = int(opt.get("deep", 50)); c.scr = int(opt.get("scramble", 0)); c.rnd = random.Random(seed * 7919); cov = set(); tr = int(opt.get("trace", 10 ** 12)); dv = int(opt.get("display", 20)); c.begin(); e = None; ini = 0
    for i in range(N):
        if i == tr: c.tracing = True
        e = c.one(K.get(i)); cov.add(c.s.addr()); c.hist.append((tuple(c.r.ox), tuple(c.r.o), c.r.r))
        if not e and dv and i > 3000 and i % dv == 0: e = c.display()
        if e: break
    print(f"player {seed}: {'DIFFERENCE at cycle %d: %s' % (i, e) if e else 'no difference'}; cycles {i + 1}, game time {(i + 1) / 16384:.0f} s, buttons {sum(k <= i for k in K) // 2}, {dict(c.st)}, {time.time() - c.t0:.0f} s, unsettled {c.s.un}")
    if "cover" in opt: json.dump(sorted(cov), open(opt["cover"], "w"))
    print("addresses gone through", len(cov))
    if e: print("last keys", [(k, K[k]) for k in sorted(K) if i - 20000 < k <= i]); print("\n".join(c.log))
