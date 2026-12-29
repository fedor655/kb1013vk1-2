"""cotrace.py nl load.pkl cycles [keys=400:+gamea/5400:-gamea] [show=30] [ram=1] [save=f.pkl at=n] [every=n] : lockstep with accumulator and RAM compared; prints where something begins to differ and the last steps before a difference of the address"""
import sys; sys.path.insert(0, "../t"); from cosim import *
opt = dict(a.split("=", 1) for a in sys.argv[4:]); c = Co(sys.argv[1]); N = int(sys.argv[3]); KEY = dict((int(a.split(":")[0]), a.split(":")[1]) for a in opt.get("keys", "").split("/") if a); show = int(opt.get("show", 30)); ram = opt.get("ram", "1") == "1"
if sys.argv[2] == "boot": c.start("../out/stk.npz")
else: c.load(sys.argv[2])
r = c.r; INF = {}; st0 = r.step; mark = [c.base + len(r.seq)]
def step():
    sk = r.skip; h = r.halt; st0(); e = c.base + len(r.seq); t = ("(skip) " if sk else "") + ("HALT" if h else disasm(r.op, r.param).split(";")[0].strip()); v = (t, r.acc, r.bm, r.bl, int(r.skip), r.c, bytes(r.ram), r.div, r.gamma, r.r, r.bp, r.cb, int(r.rsub), r.stack, r.mx)
    for k in range(mark[0], e): INF[k] = v
    mark[0] = e
    if len(INF) > 6000:
        for k in sorted(INF)[:3000]: del INF[k]
r.step = step; log = collections.deque(maxlen=show); prev = set(); bad = 0; written = set(range(0x50)) - {m << 4 | l for m in range(5) for l in range(13, 16)}
for i in range(N):
    if "save" in opt and i == int(opt["at"]): r.step = st0; del r.step; c.save(opt["save"]); r.step = step; print("saved at step", c.step())
    ok = c.cyc(KEY.get(i)); k = c.step(); o = INF.get(k - 1); a = sum((1 - c.s.get(n)) << b for b, n in enumerate(c.AC)); d = set()
    if o:
        p2 = INF.get(k - 2)
        if p2 and a != p2[1] and not p2[0].startswith("DTA"): d.add("ACC")
        if ram:
            m = c.ram()
            for z in m:
                if m[z] != o[6][z]: d.add(f"M{z >> 4}.{z & 15:X}")
        log.append(f"{k - 1:6d} n{c.s.n} chip next {c.s.addr():03X} IR {c.s.ir():02X} acc(before) {a:X} K {c.kv:X} | ref next {fold(r.seq[c.pos]):03X} {o[0]:14s} acc {o[1]:X} B {o[2]}.{o[3]:X} M {o[6][r.ram_addr(o[2], o[3])]:X} skip {o[4]} C {o[5]} bp {o[10]:X} mx {o[14]} r {o[9]:X} g {o[8]} rsub {o[12]} div {o[7]:04X}")
        for z in sorted(d - prev): print(f"step {k - 1}: {z} differs, chip", f"{a:X} ref {p2[1]:X}" if z == "ACC" else f"{m[int(z[1]) << 4 | int(z[3:], 16)]:X} ref {o[6][int(z[1]) << 4 | int(z[3:], 16)]:X}", "at", o[0])
        prev = d
    if not ok:
        print(f"DIFFERENCE at step {k} (cycle {i} of this run)"); print("\n".join(log)); break
print("cycles", i + 1, f"{time.time() - c.t0:.0f} s, unsettled", c.s.un)
