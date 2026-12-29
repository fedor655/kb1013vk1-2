"""pads.py nl : the segment outputs: big p key, its n key with the same gate, is the output common, supplies, what drives the gate"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; f = lambda n: nm.get(n, str(n)); gc = collections.Counter(t["g"] for t in T); by = collections.defaultdict(list)
for t in T: by[t["s"]].append(t); by[t["d"]].append(t)
n_ok = 0
for t in sorted((t for t in T if t["type"] == "p" and t.get("wl") and 130 <= t["wl"][0] <= 160 and nm.get(t["g"]) != "VSS" and t.get("tile") not in ("ROM", "ROMT", "RAM")), key=lambda t: (t["x"] < 1500, t["y"] if t["x"] < 1500 else t["x"])):
    g = t["g"]; n = [u for u in T if u["type"] == "n" and u["g"] == g]; so = {f(t["s"]), f(t["d"])}; out = [x for x in (t["s"], t["d"]) if nm.get(x) != "VDD"]
    ns = [({f(u["s"]), f(u["d"])}, (u["x"], u["y"])) for u in n]; com = [u for u in n if out and out[0] in (u["s"], u["d"]) and "VSS" in (f(u["s"]), f(u["d"]))]; drv = [(u["type"], u["x"], u["y"], f(u["g"])) for u in by[g]]
    ok = "VDD" in so and len(out) == 1 and com and drv; n_ok += bool(ok); print("OK " if ok else "BAD", f"p({t['x']},{t['y']}) g {g} sides {sorted(so)} n {ns} drivers {drv[:3]}")
print("good outputs:", n_ok)
