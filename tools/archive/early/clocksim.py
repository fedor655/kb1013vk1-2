"""clocksim.py <netlist.json> <scheme> [cycles=40] [watch=NET,..] [hold=NET:V,..] [show=1] [init=V..] [sample=K]
Drive the clock nets from a phase table and watch the PC (PL) output lines.

Clock groups are resolved by anchor transistors (globs.py): A = phiA (+ the bus after D730), B = phiB,
nB = b1 + b2 (inverse of phiB in the C2MOS stages), R = 862 (stage-input reset), S = 318 (stage-input load pass),
P = PRE.  A scheme is a list of sub-phases separated by '/', each a string of the HIGH group letters (all other
groups LOW; nB follows NOT B unless 'n' (force low) or 'N' (force high) is given).
Example: "ARSP/A/ASPB/SP".
watch: default = the outputs of the six PL bits (C rows 23, 26, 29, 32, 35, 38 of the right column), found by
position.  The bits are sampled at the end of sub-phase `sample` (default: the last one with A high).
At the end the sampled sequence is tested against the SM5A PL LFSR (both bit orders, both polarities)."""
import sys, os, json
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import swsim2, globs

a = sys.argv[1:]
nl = json.load(open(a[0]))
scheme = a[1]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
cycles = int(opt.get("cycles", 40))
G = globs.ids(nl)
GROUPS = {"A": G["A"] + G.get("A2", []), "B": G["B"], "nB": G["b1"] + G["b2"], "R": G["R"], "P": G["P"], "S": G["S"]}
T = nl["transistors"]
def out_of_row(y):
    """output net of a right-column C row: the p ~8640 at that row with an S/D on phiA"""
    for t in T:
        if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - y) < 6:
            o = [n for n in (t["s"], t["d"]) if n not in GROUPS["A"]]
            if len(o) == 1: return o[0]
    return None
if "watch" in opt: PC = [int(x) for x in opt["watch"].split(",")]
else: PC = [out_of_row(1549 + 62.57 * (20 + 3 * k)) for k in range(6)]    # rows 23, 26, .., 38
print("watch", PC, "groups", GROUPS)
c = swsim2.Chip(nl)
for kv in filter(None, opt.get("hold", "").split(",")):
    n, v = kv.split(":"); c.drive(int(n), int(v))
phases = []
for sp in scheme.split("/"):
    hi = {g: (g in sp) for g in ("A", "B", "R", "P", "S")}
    nb = 0 if "n" in sp else (1 if "N" in sp else (0 if hi["B"] else 1))
    phases.append((hi, nb))
samp = int(opt["sample"]) if "sample" in opt else max(i for i, (hi, nb) in enumerate(phases) if hi["A"])

def apply(hi, nb):
    for g in ("A", "B", "R", "P", "S"):
        for n in GROUPS[g]: c.drive(n, 1 if hi[g] else 0)
    for n in GROUPS["nB"]: c.drive(n, nb)

seq = []; hist = []
for cyc in range(cycles):
    row = []
    for i, (hi, nb) in enumerate(phases):
        apply(hi, nb)
        ok = c.settle(20000)
        bits = "".join(str(c.get(n)) if c.get(n) is not None else "?" for n in PC)
        row.append((bits, ok))
        if i == samp: seq.append(bits)
    hist.append(row)
    if opt.get("show", "1") == "1":
        print(f"{cyc:3d} " + "  ".join(f"{b}{'' if ok else '!'}" for b, ok in row))
json.dump([[b for b, ok in r] for r in hist], open(opt.get("out", "clocksim_last.json"), "w"))

def lfsr_next(pl): return (0 if ((pl >> 1 ^ pl) & 1) else 0x20) | (pl >> 1 & 0x1f)
vals = [s for s in seq if "?" not in s]
best = None
for rev in (False, True):
    for inv in (False, True):
        v = []
        for s in vals:
            b = s[::-1] if rev else s                 # string index 0 = bit 0 unless reversed
            x = sum((int(ch) ^ inv) << i for i, ch in enumerate(b))
            v.append(x)
        hits = sum(1 for p, q in zip(v, v[1:]) if lfsr_next(p) == q)
        cand = (hits, len(v) - 1, rev, inv, [f"{x:02X}" for x in v[:16]])
        if best is None or cand[0] > best[0]: best = cand
print(f"LFSR steps matched {best[0]}/{best[1]} (bit order reversed={best[2]}, inverted={best[3]}): {' '.join(best[4])}")
