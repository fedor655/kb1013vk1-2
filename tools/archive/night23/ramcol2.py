import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); f = lambda n: nm.get(n, f"{n}")
by = collections.defaultdict(list)
for t in T: by[t["s"]].append(t); by[t["d"]].append(t)
C = json.load(open("../out/rammap.json")); xs = sorted({c["bl"][0] for c in C}, key=lambda b: next(c["x"] for c in C if c["bl"][0] == b))
def chain(t0, start):                      # from a device, away from start, through inner nodes without gates
    out = []; st = [((t0,), t0["d"] if t0["s"] == start else t0["s"])]
    while st:
        ch, m = st.pop()
        if nm.get(m) in ("VDD", "VSS") or gc[m] or len(ch) > 7: out.append((ch, m)); continue
        nx = [t for t in by[m] if t not in ch]
        if not nx: out.append((ch, m))
        for t in nx: st.append((ch + (t,), t["d"] if t["s"] == m else t["s"]))
    return out
for i, b in enumerate(xs):
    blk, bm = i // 5, (i % 5 if (i // 5) % 2 == 0 else 4 - i % 5); print(f"col {i:2d} bit {(0, 1, 2, 3)[blk]} BM {bm} net {b}")
    for t in by[b]:
        if t.get("tile") == "RAM": continue
        for ch, e in chain(t, b): print("     write", " & ".join(f"{f(u['g'])}={'01'[u['type'] == 'n']}({u['x']:.0f},{u['y']:.0f})" for u in ch), "->", f(e))
    for t in T:
        if t["g"] == b:
            for s0 in (t["s"], t["d"]):
                for ch, e in chain(t, s0): print(f"     read {t['type']} from {f(s0)}:", " & ".join(f"{f(u['g'])}={'01'[u['type'] == 'n']}({u['x']:.0f},{u['y']:.0f})" for u in ch), "->", f(e)) if (nm.get(s0) in ("VDD", "VSS")) else None
