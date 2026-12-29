"""micro.py nl state cycle quarter net,net,... [name=net ...] [cap=mincap] : every change of these nets inside one quarter, in the simulator's time units, plus how far each group of a net reaches a rail at that moment"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim(sys.argv[1]); s.load(sys.argv[2]); a, q = int(sys.argv[3]), int(sys.argv[4]); W = [s.net(x) for x in sys.argv[5].split(",")]; lab = {int(x.split("=")[1]): x.split("=")[0] for x in sys.argv[6:]}; f = lambda n: lab.get(n, s.nm.get(n, str(n)))
while s.n < a: s.cycle()
for _ in range(q): s.quarter()
s.c.drive(s.K, 1 - s.q % 2); val = {n: s.get(n) for n in W}; print("start:", " ".join(f"{f(n)}={val[n]}" for n in W)); t = 0
while t < 1500:
    r = s.c.settle(1); t += 1; ch = [n for n in W if s.get(n) != val[n]]
    if ch: print(f"t={t:4d}:", " ".join(f"{f(n)}={s.get(n)}" for n in ch)); val.update({n: s.get(n) for n in ch})
    if r and not s.c.pending(): break
print("end t =", t)
