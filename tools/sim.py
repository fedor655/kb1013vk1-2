"""Switch-level simulation of an extracted netlist (no timing, equal drive strengths).

Usage: python -I sim.py <dir> --in NAME=SPEC ... --out NAME=SPEC ... [--region x0 x1 y0 y1]
SPEC: M@x,y  metal at a point      D@x,y  diffusion at a point
      G@x,y  gate net of the transistor at that point      N<id>  net id
Rails are the nets named VDD / VSS in netlist.json (see extract.py "names").
Every input combination is applied; nets are evaluated iteratively: a node pulled
only to VDD (or to an input at 1) is 1, only to VSS (or an input at 0) is 0, both is X,
none keeps its previous value (charge storage).  Prints the truth table.
"""
import sys, os, json, itertools
from collections import defaultdict
import numpy as np

d = sys.argv[1]; args = sys.argv[2:]
nl = json.load(open(os.path.join(d, "netlist.json")))
lb = np.load(os.path.join(d, "labels.npz")); reg, mreg = lb["reg"], lb["mreg"]
dnet = {r: int(n) for n, v in nl["nets"].items() for r in v["diff"]}
mnet = {j: int(n) for n, v in nl["nets"].items() for j in v["metal"]}
T = [t for t in nl["transistors"] if t["g"] is not None]
if "--region" in args:
    i = args.index("--region"); x0, x1, y0, y1 = map(float, args[i + 1:i + 5]); args = args[:i] + args[i + 5:]
    T = [t for t in T if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1]
rail = {}
for n, v in nl["nets"].items():
    if v.get("name") == "VDD": rail[int(n)] = 1
    if v.get("name") == "VSS": rail[int(n)] = 0

def resolve(spec):
    if spec.startswith("N"): return int(spec[1:])
    kind, xy = spec.split("@"); x, y = map(int, xy.split(","))
    if kind == "M":
        v = mreg[y - 1:y + 2, x - 1:x + 2].ravel(); v = v[v > 0]
        return mnet[int(np.bincount(v).argmax())]
    if kind == "D":
        v = reg[y - 1:y + 2, x - 1:x + 2].ravel(); v = v[v > 0]
        return dnet[int(np.bincount(v).argmax())]
    if kind == "G":
        t = min(nl["transistors"], key=lambda t: abs(t["x"] - x) + abs(t["y"] - y))
        return t["g"]
    raise ValueError(spec)

ins, outs = [], []
for a in args:
    pass
k = 0
while k < len(args):
    if args[k] in ("--in", "--out"):
        name, spec = args[k + 1].split("=")
        (ins if args[k] == "--in" else outs).append((name, resolve(spec)))
        k += 2
    else:
        k += 1

def evaluate(inp, prev=None):
    val = dict(prev or {}); val.update(rail); val.update(inp)
    fixed = set(rail) | set(inp)
    nodes = {n for t in T for n in (t["s"], t["d"])} - fixed
    for _ in range(100):
        adj = defaultdict(list)
        for t in T:
            g = val.get(t["g"])
            if g not in (0, 1): continue
            if (g == 1) == (t["type"] == "n"):
                adj[t["s"]].append(t["d"]); adj[t["d"]].append(t["s"])
        new = {}
        for nd in nodes:
            seen, st, drv = {nd}, [nd], set()
            while st:
                x = st.pop()
                for y in adj[x]:
                    if y in seen: continue
                    seen.add(y)
                    if y in fixed: drv.add(val[y])
                    else: st.append(y)
            new[nd] = drv.pop() if len(drv) == 1 else ("X" if drv else val.get(nd))
        if all(new[n] == val.get(n) for n in nodes): break
        val.update(new)
    return val

names = [n for n, _ in ins]
print("nets:", ", ".join(f"{n}=N{v}" for n, v in ins + outs))
print(" ".join(f"{n:>4}" for n in names), " | ", " ".join(f"{n:>6}" for n, _ in outs))
for vals in itertools.product((0, 1), repeat=len(ins)):
    v = evaluate({net: b for (_, net), b in zip(ins, vals)})
    print(" ".join(f"{b:>4}" for b in vals), " | ", " ".join(f"{str(v.get(net)):>6}" for _, net in outs))
