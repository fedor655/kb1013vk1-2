"""dectest.py <netlist> [inv=0] : switch-level test of the ROM row decoder (right of the array).

Decoder (ram45): every word line has a p+ row stripe; between the stripes of rows 2k and 2k+1 five p keys in
parallel (gates: one line of each of the bits 5..1, 'left' line = keys of the pairs with that bit 0), at the
right end of each stripe the bit-0 key (row 2k: x ~ 7023, row 2k+1: x ~ 7046) to the common bus, which the wide
p keys (x ~ 7072, gate EN) connect to the decoder supply.  Word lines are precharged low by the n keys at the left
edge of the array (gate PRE_WL).  Evaluate: every row whose pair or bit-0 path conducts goes high; the selected
row stays low (n-channel NAND array: its keys off).
Lines are found by the x of the keys: bit columns A..E (x ~ 6796/6818, 6841/6863, 6886/6908, 6932/6954, 6978/6998)
and F (7023 / 7046).  Assumed: E = bit 1 .. A = bit 5, F = bit 0; left line = NOT bit, right line = bit.
inv=1: the complement lines are driven by the extracted inverters under the decoder (only the true lines driven)."""
import sys, os, json, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import swsim2

a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0]))
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
WL = [names[f"ROM_WL{r}"] for r in range(63)]
wls = set(WL)
T = nl["transistors"]
COLS = {"A0": 6796, "A1": 6818, "B0": 6841, "B1": 6863, "C0": 6886, "C1": 6908, "D0": 6932, "D1": 6954,
        "E0": 6978, "E1": 6998, "F0": 7023, "F1": 7046}
BIT = {"A": 5, "B": 4, "C": 3, "D": 2, "E": 1, "F": 0}
dec = [t for t in T if t["type"] == "p" and 6780 <= t["x"] <= 7060 and 5030 <= t["y"] <= 6500 and t["g"] not in wls]
lines = collections.defaultdict(collections.Counter)
for t in dec:
    col = min(COLS, key=lambda k: abs(COLS[k] - t["x"]))
    if abs(COLS[col] - t["x"]) <= 8: lines[col][t["g"]] += 1
for k in sorted(lines): print(k, dict(lines[k]))
en = collections.Counter(t["g"] for t in T if t["type"] == "p" and 7060 <= t["x"] <= 7080 and 5030 <= t["y"] <= 6500)
pre = collections.Counter(t["g"] for t in T if 2440 <= t["x"] <= 2470 and (t["s"] in wls or t["d"] in wls))
print("EN gates", dict(en), " PRE_WL gates", dict(pre))
EN = en.most_common(1)[0][0]; PRE = pre.most_common(1)[0][0]
keep = {t["id"] for t in dec} | {t["id"] for t in T if t["g"] in (EN, PRE)}
inv = opt.get("inv", "0") == "1"
if inv:
    trues = {g for k, c_ in lines.items() if k.endswith("0") for g in c_}
    keep |= {t["id"] for t in T if t["g"] in trues and 6700 <= t["x"] <= 7100 and t["y"] > 6490}
sub = dict(nl, transistors=[t for t in T if t["id"] in keep])
VDDS = [int(k) for k, v in nl["nets"].items() if v.get("name") == "VDD"]
VSSS = [int(k) for k, v in nl["nets"].items() if v.get("name") == "VSS"]
c = swsim2.Chip(sub, vdd=VDDS, gnd=VSSS)
print(f"model: {len(sub['transistors'])} transistors")
ok = 0; bad = []
for pl in range(63):
    for col, cnt in lines.items():
        b = (pl >> BIT[col[0]]) & 1
        v = (1 - b) if col.endswith("0") else b
        if inv and col.endswith("1"): continue
        for g in cnt: c.drive(g, v)
    c.drive(PRE, 1); c.drive(EN, 1); c.settle(50000)
    c.drive(PRE, 0); c.settle(50000)
    c.drive(EN, 0); c.settle(50000)
    vals = [c.get(n) for n in WL]
    low = [r for r, v in enumerate(vals) if v == 0]; xs = [r for r, v in enumerate(vals) if v not in (0, 1)]
    if low == [pl] and not xs: ok += 1
    else: bad.append((pl, low[:6], xs[:6]))
print(f"PL values decoded correctly: {ok}/63")
for b in bad[:12]: print("  PL", b[0], "low rows", b[1], "X rows", b[2])
