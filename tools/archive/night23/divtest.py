"""divtest.py phys cycles : how the 15 stages of the divider count (period of every stage in quarters)"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim("simk.json", phys=float(sys.argv[1])); s.boot(); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; N = int(sys.argv[2]); T0 = s.c.toggles().astype(np.int64).copy(); tr = []; last = None
for i in range(N * 4):
    s.quarter(); v = (s.get(rst), s.get(s9))
    if v != last: tr.append((s.n, s.q, v)); last = v
g = (s.c.toggles().astype(np.int64) - T0); print("transitions of (rst, last stage):", tr[:12]); pos = {}
for t in s.T:
    for k in "sdg": pos.setdefault(t[k], (round(t["x"]), round(t["y"])))
D = [(int(n), int(c)) for n, c in zip(s.c.net, g) if int(n) in pos and 6640 < pos[int(n)][0] < 6920 and 1380 < pos[int(n)][1] < 3140 and c]
R = collections.defaultdict(list)
for n, c in D: R[c].append(n)
print("toggles in the divider column:", [(c, len(v), sorted((pos[x][1], x) for x in v)[:3]) for c, v in sorted(R.items(), reverse=True)][:40]); print("expected toggles of stage k:", [round(N * 4 / 2 ** k, 1) for k in range(1, 17)])
