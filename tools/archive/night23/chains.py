"""chains.py nl net [max len] [filter gate,...] : all products (series p chains) from the net to VDD, inner nodes without gates; printed as sorted gate lists with the terms' positions"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); by = collections.defaultdict(list)
for t in T:
    if t["type"] == "p" and t["s"] != t["d"] and t["g"] not in (t["s"], t["d"]): by[t["s"]].append(t); by[t["d"]].append(t)
def chains(n0, lim=30, cap=20000):
    out = []; st = [(n0, None, (), frozenset([n0]))]; k = 0
    while st and k < cap:
        m, came, ch, seen = st.pop(); k += 1
        for t in by[m]:
            if t is came: continue
            o = t["d"] if t["s"] == m else t["s"]
            if o in seen or nm.get(o) == "VSS": continue
            c2 = ch + (t,)
            if nm.get(o) == "VDD" or gc[o]: out.append((c2, nm.get(o, str(o)))); continue
            if len(c2) < lim: st.append((o, t, c2, seen | {o}))
    return out, k
if __name__ == "__main__":
    n = int(sys.argv[2]); lim = int(sys.argv[3]) if len(sys.argv) > 3 else 24; F = {int(x) for x in sys.argv[4].split(",")} if len(sys.argv) > 4 else None; out, k = chains(n, lim); f = lambda g: nm.get(g, str(g)); print("net", n, "chains", len(out), "visited", k)
    uniq = {}
    for c, e in out:
        g = frozenset(t["g"] for t in c); uniq.setdefault((g, e), c)
    keys = [q for q in uniq if not any(o[0] < q[0] and o[1] == q[1] for o in uniq)]; print("different minimal products", len(keys))
    for g, e in sorted(keys, key=lambda q: (len(q[0]), sorted(q[0]))):
        if F and not F & g: continue
        print("  ", len(g), "->", e, " ".join(f"{f(t['g'])}({t['x']:.0f},{t['y']:.0f})" for t in uniq[(g, e)]))
