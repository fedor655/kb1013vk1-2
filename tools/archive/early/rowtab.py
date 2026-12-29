"""rowtab.py <netlist> [x0 x1] : per-row table of the right clock column (rows at the p-input column, pitch 62.57).
Globals: A=phiA(872,4431) B=phiB(861) b1=898 b2=2814 R=862 P=852 S=318 V=VDD G=VSS; other nets: id(+'*' if the net has
only one S/D terminal in the whole chip)."""
import sys, json, collections
nl = json.load(open(sys.argv[1]))
x0, x1 = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (8570, 8800)
TT = nl["transistors"]
nm = {int(k): v.get("name") for k, v in nl["nets"].items()}
deg = collections.Counter(); gdeg = collections.Counter()
for t in TT:
    deg[t["s"]] += 1; deg[t["d"]] += 1; gdeg[t["g"]] += 1
import os; sys.path.append(os.path.dirname(os.path.abspath(__file__))); import globs; G = globs.resolve(nl)
def lab(n):
    if n in G: return G[n]
    if nm.get(n) == "VDD": return "V"
    if nm.get(n) == "VSS": return "G"
    return f"{n}" + ("*" if deg[n] + gdeg[n] <= 1 else "")
T = [t for t in TT if x0 <= t["x"] <= x1 and 1150 <= t["y"] <= 4420]
rows = [1400.5, 1463.0] + [1549 + 62.57 * k for k in range(36)] + [3824.0, 3887.0, 3972.0, 4012.0, 4072.5, 4098.5, 4160.0, 4222.5, 4285.5, 4348.0]
used = set()
for r, yr in enumerate(rows, 1):
    sel = sorted([t for t in T if abs(t["y"] - yr) <= 31.3 and t["id"] not in used], key=lambda t: t["x"])
    for t in sel: used.add(t["id"])
    cells = [f"{t['type']}{int(t['x'])}{t['y']-yr:+.0f}:{lab(t['g'])}|{lab(t['s'])},{lab(t['d'])}" for t in sel]
    print(f"r{r:02d} y{yr:6.0f}  " + "  ".join(cells))
left = [t for t in T if t["id"] not in used]
print("unassigned:", [(t["type"], t["x"], t["y"]) for t in left])
