"""clkprof.py <netlist> : profile of the clock-like nets (anchor-resolved + by id list) and the biggest undriven gate nets"""
import sys, json, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools/dbg")
import globs
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
G = globs.ids(nl)
gat = collections.defaultdict(list); sd = collections.defaultdict(list)
for t in T:
    gat[t["g"]].append(t)
    sd[t["s"]].append(t); sd[t["d"]].append(t)
VDD = set(G.get("V", [])); VSS = set(G.get("G", []))
def prof(n):
    g = gat.get(n, []); s = sd.get(n, [])
    xs = [t["x"] for t in g + s]; ys = [t["y"] for t in g + s]
    np_ = sum(t["type"] == "p" for t in g); nn = len(g) - np_
    # drivers: transistors with S/D on n whose other S/D is a rail
    dr = []
    for t in s:
        o = t["d"] if t["s"] == n else t["s"]
        if o in VDD or o in VSS: dr.append(f"{t['type']}({t['x']:.0f},{t['y']:.0f})g{t['g']}{'V' if o in VDD else 'G'}")
    bb = f"x {min(xs):.0f}..{max(xs):.0f} y {min(ys):.0f}..{max(ys):.0f}" if xs else "-"
    return f"net {n}: gates {len(g)} ({nn} n, {np_} p), S/D {len(s)}, {bb}; rail drivers {len(dr)}: {' '.join(dr[:6])}"
for k, v in G.items():
    if k in ("V", "G"): continue
    for n in v: print(k, prof(n))
for n in [int(x) for x in sys.argv[2:]]: print("#", prof(n))
