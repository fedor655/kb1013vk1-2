import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim("a113p.json"); s.c.drive(s.ACL, 1); W = {l: s.net(p) for l, p in (x.split("@") for x in "950@8980/1582.5/g,953@8913.5/1583.5/g,656@9003/1402/g,658@8914/1403/g,952@8891/1607/g,951@8891/1628.5/g,958@9003.5/1694.5/g,960@9003.5/1694.5/s".split(","))}
for i in range(5): s.cycle()
s.c.drive(s.K, 1); print("   ", " ".join(W)); last = None; n = 0
for u in range(400):
    s.c.settle(1); v = "".join(str(s.get(n_)) for n_ in W.values())
    if v != last: print(u, v); last = v; n += 1
    if n > 40: break
for k in ("656", "658", "952", "951"): s.why(W[k], 1)
