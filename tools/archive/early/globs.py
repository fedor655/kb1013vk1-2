"""globs.py: resolve the clock/rail nets of a netlist by anchor transistors (positions are stable across builds,
net numbers are not).  resolve(nl) -> {net_id: label};  ids(nl) -> {label: [net ids]}"""
ANCH = [  # label, type, x, y, terminal ('g' or 'sd')
    ("A", "p", 8597, 2653, "g"),      # phiA: pass p of right-column row 21
    ("A2", "p", 8633, 4884, "sd"),    # phiA after the p+ crossunder D730 (bus of p sources, bottom right)
    ("B", "n", 8771, 2671, "g"),      # phiB: n8771 of row 21
    ("b1", "p", 8618, 2675, "g"),     # inverse phiB, upper part of line x 8622
    ("b2", "p", 8617, 2863, "g"),     # inverse phiB, lower part of line x 8622
    ("R", "n", 8748, 2695, "g"),      # 862: stage-input reset
    ("S", "p", 8485, 1824, "g"),      # 318: stage-input load pass
    ("P", "p", 7519.5, 1444.5, "g"),  # PRE
]
def _near(T, ty, x, y):
    best = None
    for t in T:
        if t["type"] != ty: continue
        d = (t["x"] - x) ** 2 + (t["y"] - y) ** 2
        if best is None or d < best[0]: best = (d, t)
    return best[1] if best and best[0] <= 36 else None
def ids(nl):
    T = nl["transistors"]; out = {}
    for lab, ty, x, y, term in ANCH:
        t = _near(T, ty, x, y)
        if t is None: continue
        if term == "g": out.setdefault(lab, []).append(t["g"])
        else:
            # the S/D terminal that is a big net (the bus), not the local one
            import collections
            c = collections.Counter()
            for u in T: c[u["s"]] += 1; c[u["d"]] += 1
            out.setdefault(lab, []).append(max((t["s"], t["d"]), key=lambda n: c[n]))
    for k, v in nl["nets"].items():
        nmv = v.get("name")
        if nmv in ("VDD", "VSS"): out.setdefault("V" if nmv == "VDD" else "G", []).append(int(k))
    return out
def resolve(nl):
    r = {}
    for lab, L in ids(nl).items():
        for n in L: r.setdefault(n, "A" if lab == "A2" else lab)
    return r
if __name__ == "__main__":
    import sys, json
    nl = json.load(open(sys.argv[1]))
    for k, v in ids(nl).items(): print(k, v[:6], "..." if len(v) > 6 else "")
