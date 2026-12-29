"""netsd.py <netlist.json> L:x:y ... | NET ... : for nets given by a point (needs egraph in cwd) or number:
gate counts and every source/drain transistor with its gate net and other terminal (+ their summaries)"""
import sys, os, json
from collections import Counter
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
G = Counter(); SD = Counter(); GT = Counter(); SDT = Counter()
for t in T:
    G[t["g"]] += 1; GT[(t["g"], t["type"])] += 1
    for k in ("s", "d"): SD[t[k]] += 1; SDT[(t[k], t["type"])] += 1
def summ(n): return f"{n}[g p{GT[(n,'p')]} n{GT[(n,'n')]} | sd p{SDT[(n,'p')]} n{SDT[(n,'n')]}]"
nets = []
for a in sys.argv[2:]:
    if ":" in a:
        sys.path.insert(0, r"D:/kb1013vk1-2/tools")
        import egraph, numpy as np
        if "D_" not in globals():
            D_ = egraph.load("."); comp = np.load("egraph_comp.npy")
            gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
        L, x, y = a.split(":"); nd = egraph.find_node(D_, ".", L, float(x), float(y))
        nets.append((a, gid.get(int(comp[nd])) if nd is not None else None))
    else: nets.append((a, int(a)))
for lab, n in nets:
    print(f"== {lab}: {summ(n)}")
    for t in T:
        if n in (t["s"], t["d"]):
            o = t["d"] if t["s"] == n else t["s"]
            print(f"   {t['id']} {t['type']} ({t['x']:.0f},{t['y']:.0f}) g {summ(t['g'])} other {summ(o)}")
