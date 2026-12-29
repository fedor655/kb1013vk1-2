"""cosim3.py <netlist> [cycles=200] [iters=3000] [amode=nor|none|force:PPPP] [forceq=2,3] [sampq=3] [forcepl=0] [xq=1] [watch=label@x/y/term|label@net,...] [patch=x/y/term/NET,...] [b1src=VDD] [free=1] [adelay=1]
   [capg=0.25] [capi=0.2] [dcap=20] [drvat=x/y/type/term/V,...] [dbg=a:b] [snap=out.npz]
   [pgforce=1: force the page every cycle even with free=1] [pgfree=1: page forced only in cycle 0 even without free=1]
   [ref=<netlist>: integer watch ids are ids of that build, translated by anchor devices]
   [asrc=VDD: register-row output p's (x 8630-8650) sourced from VDD instead of A]
   [inv=1: the netlist was built from the inverted ROM bits (control run): expect IR OUT = NOT byte, X = byte]
Lockstep run with the REAL clock generator: only the oscillator line K is driven (one settle per half period,
4 quarters per machine cycle: K = 1,0,1,0; quarter 0 = the K-high half in which the T-FF output Q (= S) rises).
All clock phases (S, R = P, B, b1, the ROM precharge, the IR-cell lines) come from the netlist.
amode=nand: A pull-down n(S)-n(NOT K) (A = 1011 when 3505 = 0).
amode: phiA has a p pull-up (D730: VDD - p(3505) - p(S)) but no extracted pull-down.
   nor   = two virtual n devices A->VSS with gates S and 3505 (A = NOR(S, 3505));
   none  = the netlist as it is;  force:PPPP = A held at the given value in each quarter (e.g. force:0011).
The behavioural SM5A gives the fetch addresses.  On jumps (or always with forcepl=1) the new PL is forced into the
PL storage nodes XC and the mux nodes M in the quarters `forceq`; the page register XC is forced every cycle.
Checks per cycle: the byte on the ROM roots at the end of quarter `sampq` (both polarities), the IR cells' OUT and X
after the last quarter, the netlist's own PL (when not forced)."""
import sys, os, json, collections, time, math
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools")); sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import swsim2, globs
from sm5a_emu import SM5A, rom_from_bits, lfsr_next

a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0])); T = nl["transistors"]
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
VSS = [int(k) for k, v in nl["nets"].items() if v.get("name") == "VSS"]


def at(x, y, key, typ=None, r=2.5):
    c = [t for t in T if (typ is None or t["type"] == typ)]
    t = min(c, key=lambda u: (u["x"] - x) ** 2 + (u["y"] - y) ** 2)
    if math.hypot(t["x"] - x, t["y"] - y) > r: raise SystemExit(f"no device at ({x},{y})")
    if key == "sd":
        return [n for n in (t["s"], t["d"]) if names.get(n) is None or not str(names.get(n)).startswith("V")][0]
    return t[key]


rail = {int(k) for k, v in nl["nets"].items() if v.get("name") in ("VDD", "VSS")}
names_r = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
VDDN = [int(k) for k, v in nl["nets"].items() if v.get("name") == "VDD"]
for spec in filter(None, opt.get("patch", "").split(",")):          # patch=x/y/term/NET (NET = id, VDD or VSS)
    x_, y_, term_, net_ = spec.split("/")
    t_ = min(T, key=lambda u: (u["x"] - float(x_)) ** 2 + (u["y"] - float(y_)) ** 2)
    new_ = VDDN[0] if net_ == "VDD" else VSS[0] if net_ == "VSS" else int(net_)
    print(f"patch: {t_['type']} ({t_['x']},{t_['y']}) {term_}: {t_[term_]} -> {new_}"); t_[term_] = new_
