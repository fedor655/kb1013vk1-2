"""logic.py nl.json x,y,term | net,NNN,net  [depth] : pull-up and pull-down paths of a net as conditions on gate nets (series chains to the rails), recursively"""
import json, sys, math, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; x, y, q = sys.argv[2].split(","); D = int(sys.argv[3]) if len(sys.argv) > 3 else 1
gc = collections.Counter(t["g"] for t in T); by = collections.defaultdict(list); lab = dict(kv.split("=") for kv in sys.argv[4:]); L = {int(v): k for k, v in lab.items()}
for t in T:
    if t["s"] == t["d"]: continue
    for k in (t["s"], t["d"]): by[k].append(t)
name = lambda n: L.get(n, str(n)); rail = lambda n: nm.get(n) in ("VDD", "VSS")
def paths(n, ty, lim=8):
    out = []; big = []
    def go(m, seen, ch):
        if len(out) > 24: return
        for t in by[m]:
            if t["type"] != ty or id(t) in ch_ids: continue
            o = t["d"] if t["s"] == m else t["s"]
            if o in seen: continue
            c2 = ch + [t]
            if rail(o): out.append((c2, nm[o])); continue
            # an inner node of a chain: few terminals and no gate on it
            if gc.get(o, 0) or len(by[o]) > 6 or len(c2) >= lim: big.append((c2, o)); continue
            ch_ids.add(id(t)); go(o, seen | {o}, c2); ch_ids.discard(id(t))
    ch_ids = set(); go(n, {n}, []); return out, big
seen = set()
def show(n, lev):
    if n in seen or rail(n) or lev > D: return
    seen.add(n); print("  " * lev + f"[{name(n)}] gates {gc[n]}")
    nx = []
    for ty, sg in (("p", "0"), ("n", "1")):
        o, b = paths(n, ty)
        for c, r in o: print("  " * lev + f"   {ty} -> {r}: " + " & ".join(f"{name(t['g'])}={sg}({t['x']:.0f},{t['y']:.0f})" for t in c)); nx += [t["g"] for t in c]
        for c, m in b: print("  " * lev + f"   {ty} -> net {name(m)} ({gc[m]} gates): " + " & ".join(f"{name(t['g'])}={sg}({t['x']:.0f},{t['y']:.0f})" for t in c)); nx += [t["g"] for t in c] + [m]
    for m in dict.fromkeys(nx): show(m, lev + 1)
if __name__ == "__main__":
    if x == "net": show(int(y), 0)
    else: t = min(T, key=lambda t: math.hypot(t["x"] - float(x), t["y"] - float(y))); show(t[q], 0)
