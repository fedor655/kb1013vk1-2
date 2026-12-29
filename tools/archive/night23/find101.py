import sys; sys.path.insert(0, "../t"); from lock import *
seed, N, scr, near = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); K = player(seed, 200000); c = Lock(sys.argv[1]); c.scr = scr; c.rnd = random.Random(seed * 7919); c.begin(); old = {}
for i in range(N):
    n0 = c.st["scrambled"]; e = c.one(K.get(i)); c.hist.append((tuple(c.r.ox), tuple(c.r.o), c.r.r))
    if c.st["scrambled"] != n0: print("scrambled at", i, "still waiting events", c.s.c.pending()[:4]); last = i
    if i >= near:
        m = c.ram(); d = {f"{k >> 4}.{k & 15:X}": (v, c.r.ram[k]) for k, v in m.items() if v != c.r.ram[k]}
        if d and not c.exp: print(i, "memory differs (chip, ref)", d, "after", c.last, "IR", f"{c.s.ir():02X}")
        ch = {f"{k >> 4}.{k & 15:X}": (old[k], v) for k, v in m.items() if old and old[k] != v}
        if ch: print(i, "chip memory changes", ch, "after", c.last, f"IR {c.s.ir():02X} B {c.r.bm}.{c.r.bl:X}")
        old = m
    if e: print(i, e); break
c.save("../out/f101.pkl") if hasattr(c, "save") else None