K = at(8632.5, 6730.5, "g")
SN = at(8834.5, 5955, "d") if at(8834.5, 5955, "d") not in rail else at(8834.5, 5955, "s")
N3505 = at(8667, 4497, "g")
Q = at(8758.5, 6915.5, "g")
G = globs.ids(nl)
AN = G["A"][0]
print(f"K {K}  S {SN}  3505 {N3505}  Q {Q}  A {AN}  B {G['B']}  R {G['R']}  b1 {G['b1']}")
amode = opt.get("amode", "nor")
if amode == "nor":
    mx = max(t["id"] for t in T) + 1
    for k_, g_ in enumerate((SN, N3505)):
        T.append(dict(id=mx + k_, type="n", g=g_, s=AN, d=VSS[0], x=0, y=0, virtual=1))
    print("virtual A pull-down: n(S), n(3505) -> VSS")
if amode == "nand":                      # hypothesis: missing A pull-down = n(S) in series with n(NOT K) (discharge in q1)
    KN = at(8725.5, 6753.5, "g")         # NOT K of the T-FF chain (gate of the p at (8725.5,6753.5))
    mx = max(t["id"] for t in T) + 1; xn = max(int(k) for k in nl["nets"]) + 1
    T.append(dict(id=mx, type="n", g=SN, s=AN, d=xn, x=0, y=0, virtual=1))
    T.append(dict(id=mx + 1, type="n", g=KN, s=xn, d=VSS[0], x=0, y=0, virtual=1))
    print(f"virtual A pull-down: n(S={SN}) - n(Kn={KN}) -> VSS")
AFORCE = [int(ch) for ch in amode.split(":")[1]] if amode.startswith("force:") else None
if opt.get("b1src") == "VDD":            # hypothesis: the p(b1) chains of the register rows are fed from VDD, not from A
    nb = 0
    for t in T:
        if t["type"] == "p" and t["g"] == G["b1"][0] and AN in (t["s"], t["d"]) and not (abs(t["x"] - 8663) < 3 and abs(t["y"] - 1222) < 3):
            if t["s"] == AN: t["s"] = VDDN[0]
            else: t["d"] = VDDN[0]
            nb += 1
    print("b1src=VDD: p(b1) devices moved from A to VDD:", nb)

if opt.get("asrc") == "VDD":            # hypothesis: the source bus of the register-row output p's (x ~8630-8650) is VDD, not A
    na = 0
    for t in T:
        if t["type"] == "p" and AN in (t["s"], t["d"]) and 8630 <= t["x"] <= 8650 and t["g"] != AN:
            if t["s"] == AN: t["s"] = VDDN[0]
            else: t["d"] = VDDN[0]
            na += 1
    print("asrc=VDD: row-output p devices moved from A to VDD:", na)
ROOT = [names[f"ROM_ROOT{g}"] for g in range(8)]
WL = [names.get(f"ROM_WL{g}") for g in range(64)]
LT = [names.get(f"ROM_L{g}t") for g in range(1, 6)]; LC = [names.get(f"ROM_L{g}c") for g in range(1, 6)]


def row_y(r): return 1549 + 62.57 * (r - 3)


def out_row(r):
    for t in T:
        if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - row_y(r)) < 6:
            o = [n for n in (t["s"], t["d"]) if n != AN and n not in VDDN]
            if len(o) == 1: return o[0], t["g"]
    raise SystemExit(f"row {r}: no output p")


PL = [out_row(23 + 3 * k) for k in range(6)]          # bit k: OUT = NOT bit, XC = bit


def mux_of(xc):
    for t in T:
        if t["type"] == "p" and t["g"] == AN and xc in (t["s"], t["d"]) and 8560 <= t["x"] <= 8620:
            return t["d"] if t["s"] == xc else t["s"]
    return None


PLM = [mux_of(xc) for o, xc in PL]
PG = [out_row(r) for r in (9, 12, 15, 18, 6)]          # page bit k: OUT = bit, XC = NOT bit
PGM = [mux_of(xc) for o, xc in PG]
print("page M:", PGM)
print("PL (OUT, XC):", PL, " M:", PLM, " page:", PG)
IRC = [(2793, 3357.5, 1), (3271, 3359.5, 1), (3817, 3362.5, 1), (4454, 3364.5, 1), (4909, 3366.5, 1), (5496, 3369, -1),
       (5951, 3371, -1), (6957, 3375.5, 1)]


