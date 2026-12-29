"""chaintops.py <netlist> [gate=850] [y0=4220 y1=4245]: the tops of the decoder-matrix p chains (the p's whose gate is the
top row): for each, the top node, its gates (positions), S/D devices above the matrix (y < 4200), and whether it has a
predischarge n (gate = PRE 880-like line) to VSS."""
import sys, json, collections
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
gl = collections.defaultdict(list); sl = collections.defaultdict(list)
for t in T:
    gl[t["g"]].append(t)
    for k in ("s", "d"): sl[t[k]].append(t)
y0, y1 = float(opt.get("y0", 4220)), float(opt.get("y1", 4245))
tops = [t for t in T if t["type"] == "p" and y0 <= t["y"] <= y1 and t["orient"] == "v" and 2500 < t["x"] < 7000]
tops.sort(key=lambda t: t["x"])
gtop = collections.Counter(t["g"] for t in tops)
print("top-row gates:", gtop.most_common(5))
def nm(n): return names.get(n, str(n))
res = []
for t in tops:
    # top node = the S/D that does not continue down in the chain (the one with fewer devices below y1)
    cand = []
    for k in ("s", "d"):
        n = t[k]; below = [u for u in sl[n] if u is not t and u["y"] > y1 - 2]
        cand.append((len(below), n))
    cand.sort(); top = cand[0][1]
    gs = gl[top]; sds = [u for u in sl[top] if u is not t]
    pre = [u for u in sds if u["type"] == "n" and names.get(u["s"] if u["d"] == top else u["d"]) in ("VSS",)]
    up = [u for u in sds if u["y"] < 4200]
    res.append((t["x"], top, len(gs), [(round(u["x"]), round(u["y"])) for u in gs][:4], len(sds),
                [(u["type"], round(u["x"]), round(u["y"]), u["g"]) for u in up][:4], len(pre)))
ok = sum(1 for r in res if r[2] > 0)
print(f"{len(res)} chain tops; {ok} top nodes drive gates; {sum(1 for r in res if r[6])} have an n to VSS")
for r in res: print(f"x {r[0]:7.1f} top {r[1]:5d} gates {r[2]:2d} {r[3]}  sd {r[4]} up {r[5]} preN {r[6]}")
