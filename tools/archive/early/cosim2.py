"""cosim2.py <netlist> [cycles=500] [iters=600] [snap=out.npz] [snapph=0,1,2,3,4,5] [rom=A|B] [ir=1] [top=000001]
   [c929=111111|none] [bvdd=1] [dcap=20] [irdbg=a:b] [forcepl=1] [chaincap=0.05] [drvtop=0] [addr=rand:1|byteuni:1]
   [capg=0.25] [drvat=x/y/type/term/V,...] (net capacitance = max(1, capg * gates on the net): long gate lines keep their charge)
  (TOP is the netlist's own inverter of L3437 since ram59; drvtop=1 drives it too)
rom=B: the ROM read as the IR cells need it: no precharge of roots / data lines from outside, ROM_EVAL (= row 63) held
  at 0, so the chain bottoms stay at VDD and a conducting chain pulls root and data line up: data = NOT bit.
ir=1: the instruction-register template cells (irtpl.py): TOP driven by the pattern `top` (per sub-phase),
  L3437 = NOT TOP, the pull-up line B of every cell at 1 (bvdd=1), the line 929 by the pattern `c929`; data lines get
  capacitance `dcap`.  Checked after the last sub-phase: OUT = bit and X = NOT bit of the byte fetched in the cycle.
Lockstep run: the behavioural SM5A (tools/sm5a_emu.py) gives the sequence of ROM fetch addresses; the netlist runs
the same cycles on the switch level (6 sub-phases, scheme BSP/ABSP/SP/ARP/A/A, ROM clocks as in romclock.py).
  PL register:   steps by itself; on a jump the new PL is forced into its storage nodes XC (sub-phases 4..6)
  PL register:   the mux nodes M are forced with XC (else the register's next state comes from the old value)
  page register: its load path is not resolved: XC forced every cycle (sub-phases 4..6)
Each cycle the byte on the 8 ROM data lines is compared with ROM[addr]; the netlist's own PL (when not forced) with
the address.  snap: the state of every net at the end of the sub-phases `snapph` (0-based) for every cycle, plus
the behavioural record per cycle, for the correlation analysis (corr.py).
drvat: nets held at a fixed value in every sub-phase, each named by a transistor terminal (term g/s/d of the device
  of that type nearest to x,y), e.g. drvat=7926/5418.5/n/d/0 holds the decoder flag row r1 at 0."""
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
ROMB = opt.get("rom", "A") == "B"
IRON = opt.get("ir", "0") == "1"
IRC = [(2793, 3357.5, 1), (3271, 3359.5, 1), (3817, 3362.5, 1), (4454, 3364.5, 1), (4909, 3366.5, 1), (5496, 3369, -1), (5951, 3371, -1), (6957, 3375.5, 1)]
def irdev(b, dx, dy):
    xd, yd, m = IRC[b]; X, Y = round(xd + m * dx, 1), round(yd + dy, 1)
    c = [t for t in T if t.get("tile") == "IRT" and abs(t["x"] - X) < 0.2 and abs(t["y"] - Y) < 0.2]
    return c[0] if c else None
IR = []
if IRON:
    for b in range(8):
        p1, p2, u1, u2, t1, t5 = (irdev(b, 0, 0), irdev(b, 0, 23), irdev(b, -30.5, 2), irdev(b, -17.5, 73), irdev(b, -36, -180), irdev(b, 8, -134))
        IR.append(dict(DATA=p1["g"], OUT=p1["s"], X=u1["s"], B=p2["d"], STB=p2["g"], L=u2["g"], TOP=t1["g"], C929=t5["g"]))
    TOPN = sorted({r["TOP"] for r in IR}); LN = sorted({r["L"] for r in IR}); BN = sorted({r["B"] for r in IR}); C929N = sorted({r["C929"] for r in IR})
    print("IR: TOP", TOPN, "L3437", LN, "B", BN, "929", C929N)
TOPPH = [int(ch) for ch in opt.get("top", "000001")]
C929PH = None if opt.get("c929") == "none" else [int(ch) for ch in opt.get("c929", "111111")]   # none: the chip drives it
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
if "addr" in opt:        # addr=rand[:seed] (uniform over the ROM) / byteuni[:seed] (uniform over the byte values)
    mode, _, seed = opt["addr"].partition(":")
    rng = np.random.default_rng(int(seed or 1))
    alladdr = [ad for ad in range(0x740) if (ad & 0x3f) != 0x3f]
    byval = collections.defaultdict(list)
    for ad in alladdr: byval[int(rom[ad])].append(ad)
    vals = sorted(byval)
    for r in recs:
        if mode == "byteuni":
            v = vals[rng.integers(len(vals))]; r["addr"] = byval[v][rng.integers(len(byval[v]))]
        else:
            r["addr"] = alladdr[rng.integers(len(alladdr))]
    print(f"fetch addresses replaced by random ones ({mode}, seed {seed or 1}, {len(vals)} byte values in the ROM)")
for r in recs:
    a_ = r["addr"] if r["addr"] < 0x700 else 0x700 | (r["addr"] & 0x3f)
    r["byte"] = int(rom[a_])
print(f"{len(recs)} fetch cycles from the behavioural model")

cap = {}
if float(opt.get("capg", 0)) > 0:      # capg=k: a net's capacitance grows with its gate load, max(1, k * gates)
    kg = float(opt["capg"]); ng = collections.Counter(t["g"] for t in T)
    for n, k_ in ng.items():
        if kg * k_ > 1: cap[n] = kg * k_