def irdev(b, dx, dy):
    xd, yd, m = IRC[b]; X, Y = round(xd + m * dx, 1), round(yd + dy, 1)
    c = [t for t in T if t.get("tile") == "IRT" and abs(t["x"] - X) < 0.2 and abs(t["y"] - Y) < 0.2]
    return c[0] if c else None


IR = []
for b in range(8):
    p1, u1 = irdev(b, 0, 0), irdev(b, -30.5, 2)
    IR.append(dict(DATA=p1["g"], OUT=p1["s"], X=u1["s"]))
print("IR OUT", [r["OUT"] for r in IR], "X", [r["X"] for r in IR], "DATA", [r["DATA"] for r in IR])
FORCEQ = [int(v) for v in opt.get("forceq", "2,3").split(",") if v != ""]
SAMPQ = int(opt.get("sampq", 3))
iters = int(opt.get("iters", 3000))
rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy"))

recs = []


class Rec(SM5A):
    def rom_r(self, pc):
        recs.append(dict(addr=pc & 0x7ff))
        return super().rom_r(pc)


cpu = Rec(rom); cpu.reset()
NC = int(opt.get("cycles", 200))
while len(recs) < NC + 2:
    n0 = len(recs)
    cpu.step()
    if cpu.halt and len(recs) == n0: break
recs = recs[:NC]
for r in recs:
    a_ = r["addr"] if r["addr"] < 0x700 else 0x700 | (r["addr"] & 0x3f)
    r["a"] = a_; r["byte"] = int(rom[a_])

gcount = collections.Counter(t["g"] for t in T)
capg = float(opt.get("capg", 0.25)); capi = float(opt.get("capi", 0.2))
cap = {}
for t in T:
    for n in (t["s"], t["d"], t["g"]):
        cap[n] = (1.0 + capg * gcount[n]) if gcount.get(n) else capi
DATA = [r["DATA"] for r in IR]
for n in DATA: cap[n] = float(opt.get("dcap", 20))
c = swsim2.Chip(nl, cap=cap)
WATCH = []                                            # watch=label@x/y/term,... : extra nets printed in dbg rows
XREF = {}
if opt.get("ref"):                                    # ref=<older netlist>: integer watch ids are ids of that build
    from xlate import xlate
    _ids = [int(sp.split("@")[1]) for sp in filter(None, opt.get("watch", "").split(",")) if "@" in sp and "/" not in sp]
    XREF = xlate(json.load(open(opt["ref"])), nl, _ids)
for spec in filter(None, opt.get("watch", "").split(",")):
    lab_, pos_ = spec.split("@") if "@" in spec else (spec, spec)
    if "/" in pos_:
        x_, y_, term_ = pos_.split("/")
        t_ = min(T, key=lambda u: (u["x"] - float(x_)) ** 2 + (u["y"] - float(y_)) ** 2)
        WATCH.append((lab_, t_[term_]))
    else:
        WATCH.append((lab_, XREF.get(int(pos_), int(pos_)) if XREF.get(int(pos_)) is not None else int(pos_)))
print("watch:", WATCH)
DRVAT = []
for spec in filter(None, opt.get("drvat", "").split(",")):
    x_, y_, ty_, term_, v_ = spec.split("/")
    t_ = min((u for u in T if u["type"] == ty_), key=lambda u: (u["x"] - float(x_)) ** 2 + (u["y"] - float(y_)) ** 2)
    DRVAT.append((t_[term_], int(v_)))


ADMODE = opt.get("adelay", "0")             # 1: A after the generator on both edges; fall: only when A falls; 0: A first
ADELAY = ADMODE == "1"


