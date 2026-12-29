"""irnets.py <netlist> : nets of the eight instruction-register template cells (tile label IRT)"""
import sys, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
gat = collections.defaultdict(list); sd = collections.defaultdict(list)
for t in T:
    gat[t["g"]].append(t); sd[t["s"]].append(t); sd[t["d"]].append(t)
def nm(n): return names.get(n, str(n))
def prof(n):
    g = gat[n]; s = sd[n]; xs = [t["x"] for t in g + s]
    return f"{nm(n)}[{len(g)}g/{len(s)}sd x{min(xs):.0f}..{max(xs):.0f}]" if xs else nm(n)
IR = [t for t in T if t.get("tile") == "IRT"]
REL = {"P1": (0, 0), "P2": (0, 23), "U1": (-30.5, 2), "U2": (-17.5, 73), "T1": (-36, -180), "T2": (-13, -180), "T3": (-34, -89), "T4": (-3, -89), "T5": (8, -134), "T6": (20, -110)}
C = [(2793, 3357.5, 1), (3271, 3359.5, 1), (3817, 3362.5, 1), (4454, 3364.5, 1), (4909, 3366.5, 1), (5496, 3369, -1), (5951, 3371, -1), (6957, 3375.5, 1)]
out = {}
for b, (xd, yd, m) in enumerate(C):
    dev = {}
    for k, (dx, dy) in REL.items():
        X, Y = round(xd + m * dx, 1), round(yd + dy, 1)
        dev[k] = [t for t in IR if abs(t["x"] - X) < 0.2 and abs(t["y"] - Y) < 0.2][0]
    r = dict(DATA=dev["P1"]["g"], OUT=dev["P1"]["s"], X=dev["U1"]["s"], B=dev["P2"]["d"], VSS=dev["T1"]["s"], STB=dev["P2"]["g"],
             L3437=dev["U2"]["g"], TOP=dev["T1"]["g"], C929=dev["T5"]["g"], P=dev["T6"]["g"])
    out[b] = r
    print(f"bit {b}: " + "  ".join(f"{k} {prof(v)}" for k, v in r.items() if k not in ("OUT", "VSS")) + f"  VSS {nm(r['VSS'])}")
json.dump(out, open("irnets.json", "w"))
