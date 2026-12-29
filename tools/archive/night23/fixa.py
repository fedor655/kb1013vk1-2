"""fixa.py in.json out.json : the clock findings of 23 Dec applied to a saved netlist (nets are found by anchor devices):
1. line 876 = line B; the inverter of 847 drives the display strobe instead;  2. "phi A" = VDD (column x~8600, crossunder block 8640..8720,4435..4565);
3. the windows of the column x 8585..8606 are capacitors over a continuous p+ strip: device removed, both sides joined;
4. the far part of the old line A (gates in the IR cells, x 2451, the pads) is the TEST mode line = 0 in normal operation."""
import sys, json
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
name = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
def at(x, y, ty=None, r=3):
    c = [t for t in T if (ty is None or t["type"] == ty) and abs(t["x"] - x) <= r and abs(t["y"] - y) <= r]
    if not c: raise SystemExit(f"no device at {x},{y}")
    return min(c, key=lambda t: (t["x"] - x) ** 2 + (t["y"] - y) ** 2)
VSS = at(8142, 1121, "n"); VSS = [n for n in (VSS["s"], VSS["d"]) if name.get(n) == "VSS"][0]
A = at(8597.5, 2653.5, "p")["g"]; B = at(8771, 2671, "n")["g"]; G = at(2801, 3223.5, "n")["g"]; vdd = [n for n in (at(8632, 5011, "p")["s"], at(8632, 5011, "p")["d"]) if name.get(n) == "VDD"][0]
strobe = [t for t in T if 1500 < t["x"] < 1800 and t["g"] is not None]; dn = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
par = {}
def f(n):
    while n in par: n = par[n]
    return n
def join(a, b):
    a, b = f(a), f(b)
    if a == b: return
    if name.get(b): a, b = b, a                       # keep the named net
    if name.get(a) and name.get(b) and name[a] != name[b]: print("!! rail short", a, b); return
    par[b] = a
# 1
dev = [t for t in T if G in (t["s"], t["d"])]; print("devices moved to the display strobe:", [(t["type"], t["x"], t["y"]) for t in dev])
D107 = at(*DISP)["g"] if (DISP := globals().get("DISP")) else None
st = [t for t in T if t["g"] is not None and abs(t["y"] - 1150) < 30 and 2400 < t["x"] < 7700]; import collections
c = collections.Counter(t["g"] for t in st); D107 = c.most_common(1)[0][0]; print("display strobe net", D107, "gates", sum(t["g"] == D107 for t in T))
for t in dev:
    for k in "sd":
        if t[k] == G: t[k] = D107
for t in T:
    if t["g"] == G: t["g"] = B
# 4
test = [t for t in T if t["g"] == A and t["x"] < 8000]; print("gates on the TEST line:", len(test))
pad = at(2502.5, 6890.5, "n")["g"]; n911 = at(8868, 1060.5, "n")["g"]
for t in test: t["g"] = VSS
for t in T:
    if t["g"] in (pad, n911): t["g"] = VSS
    for k in "sd":
        if t[k] == pad: t[k] = vdd
# row 4: the input strip is not tied to the column; its output X is not tied to the output of row 5
i4 = at(8752.5, 1592, "n"); IN4 = [n for n in (i4["s"], i4["d"]) if name.get(n) != "VSS"][0]
for x, y, ty in ((8644.5, 1611, "p"), (8734.5, 1616.5, "n")): at(x, y, ty)["g"] = IN4
t = at(8486, 1596.5, "p")
for k in "sd":
    if t[k] == A: t[k] = IN4
X45 = at(8690.5, 1620, "p")["g"]; X5 = max(int(k) for k in nl["nets"]) + 1; nl["nets"][str(X5)] = {}
for t in T:
    if t["y"] > 1644 and t["y"] < 1690:
        for k in "gsd":
            if t[k] == X45: t[k] = X5
# 3
col = [t for t in T if t["g"] == A and t["type"] == "p" and 8585 <= t["x"] <= 8606]; print("column windows:", len(col))
drop = {id(t) for t in col}
for t in T:
    if t["type"] == "p" and abs(t["y"] - 4497) < 3 and (abs(t["x"] - 8667) < 3 or abs(t["x"] - 8691) < 3): drop.add(id(t)); print("crossunder device removed", t["x"], t["y"])
for t in col:
    print("   ", t["x"], t["y"], t["s"], t["d"]); join(t["s"], t["d"])
# 2
par[A] = vdd
T = [t for t in T if id(t) not in drop]
for t in T:
    for k in "gsd":
        if t[k] is not None: t[k] = f(t[k])
nl["transistors"] = T; json.dump(nl, open(sys.argv[2], "w")); print(len(T), "transistors; B", B, "VDD", vdd, "VSS", VSS, "gates on VDD:", [(t["type"], t["x"], t["y"], t["s"], t["d"]) for t in T if t["g"] == vdd and 8000 < t["x"] < 8900 and t["y"] < 4600])
