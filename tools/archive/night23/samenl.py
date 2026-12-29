"""samenl.py a.json b.json : are two netlists the same up to the numbers of the nets, and which nets of a have been joined in b"""
import sys, json, collections
A, B = (json.load(open(f)) for f in sys.argv[1:3]); key = lambda t: (t["x"], t["y"], t["type"]); a, b = ({key(t): t for t in N["transistors"]} for N in (A, B)); print("transistors", len(A["transistors"]), len(B["transistors"]), "places only in a", [k for k in a if k not in b][:5], "only in b", [k for k in b if k not in a][:5]); m = collections.defaultdict(collections.Counter); bad = 0
for k, t in a.items():
    u = b.get(k)
    if u:
        for q in "gsd": m[t[q]][u[q]] += 1
        bad += t.get("wl") != u.get("wl")
print("transistors with another size", bad); split = {n: dict(c) for n, c in m.items() if len(c) > 1}; print("nets of a that fall apart in b", split); inv = collections.defaultdict(set)
for n, c in m.items():
    for v in c: inv[v].add(n)
print("nets of b made of several nets of a", {v: sorted(s) for v, s in inv.items() if len(s) > 1}); ca, cb = A["nets"], B["nets"]; dc = [(n, ca[str(n)].get("cap"), cb[str(next(iter(c)))].get("cap")) for n, c in m.items() if len(c) == 1 and str(n) in ca and str(next(iter(c))) in cb and abs((ca[str(n)].get("cap") or 0) - (cb[str(next(iter(c)))].get("cap") or 0)) > 1e-6]; print("nets with another capacitance", len(dc), dc[:8])
