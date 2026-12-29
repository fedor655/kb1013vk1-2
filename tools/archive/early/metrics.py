"""metrics.py nl.json ... : S==D, G in (S,D), mixed terminals, dangling S/D, gate-only nets, undriven gates"""
import sys, json
from collections import Counter, defaultdict
for p in sys.argv[1:]:
    nl = json.load(open(p))
    T = nl["transistors"]
    named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
    g, sd = Counter(), Counter(); ty = defaultdict(Counter)
    for t in T:
        if t["g"] is not None: g[t["g"]] += 1
        for k in ("s", "d"):
            if t[k] is not None: sd[t[k]] += 1; ty[t[k]][t["type"]] += 1
    seq = sum(1 for t in T if t["s"] is not None and t["s"] == t["d"])
    gin = sum(1 for t in T if t["g"] is not None and t["g"] in (t["s"], t["d"]))
    mixed = sum(1 for t in T for k in ("s", "d") if t[k] is not None and ty[t[k]]["n"] >= 5 and ty[t[k]]["p"] >= 5)
    dang = sum(1 for t in T for k in ("s", "d") if t[k] is not None and sd[t[k]] == 1 and not g.get(t[k]) and t[k] not in named)
    gonly = sum(1 for n in g if n not in sd and n not in named)
    undr = sum(1 for t in T if t["g"] is not None and t["g"] not in sd and t["g"] not in named)
    print(f"{p.split('/')[-1]:28s} T {len(T)} S==D {seq} GinSD {gin} mixed {mixed} dangling {dang} gate-only {gonly} undriven {undr}")
