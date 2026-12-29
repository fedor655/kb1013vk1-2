"""mixpieces.py <work> NET : the egraph nodes (tile pieces) of one net that carry gates, and how the net's
source / drain terminals reach them. For every metal piece with gates on it: gate counts (p / n), the
span of those gates, and the n / p source-drain terminals on diffusion pieces contacted by this piece
directly. A supply net falsely merged with a clock line shows metal pieces with many p gates; a piece
that has both gates and contacts to n sources is where the merge sits (inside one tile piece)."""
import sys, os, json
from collections import defaultdict, Counter
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work, net = sys.argv[1], int(sys.argv[2])
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
innet = np.array([gid.get(int(c)) == net for c in comp])
key = D["key"]
gates = defaultdict(Counter); gpos = defaultdict(list); sd = defaultdict(Counter)
for t in D["TR"]:
    if t[4] >= 0 and innet[t[4]]:
        gates[t[4]][t[2]] += 1; gpos[t[4]].append((t[0], t[1]))
    for k in (5, 6):
        if t[k] >= 0 and innet[t[k]]: sd[t[k]][t[2]] += 1
E = D["E"][~D["removed"]]
KINDS = egraph.KINDS
nbr = defaultdict(list)
for u, v, kd, x, y in E:
    u, v = int(u), int(v)
    if innet[u] and innet[v]:
        nbr[u].append((v, int(kd), x, y)); nbr[v].append((u, int(kd), x, y))
rows = []
for n_, g in gates.items():
    k = key[n_]
    direct = Counter(); cpos = []
    for v, kd, x, y in nbr[n_]:
        if KINDS[kd] == "contact" and sd.get(v):
            direct.update(sd[v]); cpos.append((x, y))
    xs = [p[0] for p in gpos[n_]]; ys = [p[1] for p in gpos[n_]]
    rows.append((g["p"] + g["n"], k, g, (min(xs), min(ys), max(xs), max(ys)), direct, cpos[:4]))
rows.sort(key=lambda r: -r[0])
print(f"net {net}: {int(innet.sum())} nodes, {len(rows)} pieces with gates")
for tot, k, g, bb, direct, cpos in rows:
    print(f"  {k} gates p{g['p']} n{g['n']} span ({bb[0]:.0f},{bb[1]:.0f})-({bb[2]:.0f},{bb[3]:.0f}) "
          f"| contacted S/D n{direct['n']} p{direct['p']} at {[(round(x), round(y)) for x, y in cpos]}")
