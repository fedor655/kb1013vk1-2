"""cosim.py <netlist> [cycles=500] [iters=600] [snap=out.npz] [snapph=0,1,2,3,4,5]
Lockstep run: the behavioural SM5A (tools/sm5a_emu.py) gives the sequence of ROM fetch addresses; the netlist runs
the same cycles on the switch level (6 sub-phases, scheme BSP/ABSP/SP/ARP/A/A, ROM clocks as in romclock.py).
  PL register:   steps by itself; on a jump the new PL is forced into its storage nodes XC (sub-phases 4..6)
  PL register:   the mux nodes M are forced with XC (else the register's next state comes from the old value)
  page register: its load path is not resolved: XC forced every cycle (sub-phases 4..6)
Each cycle the byte on the 8 ROM data lines is compared with ROM[addr]; the netlist's own PL (when not forced) with
the address.  snap: the state of every net at the end of the sub-phases `snapph` (0-based) for every cycle, plus
the behavioural record per cycle, for the correlation analysis (corr.py)."""
import sys, os, json, collections, time
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools")); sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import swsim2, globs
from sm5a_emu import SM5A, rom_from_bits, lfsr_next

a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0])); T = nl["transistors"]
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
G = globs.ids(nl)
GROUPS = {"A": G["A"] + G.get("A2", []), "B": G["B"], "nB": G["b1"] + G["b2"], "R": G["R"], "P": G["P"], "S": G["S"]}
ROOT = [names[f"ROM_ROOT{g}"] for g in range(8)]
EVAL = names["ROM_EVAL"]
pp = [t for t in T if t["type"] == "p" and ROOT[1] in (t["s"], t["d"])]
CLK = collections.Counter(t["g"] for t in pp).most_common(1)[0][0]
DATA = sorted({(t["d"] if t["s"] in ROOT else t["s"]) for t in T if t["type"] == "p" and t["g"] == CLK
               and (t["s"] in ROOT or t["d"] in ROOT)})
def row_y(r): return 1549 + 62.57 * (r - 3)
def out_row(r):
    """(OUT, XC) of a right-column output row: the p ~8640 with an S/D on phiA; XC = its gate"""
    for t in T:
        if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - row_y(r)) < 6:
            o = [n for n in (t["s"], t["d"]) if n not in GROUPS["A"]]
            if len(o) == 1: return o[0], t["g"]
    raise SystemExit(f"row {r}: no output p")
PL = [out_row(23 + 3 * k) for k in range(6)]          # bit k: OUT = NOT bit, XC = bit
def mux_of(xc):
    """M: the far side of the phiA-gated p that loads XC"""
    for t in T:
        if t["type"] == "p" and t["g"] in GROUPS["A"] and xc in (t["s"], t["d"]) and 8560 <= t["x"] <= 8620:
            return t["d"] if t["s"] == xc else t["s"]
    return None
PLM = [mux_of(xc) for o, xc in PL]
print("PL (OUT, XC):", PL, " M:", PLM)
PG = [out_row(r) for r in (9, 12, 15, 18, 6)]          # page bit k: OUT = bit, XC = NOT bit
SCHEME = "BSP/ABSP/SP/ARP/A/A"
phases = []
for sp in SCHEME.split("/"):
    hi = {g: (g in sp) for g in ("A", "B", "R", "P", "S")}
    phases.append((hi, 0 if hi["B"] else 1))
PRE, EV, CHG = [1, 1, 1, 1, 0, 0], [0, 0, 0, 0, 0, 1], [0, 0, 0, 0, 1, 0]
FORCE = [0, 0, 0, 1, 1, 1]
iters = int(opt.get("iters", 600))
rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy"))

# behavioural run: one record per fetch (= one machine cycle)
recs = []
class Rec(SM5A):
    def rom_r(self, pc):
        recs.append(dict(addr=pc & 0x7ff))
        return super().rom_r(pc)
