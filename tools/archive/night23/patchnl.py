"""patchnl.py in.json out.json : ties the external inputs of the chip to a level (TEST 0, K1-K4 0, the three pads on the left and the one on the right as given: L1= L2= L3= R1= 0|1|- )"""
import sys, json, math
a = dict(x.split("=") for x in sys.argv[3:]); nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; VDD = 95 if nm.get(95) == "VDD" else next(k for k, v in nm.items() if v == "VDD"); VSS = 100 if nm.get(100) == "VSS" else next(k for k, v in nm.items() if v == "VSS")
def gate(x, y): t = min(T, key=lambda t: math.hypot(t["x"] - x, t["y"] - y)); assert math.hypot(t["x"] - x, t["y"] - y) < 3, (x, y); return t["g"]
P = dict(TEST=((8868, 1060.5), "0"), K4=((8986.5, 2678.5), "0"), K3=((8986.5, 2793), "0"), K2=((9020.5, 2937), "0"), K1=((9031.5, 3005.5), "0"), L1=((1403, 4900.5), "-"), L2=((1401, 5664), "-"), L3=((1397.5, 6427.5), "-"), R1=((9132, 5417), "-")); m = {}
for k, (p, v) in P.items():
    v = a.get(k, v); n = gate(*p); print(k, "net", n, "gates", sum(t["g"] == n for t in T), "named", nm.get(n), "->", v)
    if v in "01" and n not in nm: m[n] = VDD if v == "1" else VSS
for t in T:
    for q in "gsd": t[q] = m.get(t[q], t[q])
json.dump(nl, open(sys.argv[2], "w")); print("tied", len(m))
