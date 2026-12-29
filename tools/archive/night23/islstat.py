"""islstat.py : which islands ask new questions while the game is being played"""
import os; os.environ.setdefault("SWSIM", "swsim6s")
import sys; sys.path.insert(0, "../t"); from lock import *; import ctypes, simlib, io, contextlib
N = int(sys.argv[2]); c = Lock(sys.argv[1]); K = player(5, 10 ** 6); K = {k: v for k, v in K.items() if "time" not in v and "alarm" not in v}; K[12100] = "+gamea"; K[18000] = "-gamea"; c.begin(); L = simlib.swsim3._lib; o = (ctypes.c_int * 8)(); st = (ctypes.c_longlong * 4)(); L.sim_stats(st); NI = st[2]
def snap():
    r = []
    for k in range(NI): L.sim_isl(k, o); r.append(tuple(o))
    return r
for i in range(100000): e = c.one(K.get(i)); assert not e, e
a = snap()
for i in range(100000, 100000 + N): e = c.one(K.get(i)); assert not e, e
b = snap(); T = c.s.T; net = c.s.c.net; own = collections.defaultdict(list)
for t in T:
    for q in "sd": own[t[q]].append(t)
rows = sorted(((y[4] - x[4], y[3] - x[3], y[0], y[1], y[2], y[5], y[7]) for x, y in zip(a, b)), reverse=True); tot = sum(r[0] for r in rows); print(f"new questions per cycle {tot / N:.2f}, asked {sum(r[1] for r in rows) / N:.0f}")
cum = 0
for r in rows[:60]:
    cum += r[0]; n = int(net[r[5]]); t = own[n][0]; print(f"{r[0] / N:7.3f}/cyc ({cum / tot:4.0%}) asked {r[1] / N:5.1f}  inputs {r[2]:3d} nodes {r[3]:3d} transistors {r[4]:4d} bits {r[6]}  near ({t['x']:.0f},{t['y']:.0f}) {t.get('tile')}")
import json as J; J.dump([list(y) + [int(net[y[5]])] for y in b], open("../out/islstat.json", "w"))
