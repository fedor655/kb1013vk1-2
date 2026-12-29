"""micro2.py nl load|boot keys cycle quarter name=net ... : every change of these nets inside one quarter, in the simulator's time"""
import sys; sys.path.insert(0, "../t"); from cosim import *
c = Co(sys.argv[1]); c.start("../out/stk.npz") if sys.argv[2] == "boot" else c.load(sys.argv[2]); KEY = dict((int(a.split(":")[0]), a.split(":")[1]) for a in sys.argv[3].split("/") if ":" in a); s = c.s
for i in range(int(sys.argv[4])): c.cyc(KEY.get(i))
for _ in range(int(sys.argv[5])): s.quarter()
W = [(x.split("=")[0], s.net(x.split("=")[1])) for x in sys.argv[6:]]; val = {k: s.get(n) for k, n in W}; print("start", val); s.c.drive(s.K, 1 - s.q % 2); t = 0
while t < 3000:
    r = s.c.settle(1); t += 1; ch = [k for k, n in W if s.get(n) != val[k]]
    if ch: print(f"t={t:4d}:", " ".join(f"{k}={s.get(dict(W)[k])}" for k in ch)); val.update({k: s.get(dict(W)[k]) for k in ch})
    if r and not s.c.pending(): break
print("end", t)