cpu = Rec(rom); cpu.reset()
N = int(opt.get("cycles", 500))
while len(recs) < N + 2:
    n0 = len(recs)
    before = dict(acc=cpu.acc, bl=cpu.bl, bm=cpu.bm, c=cpu.c, skip=int(cpu.skip), cb=cpu.cb, halt=int(cpu.halt))
    cpu.step()
    for r in recs[n0:]:
        r.update(before); r["op"] = cpu.op if cpu.op is not None else 0
    if cpu.halt and len(recs) == n0: break
recs = recs[:N]
for r in recs:
    a_ = r["addr"] if r["addr"] < 0x700 else 0x700 | (r["addr"] & 0x3f)
    r["byte"] = int(rom[a_])
print(f"{len(recs)} fetch cycles from the behavioural model")

c = swsim2.Chip(nl)
idx = c.idx
snapph = [int(v) for v in opt.get("snapph", "0,1,2,3,4,5").split(",")]
snaps = np.zeros((len(recs), len(snapph), len(c.net)), np.uint8) if opt.get("snap") else None
t0 = time.time(); ok = bad = plself = plforced = 0; prev_pl = None; first_bad = []
for i, r in enumerate(recs):
    addr = r["addr"] if r["addr"] < 0x700 else 0x700 | (r["addr"] & 0x3f)
    page, pl = addr >> 6, addr & 0x3f
    jump = prev_pl is None or lfsr_next(prev_pl) != pl
    for j, (hi, nb) in enumerate(phases):
        for g in ("A", "B", "R", "P", "S"):
            for n in GROUPS[g]: c.drive(n, 1 if hi[g] else 0)
        for n in GROUPS["nB"]: c.drive(n, nb)
        c.drive(CLK, PRE[j]); c.drive(EVAL, EV[j])
        for n in ROOT + DATA: c.drive(n, 1 if CHG[j] else None)
        for k, (o, xc) in enumerate(PG): c.drive(xc, (1 - ((page >> k) & 1)) if FORCE[j] else None)
        for k, (o, xc) in enumerate(PL): c.drive(xc, ((pl >> k) & 1) if (FORCE[j] and jump) else None)
        for k, m in enumerate(PLM):
            if m is not None: c.drive(m, ((pl >> k) & 1) if (FORCE[j] and jump) else None)
        c.settle(iters)
        if j == 3:                                   # the netlist's PL as its outputs show it (forced on jumps)
            own = [c.get(o) for o, xc in PL]
            ownpl = sum((1 - v) << k for k, v in enumerate(own)) if all(v in (0, 1) for v in own) else None
            if not jump: plself += ownpl == pl
            if "dbg" in opt and int(opt["dbg"].split(":")[0]) <= i <= int(opt["dbg"].split(":")[1]):
                print(f"  cycle {i} addr {addr:03X} PL want {pl:02X} netlist {ownpl if ownpl is None else format(ownpl, '02X')} {'JUMP' if jump else ''}")
        if snaps is not None and j in snapph: snaps[i, snapph.index(j)] = c.state()
    plforced += jump
    byte = [c.get(n) for n in ROOT]
    b = sum((v if v in (0, 1) else 0) << g for g, v in enumerate(byte))
    good = all(v in (0, 1) for v in byte) and b == rom[addr]
    ok += good; bad += not good
    if not good and len(first_bad) < 10: first_bad.append((i, hex(addr), f"{rom[addr]:02X}", byte))
    prev_pl = pl
print(f"time {time.time() - t0:.1f} s; cycles {len(recs)}: ROM byte ok {ok}, wrong {bad}; PL forced on {plforced} jumps, "
      f"own PL correct on {plself} of {len(recs) - plforced} sequential cycles")
for fb in first_bad: print("  wrong:", fb)
if snaps is not None:
    keys = sorted(recs[0])
    np.savez_compressed(opt["snap"], snaps=snaps, nets=c.net, snapph=np.array(snapph),
                        rec=np.array([[r[k] for k in keys] for r in recs], np.int32), reckeys=np.array(keys))
    print("snapshots ->", opt["snap"], snaps.shape)
