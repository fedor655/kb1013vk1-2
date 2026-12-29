"""rammap.py nl : the RAM cells (inverter + clocked inverter + transmission gate to the bit line): position, storage net, word lines, bit line, keeper clocks"""
import sys, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; VSS = {k for k, v in nm.items() if v == "VSS"}; VDD = {k for k, v in nm.items() if v == "VDD"}
R = [t for t in T if t.get("tile") == "RAM"]; inv = collections.defaultdict(dict)
for t in R:
    if t["type"] == "p" and (t["s"] in VDD or t["d"] in VDD): inv[(t["g"], t["d"] if t["s"] in VDD else t["s"])]["p"] = t
    if t["type"] == "n" and (t["s"] in VSS or t["d"] in VSS): inv[(t["g"], t["d"] if t["s"] in VSS else t["s"])]["n"] = t
ch = collections.defaultdict(list)
for t in R: ch[t["s"]].append((t, t["d"])); ch[t["d"]].append((t, t["s"]))
out = []
for (q, nq), d in inv.items():
    if "p" not in d or "n" not in d: continue
    fb = [(t, o) for t, o in ch[q] if t["g"] == nq]; tg = [(t, o) for t, o in ch[q] if t["g"] != nq]
    if len(fb) != 2: continue
    k = {}
    for t, o in fb:
        for u, w in ch[o]:
            if u is not t: k[t["type"]] = u["g"]
    out.append(dict(x=next(t["x"] for t, o in fb if t["type"] == "p"), y=next(t["y"] for t, o in fb if t["type"] == "p"), q=q, nq=nq, wp=[t["g"] for t, o in tg if t["type"] == "p"], wn=[t["g"] for t, o in tg if t["type"] == "n"], bl=sorted({o for t, o in tg}), kp=k.get("p"), kn=k.get("n")))
print("cells", len(out), "keeper clocks", collections.Counter((c["kp"], c["kn"]) for c in out)); json.dump(out, open("../out/rammap.json", "w"))
if __name__ == "__main__":
    print("odd cells:", [c for c in out if len(c["wp"]) != 1 or len(c["wn"]) != 1 or len(c["bl"]) != 1][:12])
    rows = collections.defaultdict(list)
    for c in out: rows[(tuple(c["wp"]), tuple(c["wn"]))].append(c)
    print(len(rows), "rows"); [print("  p", k[0], "n", k[1], len(v), "y", sorted({round(c["y"]) for c in v})) for k, v in sorted(rows.items(), key=lambda q: q[1][0]["y"])]
    cols = collections.defaultdict(list)
    for c in out: cols[tuple(c["bl"])].append(c)
    print(len(cols), "bit lines"); [print("  ", k, len(v), "x", sorted({round(c["x"]) for c in v})) for k, v in sorted(cols.items(), key=lambda q: q[1][0]["x"])]
