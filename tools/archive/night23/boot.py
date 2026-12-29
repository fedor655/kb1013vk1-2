"""boot.py nl.json [acl=6] [cycles=4000] [geom=1] [watch=label@x/y/term,...] : the netlist alone: K = oscillator, one pulse on the reset pad, nothing else forced. Prints when the reset ends and then, cycle by cycle, address register, byte in the instruction register"""
import sys, os, json, collections, time, math
import numpy as np
P = r"D:/kb1013vk1-2"; sys.path.insert(0, os.path.join(P, "tools"))
import swsim3
from sm5a_emu import SM5A, rom_from_bits, lfsr_next

def PHYS(nl):                                                # conductances and capacitances from the photo (tools/wl.py)
    cond = {t["id"]: (2.5 if t["type"] == "n" else 1.0) * min(30, max(.01, (t["wl"][0] + 2) / (t["wl"][1] + 2) * .78)) for t in nl["transistors"]}
    cap = {int(n): max(.05, v["cap"] / 63) for n, v in nl["nets"].items() if v.get("cap")}
    for t in nl["transistors"]:
        for q in "sdg": cap.setdefault(t[q], .3)
    return cond, cap
opt = dict(x.split("=", 1) for x in sys.argv[2:] if "=" in x); nl = json.load(open(sys.argv[1])); T = nl["transistors"]; name = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; ids = {v: k for k, v in name.items()}; VDD = {k for k, v in name.items() if v == "VDD"}; VSS = {k for k, v in name.items() if v == "VSS"}
def dev(x, y, ty=None, r=3):
    t = min((t for t in T if ty is None or t["type"] == ty), key=lambda u: (u["x"] - x) ** 2 + (u["y"] - y) ** 2)
    if math.hypot(t["x"] - x, t["y"] - y) > r: raise SystemExit(f"no device at ({x},{y})")
    return t
sig = lambda t: [n for n in (t["s"], t["d"]) if n not in VDD and n not in VSS][0]
K = dev(8632.5, 6730.5)["g"]; S = sig(dev(8834.5, 5955)); Q = dev(8758.5, 6915.5)["g"]; B = dev(8771, 2671, "n")["g"]; R = dev(8748, 2695, "n")["g"]; ACL = dev(9132, 5417, "p")["g"]; RUN = dev(8994, 6925.5, "n")["g"]
def row(r):
    y = 1549 + 62.57 * (r - 3)
    for t in T:
        if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - y) < 6 and (t["s"] in VDD) != (t["d"] in VDD): return sig(t), t["g"]
PL = [row(23 + 3 * k) for k in range(6)]; PG = [row(r) for r in (9, 12, 15, 18, 6)]
IRC = [(2793, 3357.5, 1), (3271, 3359.5, 1), (3817, 3362.5, 1), (4454, 3364.5, 1), (4909, 3366.5, 1), (5496, 3369, -1), (5951, 3371, -1), (6957, 3375.5, 1)]; IR = [dict(DATA=dev(x, y, "p", .5)["g"], X=dev(x - 30.5 * m, y + 2, "p", .5)["s"]) for x, y, m in IRC]
gc = collections.Counter(t["g"] for t in T); cap = {}
for t in T:
    for n in (t["s"], t["d"], t["g"]): cap[n] = (1 + .25 * gc[n]) if gc.get(n) else .2
for r in IR: cap[r["DATA"]] = 20
for o, xc in PL + PG: cap[xc] = max(cap.get(xc, 1), 4)
DL = {n: 12 for t in T if t.get("tile") == "ROM" for n in (t["s"], t["d"])}
for g in range(64):
    if f"ROM_WL{g}" in ids: DL[ids[f"ROM_WL{g}"]] = 80
cond = None
if opt.get("geom") == "1":
    cond = {}
    for t in T:
        w, h, a = t["win"] or [5, 7, 30]; W, L = (w, h) if t["orient"] == "v" else (h, w)
        if a < .5 * w * h and max(w, h) > 14: L, W = a / 6, 6                       # an L-shaped long channel
        cond[t["id"]] = (2.5 if t["type"] == "n" else 1.0) * min(8, max(.02, (W + 2) / (L + 2) * .78))
if opt.get("phys", "1") == "1": cond, cap = PHYS(nl)
c = swsim3.Chip(nl, cap=cap, delay=DL, cond=cond); W = [("RUN", RUN)]
for sp in filter(None, opt.get("watch", "").split(",")):
    l, p = sp.split("@"); W.append((l, dev(*map(float, p.split("/")[:2]))[p.split("/")[2]] if "/" in p else int(p)))
un = 0
def cyc():
    global un
    for q in range(4): c.drive(K, 1 - q % 2); un += not c.settle(int(opt.get("iters", 6000)))
def bits(L): return sum((c.get(n) or 0) << k for k, n in enumerate(L))
rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy")); c.drive(ACL, 1); t0 = time.time()
for i in range(int(opt.get("acl", 6))): cyc()
# phase: a cycle must start with the rise of S
for h in range(4):
    if c.get(S) == 0 and c.get(R) == 0: break
    c.drive(K, h % 2); c.settle(6000)
c.drive(ACL, 0); c.reset_toggles(); last = None; n = int(opt.get("cycles", 4000)); shown = 0; show = int(opt.get("show", 40))
for i in range(n):
    cyc(); st = tuple(c.get(k) for l, k in W)
    if st != last and shown < show: print(f"cycle {i}: " + " ".join(f"{l}={v}" for (l, k), v in zip(W, st))); last = st; shown += 1
    pl = sum((1 - c.get(o)) << k for k, (o, xc) in enumerate(PL)); pg = bits([o for o, xc in PG]); x = bits([r["X"] for r in IR])
    if "log" in opt and int(opt["log"].split(":")[0]) <= i <= int(opt["log"].split(":")[1]): print(f"   cycle {i} page {pg:02X} PL {pl:02X} IR {x:02X}  rom[page,PL] {int(rom[pg << 6 | pl]) if (pg << 6 | pl) < len(rom) else 0:02X}")
print(f"{time.time() - t0:.1f} s, unsettled halves {un}")
if opt.get("tog"):                      # tog=1: how often every watched net has changed over the run
    tg = c.toggles(); ix = {int(v): i for i, v in enumerate(c.net)}
    print("changes: " + " ".join(f"{l}={int(tg[ix[k]])}" for l, k in W if k in ix))
