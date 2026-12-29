"""charge2.py nl load.pkl|boot keys cycle quarter net[,net] : what happens to a net inside one quarter: its group before, every change in simulator time and the group with capacitances afterwards"""
import sys; sys.path.insert(0, "../t"); from cosim import *
c = Co(sys.argv[1]); c.start("../out/stk.npz") if sys.argv[2] == "boot" else c.load(sys.argv[2]); KEY = dict((int(a.split(":")[0]), a.split(":")[1]) for a in sys.argv[3].split("/") if ":" in a); a, q = int(sys.argv[4]), int(sys.argv[5]); s = c.s
for i in range(a): c.cyc(KEY.get(i))
for _ in range(q): s.quarter()
by = collections.defaultdict(list); G = collections.defaultdict(list)
for t in s.T: by[t["s"]].append(t); by[t["d"]].append(t); G[t["g"]].append(t)
def group(n):
    grp, st, sup = {n: None}, [n], []
    while st:
        m = st.pop()
        for t in by[m]:
            if s.get(t["g"]) != (1 if t["type"] == "n" else 0): continue
            o = t["d"] if t["s"] == m else t["s"]
            if o in s.VDD | s.VSS: sup.append((s.nm[o], t)); continue
            if o not in grp: grp[o] = (m, t); st.append(o)
    return grp, sup
for n in [s.net(x) for x in sys.argv[6].split(",")]:
    g, sup = group(n); print("net", n, "before: value", s.get(n), "group", {m: (s.get(m), round(s.cap.get(m, 0), 2)) for m in g}, "supplies", [(k, t["x"], t["y"]) for k, t in sup])
near = {n for x in sys.argv[6].split(",") for n in [s.net(x)]}
for n in list(near):
    for t in by[n]: near |= {t["g"], t["s"], t["d"]}
for n in list(near):
    if n not in s.VDD | s.VSS and len(by[n]) < 12:
        for t in by[n]: near |= {t["g"], t["s"], t["d"]}
near -= s.VDD | s.VSS; val = {n: s.get(n) for n in near}; s.c.drive(s.K, 1 - s.q % 2); t = 0
while t < 1500:
    r = s.c.settle(1); t += 1; ch = [n for n in near if s.get(n) != val[n]]
    if ch: print(f"t={t:4d}:", " ".join(f"{s.nm.get(n, n)}={s.get(n)}" for n in ch)); val.update({n: s.get(n) for n in ch})
    if r and not s.c.pending(): break
for n in [s.net(x) for x in sys.argv[6].split(",")]:
    g, sup = group(n); print("net", n, "after: value", s.get(n), "group", {m: (s.get(m), round(s.cap.get(m, 0), 2)) for m in g}, "supplies", [(k, t["x"], t["y"]) for k, t in sup])
