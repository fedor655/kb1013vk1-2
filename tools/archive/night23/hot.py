"""hot.py : which lines ask the most questions: changes per cycle x islands that hang on them; how the islands group by their clock lines"""
import sys; sys.path.insert(0, "../t"); from lock import *; import ctypes, simlib
c = Co(sys.argv[1]); c.s.load("../out/stk.npz"); L = simlib.swsim3._lib; s = c.s; d = s.dev; com = lambda p, n: ({p["s"], p["d"]} & {n["s"], n["d"]}).pop(); ix = s.c.idx; net = s.c.net
scan = (ctypes.c_int * 2)(ix[com(d(5326.5, 6727, "p"), d(5341, 6848, "n"))], ix[com(d(4948.5, 6703, "p"), d(4948, 6820, "n"))]); K = (ctypes.c_int * 4)(*[ix[n] for n in c.Kpad]); rows = (ctypes.c_int * 2)(0, 0)
while s.q: s.quarter()
def play(n):
    for i in range(0, n, 512): rows[1] = 4 if i == 12288 else 0 if i > 16384 else rows[1]; rows[0] = (1 << (i // 4096 % 4)) if i > 20000 and i // 2048 % 2 else 0; L.sim_game(ix[s.K], scan, K, rows, 512, 6000)
play(40000); L.sim_count_quiet(1); L.sim_reset_toggles(); N0 = 60000; play(N0); tg = np.zeros(len(net), np.uint32); L.sim_get_toggles(tg.ctypes.data); tg = tg / N0
T = s.T; rail = s.VDD | s.VSS; drv = rail | {s.K, s.ACL} | set(c.Kpad); p = {}
def f(a):
    while p.setdefault(a, a) != a: p[a] = p[p[a]]; a = p[a]
    return a
for t in T:
    if t["s"] not in drv and t["d"] not in drv: p[f(t["s"])] = f(t["d"])
I = collections.defaultdict(lambda: [set(), set(), 0])
for t in T:
    o = t["s"] if t["s"] not in drv else t["d"] if t["d"] not in drv else None
    if o is None: continue
    r = f(o); I[r][0].add(t["g"]); I[r][1] |= {x for x in (t["s"], t["d"]) if x not in drv}; I[r][2] += 1; I[r][0] |= {x for x in (t["s"], t["d"]) if x in drv and x not in rail}
us = collections.defaultdict(set)
for r, (g, n, k) in I.items():
    for x in g: us[x].add(r)
A = sorted(((tg[ix[n]] * len(v), tg[ix[n]], len(v), n) for n, v in us.items() if n in ix), reverse=True); tot = sum(a[0] for a in A); cum = 0; print("islands", len(I), "uses touched per cycle", round(tot))
for w, t, k, n in A[:26]: cum += w; print(f"net {n:6d} {s.nm.get(n, ''):10s} changes/cycle {t:5.2f} islands {k:4d} -> {w:6.1f}  ({cum / tot:4.0%})")
hot = {n for w, t, k, n in A if t > .4}; G = collections.defaultdict(list); tr = lambda n: tg[ix[n]] if n in ix else 0
for r, (g, n, k) in I.items():
    h = frozenset(x for x in g if x in hot); cold = sum(tr(x) for x in g if x not in hot) + sum(tr(x) for x in n if x not in g); G[h].append((round(cold, 3), len(g) + len(n), r))
print("groups by the set of hot lines", len(G)); 
for h, v in sorted(G.items(), key=lambda z: -len(z[1]) * sum(tr(x) for x in z[0]))[:22]: q = [x for x in v if x[0] < .05]; print(f"hot lines {len(h)} ({sum(tr(x) for x in h):5.2f} changes/cycle): islands {len(v):4d}, of them quiet {len(q):4d} with {sum(x[1] for x in q):5d} bits; questions/cycle <= {len(v) * sum(tr(x) for x in h):6.1f}")
json.dump({str(r): dict(g=sorted(g), n=sorted(n)) for r, (g, n, k) in I.items()}, open("../out/islands.json", "w")); json.dump({str(int(n)): float(t) for n, t in zip(net, tg)}, open("../out/rates.json", "w"))