STEPQ = tuple(int(v) for v in opt["stepq"].split(":")) if "stepq" in opt else None   # stepq=cycle:q : iteration-by-iteration log
CUR = [None]
def settle_(n):
    if STEPQ is None or CUR[0] != STEPQ: return c.settle(n)
    prev = None
    last = c.state().copy()
    for it in range(n):
        ok = c.settle(1)
        if opt.get("stepdiff") and it < int(opt.get("stepdiff")):
            now = c.state(); ch = np.nonzero(now != last)[0]
            print(f"   it {it} changed {len(ch)}: " + " ".join(f"{int(c.net[j])}{('('+names_r.get(int(c.net[j]),'')+')') if names_r.get(int(c.net[j])) else ''}={int(now[j])}" for j in ch[:40]))
            last = now.copy()
        vals = tuple(c.get(n_) for l_, n_ in WATCH)
        if vals != prev: print(f"   it {it}: " + " ".join(f"{l_}={v_}" for (l_, n_), v_ in zip(WATCH, vals)))
        prev = vals
        if ok and it > 0 and c.iterations() <= 1: break
    return c.settle(n)


def half(k, q=None):
    c.drive(K, k)
    for n_, v_ in DRVAT: c.drive(n_, v_)
    if AFORCE is not None and q is not None:
        falling = c.get(AN) == 1 and AFORCE[q] == 0
        if ADELAY or (ADMODE == "fall" and falling): settle_(iters)   # the generator settles first, A follows
        if STEPQ is not None and CUR[0] == STEPQ: print("   -- A driven", AFORCE[q])
        c.drive(AN, AFORCE[q])
    settle_(iters)


# warm up and align: quarter 0 must be the K-high half with Q = 1
for h in range(8): half(1 - h % 2)
half(1)
if c.get(Q) != 1:
    half(0); half(1)
