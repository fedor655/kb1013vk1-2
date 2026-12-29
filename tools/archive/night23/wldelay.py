"""wldelay.py : the row decoder of the RAM: delays, loads and drivers of address lines, decoder outputs and word lines"""
import sys; sys.path.insert(0, "../t"); from lock import *
s = Sim(sys.argv[1]); T = s.T; rail = s.VDD | s.VSS; G = collections.defaultdict(list); by = collections.defaultdict(list)
for t in T: G[t["g"]].append(t); by[t["s"]].append(t); by[t["d"]].append(t)
tau = {n: d - 2 for n, d in simlib_delays(T, s.cond, s.cap, s.VDD, s.VSS, 1.0, 10 ** 6).items()} if "simlib_delays" in globals() else {n: d - 2 for n, d in delays(T, s.cond, s.cap, s.VDD, s.VSS, 1.0, 10 ** 6).items()}
def show(n, label):
    d = by[n]; drv = [(t["type"], round(t["x"]), round(t["y"]), f"c{s.cond[t['id']]:.2f}") for t in d if (t["s"] in rail or t["d"] in rail)][:4]
    print(f"{label:22s} net {n:6d} delay {s.DL.get(n)} cap {s.cap.get(n, 0):6.2f} tau {tau.get(n, -1):6.0f} gates {len(G[n]):3d} role {'ctl' if n in roles.ctl else 'dyn' if n in roles.dyn else 'rest'} drivers {drv}")
WL = {"p0": 1113, "p1": 1104, "p3": 791, "p6": 780, "pA": 759, "n0": 9679, "n6": 9654}
for k, n in WL.items(): show(n, "word line " + k)
def back(n, depth, lab, seen):
    if n in seen or depth < 0 or n in rail: return
    seen.add(n); show(n, lab); gs = {t["g"] for t in by[n] if t["g"] not in rail}
    for t in by[n]:
        o = t["d"] if t["s"] == n else t["s"]
        if o not in rail and o not in seen and len(G[o]) == 0: gs |= {u["g"] for u in by[o] if u["g"] not in rail}; seen.add(o); [gs.update(v["g"] for v in by[(u["d"] if u["s"] == o else u["s"])] if v["g"] not in rail) for u in by[o] if (u["d"] if u["s"] == o else u["s"]) not in rail and len(G[(u["d"] if u["s"] == o else u["s"])]) == 0]
    for q in sorted(gs): back(q, depth - 1, lab + " <", seen)
back(780, 4, "p6", set())
