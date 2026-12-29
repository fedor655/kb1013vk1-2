"""romclock.py <netlist> [page=15] [cycles=70] [scheme=BSP/ABSP/SP/ARP/A] [pre=111..] [ev=..] [chg=..]
Clocked instruction fetch on the whole chip: the PL register steps by itself (clock groups from globs.py as in
clocksim.py), the page register outputs (= select lines ROM_L<k>t) are driven with a fixed page, and the ROM
clocks run per sub-phase:
  pre (1150: PRE_WL = decoder EN = root pass, 1 = precharge)  default 1,1,1,0,0
  ev  (ROM_EVAL)                                             default 0,0,0,0,1
  chg (roots and data lines driven high: their real precharge is not resolved) default 0,0,0,1,0
At the end of each cycle: PL = NOT OUT (rows 23..38) and the byte on the 8 roots, compared with ROM[page, PL]."""
import sys, os, json, collections
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools")); sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import swsim2, globs
from sm5a_emu import rom_from_bits, lfsr_next

a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0])); T = nl["transistors"]
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
G = globs.ids(nl)
GROUPS = {"A": G["A"] + G.get("A2", []), "B": G["B"], "nB": G["b1"] + G["b2"], "R": G["R"], "P": G["P"], "S": G["S"]}
SELT = [names[f"ROM_L{k}t"] for k in range(1, 6)]
ROOT = [names[f"ROM_ROOT{g}"] for g in range(8)]
EVAL = names["ROM_EVAL"]
pp = [t for t in T if t["type"] == "p" and ROOT[1] in (t["s"], t["d"])]
CLK = collections.Counter(t["g"] for t in pp).most_common(1)[0][0]
DATA = sorted({(t["d"] if t["s"] in ROOT else t["s"]) for t in T if t["type"] == "p" and t["g"] == CLK
               and (t["s"] in ROOT or t["d"] in ROOT)})
def out_of_row(y):
    for t in T:
        if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - y) < 6:
            o = [n for n in (t["s"], t["d"]) if n not in GROUPS["A"]]
            if len(o) == 1: return o[0]
    return None
PLOUT = [out_of_row(1549 + 62.57 * (20 + 3 * k)) for k in range(6)]
scheme = opt.get("scheme", "BSP/ABSP/SP/ARP/A")
phases = []
for sp in scheme.split("/"):
    hi = {g: (g in sp) for g in ("A", "B", "R", "P", "S")}
    nb = 0 if "n" in sp else (1 if "N" in sp else (0 if hi["B"] else 1))
    phases.append((hi, nb))
nph = len(phases)
def seq(key, dflt): return [int(v) for v in opt.get(key, dflt).split(",")]
PRE, EV, CHG = seq("pre", "1,1,1,0,0"), seq("ev", "0,0,0,0,1"), seq("chg", "0,0,0,1,0")
page = int(opt.get("page", 15))
print("1150", CLK, "EVAL", EVAL, "data", DATA, "PL OUT", PLOUT, "page", page)
rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy"))
c = swsim2.Chip(nl)
for kv in filter(None, opt.get("hold", "").split(",")):
    n_, v_ = kv.split(":"); c.drive(int(n_), int(v_))
import time; t0 = time.time()
for k in range(5): c.drive(SELT[k], (page >> k) & 1)
ok_n = bad_n = 0; prev = None; steps_ok = 0; rows = []
for cyc in range(int(opt.get("cycles", 70))):
    for i, (hi, nb) in enumerate(phases):
        for g in ("A", "B", "R", "P", "S"):
            for n in GROUPS[g]: c.drive(n, 1 if hi[g] else 0)
        for n in GROUPS["nB"]: c.drive(n, nb)
        c.drive(CLK, PRE[i]); c.drive(EVAL, EV[i])
        for n in ROOT + DATA: c.drive(n, 1 if CHG[i] else None)
        c.settle(int(opt.get("iters", 20000)))
    outs = [c.get(n) for n in PLOUT]
    byte = [c.get(n) for n in ROOT]
    if None in outs or any(v not in (0, 1) for v in outs + byte):
        rows.append((cyc, outs, byte)); continue
    pl = sum((1 - v) << k for k, v in enumerate(outs))
    b = sum(v << g for g, v in enumerate(byte))
    want = rom[page * 64 + pl]
    ok = b == want; ok_n += ok; bad_n += not ok
    if prev is not None and lfsr_next(prev) == pl: steps_ok += 1
    prev = pl
    if not ok or cyc < 8: print(f"cycle {cyc:3d} PL {pl:02X} rom {want:02X} read {b:02X} {'ok' if ok else 'WRONG'}")
for r in rows[:10]: print("undefined:", r)
print(f"time {time.time() - t0:.1f} s; fetches: {ok_n} ok, {bad_n} wrong, {len(rows)} undefined; PL steps following the LFSR: {steps_ok}")
