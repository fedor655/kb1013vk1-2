"""charge.py nl state cycle quarter net : the group of the net at the end of that quarter, with the value of every node before and after, its capacitance and what it hangs on"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim(sys.argv[1]); s.load(sys.argv[2]); a, q, n = int(sys.argv[3]), int(sys.argv[4]), s.net(sys.argv[5])
while s.n < a: s.cycle()
H = []; H.append(s.c.state().copy())
for _ in range(q + 1): s.quarter(); H.append(s.c.state().copy())
ix = {int(v): i for i, v in enumerate(s.c.net)}; by = collections.defaultdict(list)
for t in s.T: by[t["s"]].append(t); by[t["d"]].append(t)
grp, st = {n: None}, [n]; sup = []
while st:
    m = st.pop()
    for t in by[m]:
        if s.get(t["g"]) != (1 if t["type"] == "n" else 0): continue
        o = t["d"] if t["s"] == m else t["s"]
        if o in s.VDD | s.VSS: sup.append(o); continue
        if o not in grp: grp[o] = (m, t); st.append(o)
print("net", n, "supplies", [s.nm[x] for x in sup]); c1 = c0 = 0
for m, via in grp.items():
    h = "".join(str(int(x[ix[m]])) for x in H); c = s.cap.get(m, 0); before = H[-2][ix[m]]; c1 += c * before; c0 += c * (1 - before)
    print(f"  net {m:6d} cap {c:6.2f} values {h}", "" if via is None else f"via {via[1]['type']}({via[1]['x']:.0f},{via[1]['y']:.0f}) g {s.nm.get(via[1]['g'], via[1]['g'])} from {via[0]}")
print(f"charge before the last quarter: ones {c1:.2f}, zeros {c0:.2f} -> {c1 / (c0 + c1):.2f}")
