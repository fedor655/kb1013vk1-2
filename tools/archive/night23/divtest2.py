import sys; sys.path.insert(0, "../t"); from simlib import *
N = int(sys.argv[1]); G = {}
for k in (.03, .08):
    s = Sim("simk.json", phys=k); s.boot(); T0 = s.c.toggles().astype(np.int64).copy()
    for i in range(N): s.cycle()
    G[k] = dict(zip([int(n) for n in s.c.net], (s.c.toggles().astype(np.int64) - T0).tolist())); DL = delays(s.T, s.cond, s.cap, s.VDD, s.VSS, k); print(k, {n: DL[n] for n in (953, 950, 656, 658) if n in DL})
pos = {}
for t in s.T:
    for q in "sdg": pos.setdefault(t[q], (round(t["x"]), round(t["y"])))
d = [(pos[n], n, G[.03][n], G[.08][n]) for n in G[.03] if n in pos and (G[.03][n] or G[.08][n]) and abs(G[.08][n] - G[.03][n]) > .3 * max(G[.03][n], G[.08][n])]
print(len(d)); [print("  ", z) for z in sorted(d, key=lambda z: -max(z[2:]))[:40]]
print("column:"); [print("  ", pos[n], n, G[.03][n], G[.08][n]) for n in sorted((n for n in pos if 8860 < pos[n][0] < 9070 and 940 < pos[n][1] < 2420 and n in G[.03] and G[.03][n]), key=lambda n: pos[n][1])]
