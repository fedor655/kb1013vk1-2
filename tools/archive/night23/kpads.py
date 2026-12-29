import sys; sys.path.insert(0, "../t"); from cosim import *
c = Co("simk.json")
for i in range(4):
    c.load("../out/k30.pkl"); c.scan = None; c.r.rows = [0, 1 << i, 1 << i]; seen = collections.Counter(); prev = None
    for k in range(600):
        c.s.quarter
        c.cyc(); a = sum((1 - c.s.get(n)) << b for b, n in enumerate(c.AC))
        if prev == 0x6A: seen[a] += 1
        prev = c.s.ir()
    print("pad", i, "net", c.Kpad[i], "driven as bit", i, "-> accumulator after KTA:", dict(seen))
