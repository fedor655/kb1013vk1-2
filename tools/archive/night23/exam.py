"""exam.py nl cycles seed [from=12000] [save=f every..] : the netlist and the reference in lockstep with a seeded player on all eight buttons; only the program is compared (fast); stops at the first difference and prints the last steps.
   load=f.pkl begins from a saved pair, at=N saves the pair N cycles before the end"""
import sys; sys.path.insert(0, "../t"); from cosim import *; import random
opt = dict(a.split("=", 1) for a in sys.argv[4:]); N, seed = int(sys.argv[2]), int(sys.argv[3]); rnd = random.Random(seed); KEY = {}; t = int(opt.get("from", 12000))
while t < N - 12000:
    b = rnd.choices(["ru", "rd", "lu", "ld", "gamea", "gameb", "time", "alarm"], [10, 10, 10, 10, 2, 2, 1, 1])[0]; d = rnd.randint(1500, 9000); KEY[t] = "+" + b; KEY[t + d] = "-" + b; t += d + rnd.randint(200, 9000)
c = Co(sys.argv[1]); c.start("../out/stk.npz"); r = c.r; INF = {}; mark = [c.base + len(r.seq)]; show = int(opt.get("show", 0)); at = int(opt.get("trace", 10 ** 12)); st0 = r.step
def step():
    sk = r.skip; h = r.halt; n0 = c.base + len(r.seq); st0(); t = ("(skip) " if sk else "") + ("HALT" if h else disasm(r.op, r.param).split(";")[0].strip()); INF[n0] = (t, r.acc, r.bm, r.bl, int(r.skip), r.c, r.ram[r.ram_addr(r.bm, r.bl)], r.div, r.gamma, r.r)
log = collections.deque(maxlen=40); slept = 0
for i in range(N):
    if i == at: r.step = step
    if i == int(opt.get("save_at", -1)): sv = r.__dict__.pop("step", None); c.save(opt["save"]); r.__dict__.update(step=sv) if sv else None
    ok = c.cyc(KEY.get(i)); slept += bool(getattr(c, "sleep", 0))
    if i >= at:
        k = c.step(); o = next((INF[z] for z in range(k - 1, k - 4, -1) if z in INF), None); a = sum((1 - c.s.get(n)) << b for b, n in enumerate(c.AC)); q = r.seq
        log.append(f"{i:7d} chip {c.s.addr():03X}:{c.s.ir():02X} acc {a:X} K {c.kv:X} {'asleep' if getattr(c, 'sleep', 0) else ''} | ref " + (f"{fold(q[c.pos]):03X}" if q[c.pos] >= 0 else "zzz") + (f" {o[0]:14s} acc {o[1]:X} B {o[2]}.{o[3]:X} M {o[6]:X} skip {o[4]} C {o[5]} div {o[7]:04X} g {o[8]} r {o[9]:X}" if o else "") + (f"  key {KEY[i]}" if i in KEY else ""))
    if not ok: print(f"DIFFERENCE at cycle {i}: chip {c.s.addr():03X}:{c.s.ir():02X}, reference", [f"{fold(x):03X}" if x >= 0 else "zz" for x in r.seq[max(0, c.pos - 3):c.pos + 4]], "last keys", [(k, KEY[k]) for k in sorted(KEY) if i - 40000 < k <= i]); print("\n".join(log)); break
print("seed", seed, "cycles", i + 1, "of them asleep", slept, "wakes", collections.Counter(getattr(c, "woke", [])), f"{time.time() - c.t0:.0f} s, unsettled {c.s.un}")
