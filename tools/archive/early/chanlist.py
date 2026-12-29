"""chanlist.py <netlist> [names=S,R,A,B]: chan.py devices (tile ends with ':chan'), counted by gate net; detail for the named clock lines."""
import sys, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
opt = dict(x.split("=", 1) for x in sys.argv[2:] if "=" in x)
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import os; sys.path.append(os.path.dirname(os.path.abspath(__file__))); import globs
G = globs.ids(nl)
nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
lab = {}
for k, v in G.items():
    for n in (v if isinstance(v, list) else [v]): lab.setdefault(n, k)
ch = [t for t in T if str(t.get("tile", "")).endswith(":chan")]
print("chan devices:", len(ch), "of", len(T))
cnt = collections.Counter(t["g"] for t in ch)
print("top gates:", [(lab.get(g, nm.get(g, g)), n) for g, n in cnt.most_common(15)])
want = opt.get("names", "S,R,A,B,b1").split(",")
for t in sorted(ch, key=lambda t: (t["y"], t["x"])):
    gl = lab.get(t["g"]) or nm.get(t["g"])
    if gl in want:
        print(f"{t['type']} #{t['id']} ({t['x']},{t['y']}) G {gl}  S {nm.get(t['s'], t['s'])}  D {nm.get(t['d'], t['d'])}")
