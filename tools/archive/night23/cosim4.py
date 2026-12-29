"""cosim4.py <netlist> [cycles=90] [inv=1] [page=force|once|free] [iters=3000] [snap=out.npz] [dbg=a:b] [watch=label@x/y/term|label@net,...] [capg= capi= dcap=]
Lockstep run of the netlist with the behavioural SM5A. ONLY the oscillator line K is driven; S, R, B, b come from the chip's own generator.
TEST is 0 (tied in the netlist).  Quarter 0 = K high with S rising: S 1100, R 0010, B 1000.
Timing of the chip: the instruction register takes the ROM byte while B = 1 (q0), the register column resets its output nodes in q0 and
evaluates them in q1..q3; the byte addressed in cycle i is in the IR in cycle i + 1."""
import sys, os, json, collections, time, math
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools")); sys.path.append(os.path.join(P, "tools", "dbg"))
import swsim3
from sm5a_emu import SM5A, rom_from_bits, lfsr_next

def PHYS(nl):                                                # conductances and capacitances from the photo (tools/wl.py)
    cond = {t["id"]: (2.5 if t["type"] == "n" else 1.0) * min(30, max(.01, (t["wl"][0] + 2) / (t["wl"][1] + 2) * .78)) for t in nl["transistors"]}
    cap = {int(n): max(.05, v["cap"] / 63) for n, v in nl["nets"].items() if v.get("cap")}
    for t in nl["transistors"]:
        for q in "sdg": cap.setdefault(t[q], .3)
    return cond, cap
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a[1:] if "=" in x); nl = json.load(open(a[0])); T = nl["transistors"]
name = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; ids = {v: k for k, v in name.items()}
VDD = {k for k, v in name.items() if v == "VDD"}; VSS = {k for k, v in name.items() if v == "VSS"}
def dev(x, y, ty=None, r=3):
    c = [t for t in T if ty is None or t["type"] == ty]; t = min(c, key=lambda u: (u["x"] - x) ** 2 + (u["y"] - y) ** 2)
    if math.hypot(t["x"] - x, t["y"] - y) > r: raise SystemExit(f"no device at ({x},{y})")
    return t
def sig(t): return [n for n in (t["s"], t["d"]) if n not in VDD and n not in VSS][0]
K = dev(8632.5, 6730.5)["g"]; S = sig(dev(8834.5, 5955)); Q = dev(8758.5, 6915.5)["g"]; B = dev(8771, 2671, "n")["g"]; R = dev(8748, 2695, "n")["g"]; b1 = dev(8618, 2675, "p")["g"]
print(f"K {K} S {S} R {R} B {B} b {b1} Q {Q}")
ROOT = [ids[f"ROM_ROOT{g}"] for g in range(8)]; WL = [ids.get(f"ROM_WL{g}") for g in range(64)]
def row(r):
    y = 1549 + 62.57 * (r - 3)
    for t in T:
        if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - y) < 6 and (t["s"] in VDD) != (t["d"] in VDD): return sig(t), t["g"]
    raise SystemExit(f"row {r}: no output p")
PL = [row(23 + 3 * k) for k in range(6)]; PG = [row(r) for r in (9, 12, 15, 18, 6)]
IRC = [(2793, 3357.5, 1), (3271, 3359.5, 1), (3817, 3362.5, 1), (4454, 3364.5, 1), (4909, 3366.5, 1), (5496, 3369, -1), (5951, 3371, -1), (6957, 3375.5, 1)]
IR = []
for xd, yd, m in IRC:
    p1, u1 = dev(xd, yd, "p", 0.5), dev(xd - 30.5 * m, yd + 2, "p", 0.5); IR.append(dict(DATA=p1["g"], OUT=p1["s"], X=u1["s"]))
rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy")); recs = []
class Rec(SM5A):
    def rom_r(self, pc): recs.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(rom); cpu.reset(); NC = int(opt.get("cycles", 90))
while len(recs) < NC + 2: cpu.step()
rec = [q if q < 0x700 else 0x700 | (q & 0x3f) for q in recs[:NC + 1]]; byte = [int(rom[q]) for q in rec]
gc = collections.Counter(t["g"] for t in T); capg, capi = float(opt.get("capg", 0.25)), float(opt.get("capi", 0.2)); cap = {}
for t in T:
    for n in (t["s"], t["d"], t["g"]): cap[n] = (1 + capg * gc[n]) if gc.get(n) else capi
for r in IR: cap[r["DATA"]] = float(opt.get("dcap", 20))
for o, xc in PL + PG: cap[xc] = max(cap.get(xc, 1), 4)
DL = {}
for t in T:
    if t.get("tile") == "ROM":
        for n in (t["s"], t["d"]): DL[n] = int(opt.get("drom", 12))
for n in WL:
    if n is not None: DL[n] = int(opt.get("dwl", 80))
for sp in filter(None, opt.get("delay", "").split(",")):            # delay=net:units,...
    n, d = sp.split(":"); DL[int(n)] = int(d)
cond = None
if opt.get("phys", "1") == "1" and "wl" in T[0]: cond, cap = PHYS(nl)
c = swsim3.Chip(nl, cap=cap, delay=DL, cond=cond); it = int(opt.get("iters", 6000)); INV = opt.get("inv") == "1"
W = []
for sp in filter(None, opt.get("watch", "").split(",")):
    l, p = sp.split("@"); W.append((l, dev(*map(float, p.split("/")[:2]))[p.split("/")[2]] if "/" in p else int(p)))
