"""gonly.py <work> [N] : gate-only nets (gates, no source/drain, no name), biggest first, with what
hangs on them: contacts to diffusion pieces (and whether those pieces carry any transistor terminal
at all), the pieces' extent, and edge kinds. Tells a metal break (no contact at all) from a broken
driver diffusion (contact to a piece with no terminals)."""
import sys, os, json, pickle
from collections import defaultdict, Counter
import numpy as np
work = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 40
KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad"]
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
T = nl["transistors"]
gates, sds = Counter(), Counter()
for t in T:
    if t["g"] is not None: gates[t["g"]] += 1
    for k in ("s", "d"):
        if t[k] is not None: sds[t[k]] += 1
named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
gonly = {n for n in gates if n not in sds and n not in named}
# terminals per node
term = Counter()
for t in D["TR"]:
    for k in (4, 5, 6):
        if t[k] >= 0: term[int(t[k])] += 1
net_nodes = defaultdict(list)
for i, k in enumerate(D["key"]):
    n = gid.get(int(comp[i]))
    if n in gonly: net_nodes[n].append(i)
E = D["E"]; rem = D["removed"]
ekind = defaultdict(Counter); dpieces = defaultdict(set)
node_net = {i: n for n, ns in net_nodes.items() for i in ns}
for i in range(len(E)):
    if rem[i]: continue
    u, v, k = int(E[i, 0]), int(E[i, 1]), int(E[i, 2])
    n = node_net.get(u)
    if n is None: continue
    ekind[n][KINDS[k]] += 1
xy = defaultdict(list)
for t in T:
    if t["g"] in gonly: xy[t["g"]].append((t["x"], t["y"]))
rows = []
for n in gonly:
    keys = [D["key"][i] for i in net_nodes[n]]
    nd = sum(1 for k in keys if isinstance(k, tuple) and len(k) == 3 and k[1] == "D")
    nm = sum(1 for k in keys if isinstance(k, tuple) and len(k) == 3 and k[1] == "M")
    xs = [p[0] for p in xy[n]]; ys = [p[1] for p in xy[n]]
    rows.append((gates[n], n, nm, nd, dict(ekind[n]), (min(xs), max(xs), min(ys), max(ys))))
rows.sort(reverse=True)
print("gate-only nets", len(gonly), "gates", sum(gates[n] for n in gonly))
print("by #gates:", Counter(min(r[0], 10) for r in rows))
print("with a D piece attached (contact to diffusion w/o terminals):", sum(1 for r in rows if r[3] > 0),
      " gates", sum(r[0] for r in rows if r[3] > 0))
for r in rows[:N]:
    g_, n, nm, nd, ek, bb = r
    print(f"net {n:5d} gates {g_:3d} metal {nm:3d} diff {nd:2d} edges {ek} gates x {bb[0]:.0f}-{bb[1]:.0f} y {bb[2]:.0f}-{bb[3]:.0f}")