if ROMB or IRON:
    for n in DATA: cap[n] = float(opt.get("dcap", 20))
    # internal nodes of the ROM chains (S/D of ROM keys only, not roots / bottoms): tiny diffusion islands
    rootset = set(ROOT) | {int(k) for k, v in nl["nets"].items() if (v.get("name") or "").startswith("ROM_BOT")}
    romsd = collections.Counter(); othsd = collections.Counter()
    for t in T:
        for k in ("s", "d"):
            (romsd if str(t.get("tile", "")).startswith("ROM") else othsd)[t[k]] += 1
    for n in romsd:
        if n not in rootset and not othsd[n]: cap[n] = float(opt.get("chaincap", 0.05))
c = swsim2.Chip(nl, cap=cap)
idx = c.idx
DRVAT = []
for spec in filter(None, opt.get("drvat", "").split(",")):
    x_, y_, ty_, term_, v_ = spec.split("/")
    t_ = min((u for u in T if u["type"] == ty_), key=lambda u: (u["x"] - float(x_)) ** 2 + (u["y"] - float(y_)) ** 2)
    DRVAT.append((t_[term_], int(v_)))
if DRVAT: print("drvat (net, value):", DRVAT)
snapph = [int(v) for v in opt.get("snapph", "0,1,2,3,4,5").split(",")]
snaps = np.zeros((len(recs), len(snapph), len(c.net)), np.uint8) if opt.get("snap") else None
t0 = time.time(); ok = bad = plself = plforced = 0; prev_pl = None; first_bad = []
for i, r in enumerate(recs):
    addr = r["addr"] if r["addr"] < 0x700 else 0x700 | (r["addr"] & 0x3f)
    page, pl = addr >> 6, addr & 0x3f
    jump = prev_pl is None or lfsr_next(prev_pl) != pl
    if opt.get("forcepl", "0") == "1": jump = True
    for j, (hi, nb) in enumerate(phases):
        for g in ("A", "B", "R", "P", "S"):
            for n in GROUPS[g]: c.drive(n, 1 if hi[g] else 0)
        for n in GROUPS["nB"]: c.drive(n, nb)
        c.drive(CLK, PRE[j])
        if ROMB: c.drive(EVAL, 0)
        else:
            c.drive(EVAL, EV[j])
            for n in ROOT + DATA: c.drive(n, 1 if CHG[j] else None)
        if IRON:
            if opt.get("drvtop", "0") == "1":
                for n in TOPN: c.drive(n, TOPPH[j])
            for n in LN: c.drive(n, 1 - TOPPH[j])
            if opt.get("bvdd", "1") == "1":
                for n in BN: c.drive(n, 1)
            if C929PH is not None:
                for n in C929N: c.drive(n, C929PH[j])
        for k, (o, xc) in enumerate(PG): c.drive(xc, (1 - ((page >> k) & 1)) if FORCE[j] else None)
        for k, (o, xc) in enumerate(PL): c.drive(xc, ((pl >> k) & 1) if (FORCE[j] and jump) else None)
        for k, m in enumerate(PLM):
            if m is not None: c.drive(m, ((pl >> k) & 1) if (FORCE[j] and jump) else None)
        for n_, v_ in DRVAT: c.drive(n_, v_)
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
    if ROMB: byte = [1 - v if v in (0, 1) else v for v in byte]
    b = sum((v if v in (0, 1) else 0) << g for g, v in enumerate(byte))
    if IRON:
        outs = [c.get(r["OUT"]) for r in IR]; xs = [c.get(r["X"]) for r in IR]
        want = rom[addr]
        okout = all(outs[k] == ((want >> k) & 1) for k in range(8)); okx = all(xs[k] == 1 - ((want >> k) & 1) for k in range(8))
        irout_ok = globals().get("irout_ok", 0) + okout; globals()["irout_ok"] = irout_ok
        irx_ok = globals().get("irx_ok", 0) + okx; globals()["irx_ok"] = irx_ok
        if "irdbg" in opt and int(opt["irdbg"].split(":")[0]) <= i <= int(opt["irdbg"].split(":")[1]):
            print(f"  cycle {i} addr {addr:03X} byte {want:02X}  OUT {''.join(str(v) for v in outs[::-1])}  X {''.join(str(v) for v in xs[::-1])}  data {''.join(str(c.get(n)) for n in [r['DATA'] for r in IR][::-1])}")
    good = all(v in (0, 1) for v in byte) and b == rom[addr]
    ok += good; bad += not good
    if not good and len(first_bad) < 10: first_bad.append((i, hex(addr), f"{rom[addr]:02X}", byte))
    prev_pl = pl
print(f"time {time.time() - t0:.1f} s; cycles {len(recs)}: ROM byte ok {ok}, wrong {bad}; PL forced on {plforced} jumps, "
      f"own PL correct on {plself} of {len(recs) - plforced} sequential cycles")
for fb in first_bad: print("  wrong:", fb)
if IRON: print(f"IR: OUT = byte on {globals().get('irout_ok', 0)} cycles, X = NOT byte on {globals().get('irx_ok', 0)} cycles of {len(recs)}")
if snaps is not None:
    keys = sorted(recs[0])
    np.savez_compressed(opt["snap"], snaps=snaps, nets=c.net, snapph=np.array(snapph),
                        rec=np.array([[r[k] for k in keys] for r in recs], np.int32), reckeys=np.array(keys))
    print("snapshots ->", opt["snap"], snaps.shape)
