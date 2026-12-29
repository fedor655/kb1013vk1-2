import os; os.environ["SWSIM"] = "swsim5"
import sys, ctypes; sys.path.insert(0, "../t"); from cosim import *; import simlib
c = Co("../out/simk_t114i.json"); c.load("../out/b9.pkl"); s = c.s; T = s.c.T; rail = s.VDD | s.VSS; par = {}
full = s.T
def fd(a):
    while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
    return a
inp = {s.K, s.ACL} | set(c.Kpad)
for t in full:
    if t["s"] in rail or t["d"] in rail: 
        for n in (t["s"], t["d"]):
            if n not in rail: fd(n)
        continue
    a, b = fd(t["s"]), fd(t["d"]); par[a] = b
gc = collections.Counter(t["g"] for t in full); C = collections.defaultdict(set); I = collections.defaultdict(set); ND = collections.Counter()
for t in full:
    n = t["s"] if t["s"] not in rail else t["d"]
    if n in rail: continue
    k = fd(n); C[k] |= {t["s"], t["d"]} - rail; I[k].add(t["g"]); ND[k] += 1
print("islands", len(C)); sz = sorted(((len(C[k]), len(I[k]), ND[k], k) for k in C), reverse=True); print("largest (nodes, inputs, transistors):", [z[:3] + ([(round(t["x"]), round(t["y"])) for t in full if t["s"] == z[3] or t["d"] == z[3]][0],) for z in sz[:28]])
print("islands with up to 8 inputs", sum(z[1] <= 8 for z in sz), "up to 12", sum(z[1] <= 12 for z in sz), "up to 16 nodes", sum(z[0] <= 16 for z in sz))
use = collections.Counter(); [use.update({g}) for k in I for g in I[k]]                                        # in how many islands a net is an input
L = simlib.swsim3._lib; T0 = s.c.toggles().astype(np.int64); N_ = 6000; L.sim_quarters(s.c.idx[s.K], 0, 4 * N_, 6000); tg = (s.c.toggles().astype(np.int64) - T0) / N_; ev = {int(n): float(v) for n, v in zip(s.c.net, tg) if gc[int(n)]}
print("toggles of nets with gates per cycle", round(sum(ev.values()), 1), "| pairs (toggle, island) per cycle", round(sum(v * use[n] for n, v in ev.items()), 1)); top = sorted(((v * use[n], round(v, 2), use[n], str(s.nm.get(n, n))) for n, v in ev.items()), reverse=True)[:14]; print("dearest", [(round(a, 1), b, c_, d) for a, b, c_, d in top])
per = collections.Counter()
for k in I:
    for g in I[k]: per[k] += ev.get(g, 0)
print("input changes per cycle by island:", [(round(v, 1), len(C[k]), len(I[k])) for k, v in per.most_common(16)])
b = collections.Counter(); cnt = collections.Counter()
for k in I: q = "1 input" if len(I[k]) == 1 else "2-4" if len(I[k]) <= 4 else "5-8" if len(I[k]) <= 8 else "9-32" if len(I[k]) <= 32 else "33+"; b[q] += per[k]; cnt[q] += 1
print("by number of inputs: islands", dict(cnt), "input changes per cycle", {k: round(v, 1) for k, v in b.items()})
drv = [n for n in inp if any(n in (t["s"], t["d"]) for t in full)]; print("driven inputs with transistor sides on them:", drv)
