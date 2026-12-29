import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T)
L = {1130: "b0", 1133: "/b0", 1136: "b1", 1139: "/b1", 1142: "b2", 1145: "/b2"}; f = lambda n: L.get(n, nm.get(n, f"{n}"))
by = collections.defaultdict(list)
for t in T: by[t["s"]].append(t); by[t["d"]].append(t)
C = json.load(open("../out/rammap.json")); xs = sorted({c["bl"][0] for c in C}, key=lambda b: next(c["x"] for c in C if c["bl"][0] == b))
def chain(t0, start):
    out = []; st = [((t0,), t0["d"] if t0["s"] == start else t0["s"])]
    while st:
        ch, m = st.pop()
        if nm.get(m) in ("VDD", "VSS") or gc[m] or len(ch) > 9: out.append((ch, m)); continue
        for t in by[m]:
            if t not in ch: st.append((ch + (t,), t["d"] if t["s"] == m else t["s"]))
    return out
for i, b in enumerate(xs):
    blk, bm = i // 5, (i % 5 if (i // 5) % 2 == 0 else 4 - i % 5); s = collections.defaultdict(set); tr = collections.defaultdict(set)
    for t in by[b]:
        if t.get("tile") == "RAM": continue
        for ch, e in chain(t, b):
            if nm.get(e) in ("VDD", "VSS"): s[("W" + t["type"], f(e))].add(" ".join(f(u["g"]) for u in ch)); [tr[("W" + t["type"], f(e))].add((round(u["x"]), round(u["y"]))) for u in ch]
    for t in T:
        if t["g"] == b:
            for s0 in (t["s"], t["d"]):
                o = t["d"] if t["s"] == s0 else t["s"]
                for ch, e in chain(t, s0):
                    if nm.get(e) in ("VDD", "VSS"): s[("R" + t["type"] + f"->{f(s0)}", f(e))].add(" ".join(f(u["g"]) for u in ch)); [tr[("R" + t["type"] + f"->{f(s0)}", f(e))].add((round(u["x"]), round(u["y"]))) for u in ch]
    print(f"col {i:2d} bit {(0, 1, 2, 3)[blk]} BM {bm} net {b}", *(f"\n     {k[0]} {k[1]}: {' | '.join(sorted(v))}   devices {len(tr[k])}" for k, v in sorted(s.items())))
