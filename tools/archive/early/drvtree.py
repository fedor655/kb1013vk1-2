"""drvtree.py <netlist.json> NET [depth=3] : who drives a net: every transistor with a source/drain on it
(type, gate net, the other terminal), then the same for the gate nets, recursively. Rails 0/1/721 stop."""
import sys, json, collections
nl = json.load(open(sys.argv[1])); root = int(sys.argv[2]); depth = int(sys.argv[3]) if len(sys.argv) > 3 else 3
T = nl["transistors"]
sd = collections.defaultdict(list); gc = collections.Counter()
for t in T:
    if t["g"] is not None: gc[(t["g"], t["type"])] += 1
    for k in ("s", "d"):
        if t[k] is not None: sd[t[k]].append(t)
RAIL = {0: "VDD", 1: "VSS", 721: "GND"}
def nm(n): return RAIL.get(n, str(n))
def g(n): return f"g(p{gc[(n,'p')]} n{gc[(n,'n')]})"
seen = set()
def walk(n, d, ind):
    if n in seen: print(ind + f"{nm(n)} (seen)"); return
    seen.add(n)
    print(ind + f"net {nm(n)} {g(n)} sd {len(sd[n])}")
    if d == 0 or n in RAIL: return
    for t in sd[n][:12]:
        o = t["d"] if t["s"] == n else t["s"]
        print(ind + f"  <- T{t['id']} {t['type']} ({t['x']:.0f},{t['y']:.0f}) gate {nm(t['g'])} other {nm(o)}")
    gates = []
    for t in sd[n][:12]:
        if t["g"] not in RAIL and t["g"] not in gates and t["g"] is not None: gates.append(t["g"])
    for gn in gates: walk(gn, d - 1, ind + "    ")
walk(root, depth, "")