print("aligned: Q =", c.get(Q), " S =", c.get(SN))
half(0); half(1); half(0)          # quarters 1..3 of the alignment cycle; the loop starts with quarter 0
snaps = [] if opt.get("snap") else None
t0 = time.time()
okb = okbn = okout = okx = plself = plforced = 0; prev_pl = None; bad = []; prev_byte = None
pgself = jself = jn = 0; plbad = []
XQ = int(opt.get("xq", 1))
INV = 1 if opt.get("inv") == "1" else 0
dbg = [int(v) for v in opt["dbg"].split(":")] if "dbg" in opt else None
for i, r in enumerate(recs):
    addr = r["a"]; page, pl = addr >> 6, addr & 0x3f
    jump = prev_pl is None or lfsr_next(prev_pl) != pl
    if opt.get("forcepl", "0") == "1": jump = True
    isjump = jump
    if opt.get("free", "0") == "1": jump = i == 0          # free run: PL and page forced only in the first cycle
    rows = []
    for q in range(4):
        k = 1 if q % 2 == 0 else 0
        force = q in FORCEQ or (opt.get("free", "0") == "1" and i == 0 and q == 2)   # free run: hold the first load until A rises
        pgf = opt.get("pgforce") == "1" or (opt.get("free", "0") != "1" and opt.get("pgfree") != "1")   # page policy
        pgnow = force and (pgf or i == 0)
        for kk, (o, xc) in enumerate(PG): c.drive(xc, (1 - ((page >> kk) & 1)) if pgnow else None)
        for kk, (o, xc) in enumerate(PL): c.drive(xc, ((pl >> kk) & 1) if (force and jump) else None)
        for kk, m in enumerate(PLM):
            if m is not None: c.drive(m, ((pl >> kk) & 1) if (force and jump) else None)
        CUR[0] = (i, q)
        if STEPQ == (i, q): print(f"== step log cycle {i} q{q}")
        half(k, q)
        if q == SAMPQ:
            byte = [c.get(n) for n in ROOT]
            b = sum(v << g for g, v in enumerate(byte)); bn = b ^ 0xff
        if q == int(opt.get("plq", 3)):
            own = [c.get(o) for o, xc in PL]
            ownpl = sum((1 - v) << kk for kk, v in enumerate(own))
            ownpg = sum(c.get(o) << kk for kk, (o, xc) in enumerate(PG))
            if not jump:
                plself += ownpl == pl; pgself += ownpg == page
                if isjump: jself += ownpl == pl; jn += 1
                if (ownpl != pl or ownpg != page) and len(plbad) < 10: plbad.append((i, f"{addr:03X}", "J" if isjump else "s", f"own {ownpg:X}:{ownpl:02X}"))
        if q == XQ: xs = [c.get(x["X"]) for x in IR]
        if snaps is not None: snaps.append(c.state().copy())
        if dbg and dbg[0] <= i <= dbg[1]:
            rows.append(f"q{q} S{c.get(SN)} A{c.get(AN)} roots {''.join(str(c.get(n)) for n in ROOT[::-1])} "
                        f"OUT {''.join(str(c.get(x['OUT'])) for x in IR[::-1])} X {''.join(str(c.get(x['X'])) for x in IR[::-1])} "
                        f"DATA {''.join(str(c.get(x)) for x in DATA[::-1])} PLout {''.join(str(1 - c.get(o)) for o, xc in PL[::-1])} "
                        f"PG OUT {''.join(str(c.get(o)) for o, xc in PG[::-1])} XC {''.join(str(c.get(xc)) for o, xc in PG[::-1])} M {''.join(str(c.get(m)) if m is not None else '-' for m in PGM[::-1])} "
                        f"Lt {''.join(str(c.get(n)) for n in LT[::-1])} Lc {''.join(str(c.get(n)) for n in LC[::-1])} "
                        f"WL1s {sum(c.get(n) for n in WL if n is not None)} WL0@{[g for g, n in enumerate(WL) if n is not None and c.get(n) == 0][:4]} "
                        f"WL1@{[g for g, n in enumerate(WL) if n is not None and c.get(n) == 1][:4]}"
                        + ("  " + " ".join(f"{l_}={c.get(n_)}" for l_, n_ in WATCH) if WATCH else ""))
    plforced += jump
    outs = [c.get(x["OUT"]) for x in IR]
    want = r["byte"]
    oo = all(outs[k_] == (((want >> k_) & 1) ^ INV) for k_ in range(8))
    xw = prev_byte if XQ < 2 else want          # the slave copies OUT while A = 0 (q0, q1 of the NEXT cycle)
    ox = xw is not None and all(xs[k_] == (1 - ((xw >> k_) & 1)) ^ INV for k_ in range(8))
    okout += oo; okx += ox; okb += b == want; okbn += bn == want; prev_byte = want
    if dbg and dbg[0] <= i <= dbg[1]:
        print(f"cycle {i} addr {addr:03X} byte {want:02X} {'JUMP' if jump else ''}  roots->{b:02X} ownPL {ownpl:02X} want {pl:02X}")
        for line in rows: print("     " + line)
    if not (oo and (b == want or bn == want)) and len(bad) < 8: bad.append((i, f"{addr:03X}", f"{want:02X}", f"{b:02X}", ''.join(map(str, outs[::-1]))))
    prev_pl = pl
n = len(recs)
print(f"time {time.time() - t0:.1f} s; {n} cycles: ROM roots = byte {okb}, = NOT byte {okbn}; IR OUT = {'NOT ' if INV else ''}byte {okout}, "
      f"X = {'' if INV else 'NOT '}byte {okx} (X sampled in q{XQ}, compared with the {'previous' if XQ < 2 else 'same'} cycle); own PL correct on {plself} of {n - plforced} sequential cycles (forced on {plforced})")
print(f"page correct on {pgself} of {n - plforced} unforced cycles; jumps computed by the netlist: {jself} of {jn}")
for x in plbad: print("  PL/page mismatch:", x)
for x in bad: print("  bad:", x)
if snaps is not None:
    np.savez_compressed(opt["snap"], snaps=np.array(snaps, np.uint8).reshape(n, 4, -1), nets=c.net,
                        addr=np.array([r["a"] for r in recs]), byte=np.array([r["byte"] for r in recs]))
    print("snapshots ->", opt["snap"])
