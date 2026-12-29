"""nlcmp.py a.json b.json : side-by-side health numbers of two chip netlists"""
import sys, json
from collections import defaultdict
def health(fn):
    nl = json.load(open(fn)); T = nl["transistors"]
    sd = defaultdict(lambda: [0, 0]); gates = defaultdict(int)
    for t in T:
        if t["g"] is not None: gates[t["g"]] += 1
        for k in ("s", "d"):
            if t[k] is not None: sd[t[k]][0 if t["type"] == "n" else 1] += 1
    logic = [t for t in T if t["tile"] != "ROM"]
    r = {}
    r["transistors"] = len(T); r["nets"] = len(nl["nets"])
    r["S==D"] = sum(1 for t in logic if t["s"] is not None and t["s"] == t["d"])
    r["G in (S,D)"] = sum(1 for t in logic if t["g"] is not None and t["g"] in (t["s"], t["d"]))
    r["mixed nets >=5p&>=5n"] = sum(1 for n, (a, b) in sd.items() if a >= 5 and b >= 5)
    r["mixed terminals"] = sum(a + b for n, (a, b) in sd.items() if a >= 5 and b >= 5)
    r["dangling S/D"] = sum(1 for n, (a, b) in sd.items() if a + b == 1 and not gates.get(n))
    r["gate-only nets"] = sum(1 for n in gates if n not in sd)
    big = sorted(sd, key=lambda n: -(sd[n][0] + sd[n][1]))[:6]
    r["biggest"] = [(n, sd[n][1], sd[n][0], gates.get(n, 0)) for n in big]
    return r
a, b = health(sys.argv[1]), health(sys.argv[2])
for k in a:
    print(f"{k:22s} {str(a[k]):>12s}  {str(b[k])}" if k != "biggest" else f"{k}: {a[k]}\n{'':22s} -> {b[k]}")