osc = collections.Counter()
TR = [None]; tr_ = tuple(int(v) for v in opt["trace"].split(":")) if "trace" in opt else None      # trace=cycle:quarter[:units]: every change of the watched nets
def half(k, after=None):                                      # after: run it once S has risen (the forced registers let go only then)
    c.drive(K, k)
    if after and not (tr_ and TR[0] == tr_[:2]):
        for u in range(60):
            c.settle(4)
            if c.get(S) == 1: break
        after()
    if tr_ and TR[0] == tr_[:2]:
        last = {}
        for u in range(tr_[2] if len(tr_) > 2 else 400):
            c.settle(1 if u else 0)
            ch = [(l, c.get(n)) for l, n in W if last.get(l) != c.get(n)]
            if ch: print(f"      t{u:4d} " + " ".join(f"{l}={v}" for l, v in ch)); last.update(ch)
    ok = c.settle(it)
    if not ok: osc.update(c.pending())
    return ok
RUN = dev(8994, 6925.5, "n")["g"]                                  # clock enable (NOT of the stop latch): 1 = the chip runs
c.drive(RUN, 1)
ACL = dev(9132, 5417, "p")["g"]                                  # acl=N: reset pulse of N cycles on the right pad before the run
if "acl" in opt: c.drive(ACL, 1)
for h in range(8): half(1 - h % 2)
if opt.get("run") != "hold": c.drive(RUN, None)
half(1)
if c.get(Q) != 1: half(0); half(1)
half(0); half(1); half(0)
if "acl" in opt:
    for h in range(4 * int(opt["acl"])): half(1 - h % 2)
    print("reset active: RUN", c.get(RUN), "S", c.get(S), "B", c.get(B)); c.drive(ACL, 0)
    for h in range(4 * int(opt.get("after", 2))): half(1 - h % 2)
    print("reset released: RUN", c.get(RUN), "S", c.get(S), "B", c.get(B))
page = opt.get("page", "force"); dbg = [int(v) for v in opt["dbg"].split(":")] if "dbg" in opt else None; snaps = []; t0 = time.time(); wave = collections.defaultdict(list)
stat = collections.Counter(); bad = []; nosettle = 0
for i in range(NC):
    ad = rec[i]; pg, pl = ad >> 6, ad & 63; jump = i > 0 and lfsr_next(rec[i - 1] & 63) != pl; rows = []
    for q in range(4):
        fp = page == "force" or i == 0
        def rel():
            for o, xc in PG + PL: c.drive(xc, None)
        if q:
            for k, (o, xc) in enumerate(PG): c.drive(xc, (1 - ((pg >> k) & 1)) if fp else None)
            for k, (o, xc) in enumerate(PL): c.drive(xc, ((pl >> k) & 1) if i == 0 else None)
        TR[0] = (i, q); nosettle += not half(1 - q % 2, None if q else rel); snaps.append(c.state().copy())
        for l, n in (("S", S), ("R", R), ("B", B), ("b", b1)): wave[l].append(c.get(n))
        if q == 1: out = [c.get(r["OUT"]) for r in IR]; xs = [c.get(r["X"]) for r in IR]
        if q == 3: own = sum((1 - c.get(o)) << k for k, (o, xc) in enumerate(PL)); opg = sum(c.get(o) << k for k, (o, xc) in enumerate(PG))
        if dbg and dbg[0] <= i <= dbg[1]:
            rows.append(f"q{q} S{c.get(S)} R{c.get(R)} B{c.get(B)} b{c.get(b1)} root {''.join(str(c.get(n)) for n in ROOT[::-1])} DATA {''.join(str(c.get(r['DATA'])) for r in IR[::-1])} OUT {''.join(str(c.get(r['OUT'])) for r in IR[::-1])} X {''.join(str(c.get(r['X'])) for r in IR[::-1])} "
                        f"PL {''.join(str(1 - c.get(o)) for o, xc in PL[::-1])} PG {''.join(str(c.get(o)) for o, xc in PG[::-1])} WL1 {[g for g, n in enumerate(WL) if n is not None and c.get(n) == 1][:5]} WL0 {[g for g, n in enumerate(WL) if n is not None and c.get(n) == 0][:5]} " + " ".join(f"{l}={c.get(n)}" for l, n in W))
    if i:
        want = byte[i - 1]; v = sum(b << k for k, b in enumerate(out)); x = sum(b << k for k, b in enumerate(xs)); stat["OUT=byte"] += v == want; stat["OUT=~byte"] += v == want ^ 255; stat["X=byte"] += x == want; stat["X=~byte"] += x == want ^ 255
        ok = own == pl; stat["PL ok"] += ok; stat["PL n"] += 1
        if jump: stat["jump ok"] += ok; stat["jumps"] += 1
        if (not ok or (v != want and v != want ^ 255)) and len(bad) < 10: bad.append(f"cycle {i} addr {ad:03X} {'J' if jump else ' '} own PL {own:02X} want {pl:02X} page {opg:02X}/{pg:02X}  IR {v:02X} want {want:02X}")
    if rows: print(f"cycle {i} addr {ad:03X} byte {byte[i]:02X} prev byte {byte[i - 1] if i else 0:02X}"); [print("    " + r) for r in rows]
print("wave of one cycle:", {l: "".join(map(str, v[40:44])) for l, v in wave.items()}, "unsettled halves", nosettle, f"{time.time() - t0:.1f} s")
print("still moving at the limit:", osc.most_common(12)); print(dict(stat)); [print("  bad:", b) for b in bad]
if opt.get("snap"): np.savez_compressed(opt["snap"], snaps=np.array(snaps, np.uint8).reshape(NC, 4, -1), nets=c.net, addr=np.array(rec[:NC]), byte=np.array(byte[:NC]))
