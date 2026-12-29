"""oscloop.py <netlist.json> [vdd=N,..] [gnd=N,..] [drive=NET:V,...] [rounds=2000] (rails default: nets named VDD / VSS) : power the chip up in swsim2, let it run
2000 rounds and list the nets that keep toggling, grouped into feedback loops (strongly connected components
of the graph 'u gates a transistor whose channel touches v'). For each loop prints its nets with all
transistors (id, type, position, g/s/d) so the broken spot can be looked up on the photos."""
import sys, json, collections
import numpy as np
import networkx as nx
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import swsim2
a = sys.argv[1:]
nl = json.load(open(a[0]))
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
vdd = [int(v) for v in opt["vdd"].split(",")] if "vdd" in opt else None
gnd = [int(v) for v in opt["gnd"].split(",")] if "gnd" in opt else None
c = swsim2.Chip(nl, vdd=vdd, gnd=gnd)
for kv in filter(None, opt.get("drive", "").split(",")):
    n, v = kv.split(":"); c.drive(int(n), int(v))
c.settle(5000)
c.reset_toggles(); c.conflict_log()
ok = c.settle(int(opt.get("rounds", 2000)))
tg = c.toggles().astype(np.int64)
hot = {int(c.net[i]) for i in np.nonzero(tg > 10)[0]}
print("stable" if ok else "NOT stable", "| toggling nets:", len(hot), "| fights logged:", len(c.conflict_log()))
T = c.T
G = nx.DiGraph()
for t in T:
    if t["g"] in hot:
        for k in ("s", "d"):
            if t[k] in hot: G.add_edge(t["g"], t[k])
    if t["s"] in hot and t["d"] in hot:      # channel coupling, both ways
        G.add_edge(t["s"], t["d"]); G.add_edge(t["d"], t["s"])
sccs = sorted(nx.strongly_connected_components(G), key=len, reverse=True)
byn = collections.defaultdict(list)
for t in T:
    for k in ("g", "s", "d"):
        byn[t[k]].append(t)
seen = set()
for comp in sccs:
    if len(comp) < 2: continue
    xs = [t["x"] for n in comp for t in byn[n]]; ys = [t["y"] for n in comp for t in byn[n]]
    print(f"\n== loop of {len(comp)} nets, area x {min(xs):.0f}..{max(xs):.0f} y {min(ys):.0f}..{max(ys):.0f}: {sorted(comp)}")
    for n in sorted(comp):
        ts = byn[n]
        ng = collections.Counter(t["type"] for t in ts if t["g"] == n)
        print(f"  net {n}: gates {dict(ng)} toggles {tg[c.idx[n]]}")
        for t in ts:
            if t["id"] in seen: continue
            seen.add(t["id"])
            print(f"     T{t['id']} {t['type']} ({t['x']:.0f},{t['y']:.0f}) g {t['g']} s {t['s']} d {t['d']} {t['tile']}")
rest = hot - set().union(*[s for s in sccs if len(s) > 1]) if sccs else hot
print("\ntoggling outside loops:", sorted(rest))
