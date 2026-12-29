"""edge29.py netlist_t114n_prom.json out.json : what the article of 1987 helped to find (build t114o)
The article (S. Morozov and others, "Microprocessor Means and Systems", 1987, No 5) says that each of the four key inputs has a resistor to the minus inside the chip; the netlist had none.
They are four long n keys under one metal plate at (8910...8978, 2424): the reader had taken two of the windows for contacts and two for capacitors.
Looking through all 537 "contacts that join nothing" after that gave three more load capacitors and nothing else. """
import json, sys, math
nl = json.load(open(sys.argv[1], encoding="utf8")); T, C, NETS = nl["transistors"], nl["caps"], nl["nets"]; VDD, VSS, VDD2 = 95, 90, 94; assert nl["stats"]["build"] == "t114n"
K = {p["name"]: p["net"] for p in nl["pads"]}; tid = max(t["id"] for t in T) + 1; n0 = len(T)
used = {t[k] for t in T for k in "gsd"}; assert all(any(t["g"] == K[k] for t in T) for k in ("K1", "K2", "K3", "K4"))
# the two false capacitors
bad = [c for c in C if math.hypot(c["x"] - 8955, c["y"] - 2424.5) < 3 or math.hypot(c["x"] - 8978, c["y"] - 2424) < 3]; assert len(bad) == 2 and all(c["g"] == VDD for c in bad); C[:] = [c for c in C if c not in bad]
for x, k in ((8909.5, "K4"), (8932.5, "K3"), (8955, "K2"), (8978, "K1")):
    T.append(dict(id=tid, x=x, y=2424, type="n", orient="v", g=VDD, s=VSS, d=K[k], tile="edge", win=[6, 38, 228], wl=[6, 38], note=f"always open: pull-down of the key input {k}")); tid += 1
def grow(n, a): v = NETS.setdefault(str(n), dict(name=None, port=False)); v["cap"] = round(v.get("cap", 0) + a, 1)
for x, y, w, h, g, to, load, why in ((1870.5, 4286.5, 51, 6, VDD2, 1072, 1072, "load capacitor of a display line: metal of VDD over the end of its p+ strip"), (1880.5, 4332, 31, 6, VDD2, 1072, 1072, "load capacitor of a display line: metal of VDD over the end of its p+ strip"), (2494, 4059.5, 38, 5, 1852, VDD, 1852, "load of a display line: metal and p+ strip of the same wire in a well of their own")):
    assert load in used; C.append(dict(x=x, y=y, type="p", g=g, to=to, win=[w, h, w * h], note=why)); grow(load, w * h * 1.3)
# the two long p+ strips between the p and the n half of the logic are one piece of silicon each and end on VSS; the reader had cut them at every window
fixed = 0
for c in C:
    if c["to"] in used: continue
    if abs(c["x"] - 8686.5) < 6 and 1300 < c["y"] < 4330 or abs(c["x"] - 8527.5) < 3 and 5580 < c["y"] < 6150 or abs(c["x"] - 8665.5) < 2 and abs(c["y"] - 5200.5) < 2: c["to"] = VSS; fixed += 1
nl["stats"] = dict(transistors=len(T), n=sum(t["type"] == "n" for t in T), p=sum(t["type"] == "p" for t in T), caps=len(C), build="t114o"); json.dump(nl, open(sys.argv[2], "w", encoding="utf8"))
print("transistors", len(T), "added", len(T) - n0, "caps", len(C), "caps now known to stand on VSS", fixed, "still on a piece without a name", sum(c["to"] is None or c["to"] not in used for c in C))
