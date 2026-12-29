"""groups.py nl : groups of same-type transistors joined through nets without gates; a group must reach its rail (p: VDD, n: VSS) or be a transmission gate (a group of the other type between the same nets)"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = [t for t in nl["transistors"] if t.get("tile") not in ("ROM", "ROMT") and t["s"] != t["d"]]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in nl["transistors"]); f = lambda n: nm.get(n, str(n))
PADS = {n for t in nl["transistors"] for n in ()}
def groups(ty):
    par = {}
    def fd(a):
        while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
        return a
    dev = [t for t in T if t["type"] == ty]; term = lambda n: gc[n] > 0 or nm.get(n) in ("VDD", "VSS")
    for t in dev:
        a = ("t", id(t))
        for n in (t["s"], t["d"]):
            if not term(n): par[fd(a)] = fd(("n", n))
            else: fd(a)
    G = collections.defaultdict(list)
    for t in dev: G[fd(("t", id(t)))].append(t)
    out = []
    for g in G.values(): out.append((g, frozenset(n for t in g for n in (t["s"], t["d"]) if term(n))))
    return out
P, NN = groups("p"), groups("n"); Bp = collections.Counter(frozenset(x) for _, x in P); Bn = collections.Counter(frozenset(x) for _, x in NN); names = lambda B: {f(n) for n in B}
print("groups p", len(P), "n", len(NN)); bad = []
for ty, G, other, rail, wrong in (("p", P, Bn, "VDD", "VSS"), ("n", NN, Bp, "VSS", "VDD")):
    for g, B in G:
        nB = names(B)
        if rail in nB and wrong not in nB: continue
        if len(B) == 2 and B in other and not nB & {"VDD", "VSS"}: continue
        inner = {n for t in g for n in (t["s"], t["d"])} - set(B)
        bad.append((ty, g, B, inner))
print("groups without their rail that are no pair of keys:", len(bad))
for ty, g, B, inner in sorted(bad, key=lambda z: (z[1][0]["y"], z[1][0]["x"])):
    if any(t.get("tile") == "RAM" for t in g) and len(g) < 3: pass
    print(f"  {ty} x{len(g)} ends {sorted(names(B))} inner {sorted(inner)[:6]}:", " ".join(f"({t['x']:.0f},{t['y']:.0f}) g {f(t['g'])}" for t in g[:8]), "..." if len(g) > 8 else "")
