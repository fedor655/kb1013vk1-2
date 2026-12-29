"""seldrv.py <netlist>: drivers of the ROM tree select lines ROM_L*t/c and of 1150-like clocks"""
import sys, json, collections
nl = json.load(open(sys.argv[1]))
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
T = nl["transistors"]
sd = collections.defaultdict(list); gt = collections.defaultdict(list)
for t in T:
    sd[t["s"]].append(t); sd[t["d"]].append(t); gt[t["g"]].append(t)
nm = {int(k): v.get("name") for k, v in nl["nets"].items()}
def lab(n): return f"{n}({nm.get(n)})" if nm.get(n) else str(n)
for k in range(1, 6):
    for s in "tc":
        n = names.get(f"ROM_L{k}{s}")
        g = gt[n]; d = [t for t in sd[n] if t.get("src") not in ("ROM", "ROMT")]
        xs = [t["x"] for t in g]
        print(f"ROM_L{k}{s} = {n}: {len(g)} gates (x {min(xs):.0f}..{max(xs):.0f}), S/D:", 
              [(t["type"], round(t["x"]), round(t["y"]), "g", lab(t["g"]), "o", lab(t["d"] if t["s"] == n else t["s"])) for t in d][:8])
