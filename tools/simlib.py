"""simlib.py : the netlist alone (K = oscillator, reset pad); shared by boot.py, why.py, free.py"""
import sys, os, json, collections, math
import numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(P, "tools"))
import importlib; swsim3 = importlib.import_module(os.environ.get("SWSIM", "swsim7"))
from sm5a_emu import SM5A, rom_from_bits, lfsr_next, disasm
def delays(T, cond, cap, VDD, VSS, k, top=400):
    """time a net needs to switch: capacitance x resistance of the weaker of its two best paths to the supplies (through devices of one type)"""
    import heapq
    by = collections.defaultdict(list); R = []
    for t in T:
        if t["s"] != t["d"]: by[t["s"]].append(t); by[t["d"]].append(t)
    for ty, rail in (("p", VDD), ("n", VSS)):
        D = {n: 0.0 for n in rail}; H = [(0.0, n) for n in rail]
        while H:
            d, n = heapq.heappop(H)
            if d > D[n]: continue
            for t in by[n]:
                if t["type"] != ty: continue
                o = t["d"] if t["s"] == n else t["s"]; e = d + 1 / cond[t["id"]]
                if e < D.get(o, 1e9): D[o] = e; heapq.heappush(H, (e, o))
        R.append(D)
    out = {}
    for n, c in cap.items():
        r = [D[n] for D in R if n in D]; out[n] = int(min(top, max(2, round(2 + k * c * (max(r) if r else 1)))))
    return out
def roles(T, cond, cap, VDD, VSS, drom=12, dwl=80, names={}):
    """switching time of every net by its role: a control line (it opens and closes latches, keys, chains: its p and n loads have different
    partners) is fast, a dynamic line (discharged by one clocked n transistor, pulled up by p chains) is slow, the rest grows with capacitance x resistance"""
    tau = {n: (d - 2) * 1.0 for n, d in delays(T, cond, cap, VDD, VSS, 1.0, 10 ** 6).items()}; rail = VDD | VSS; G = collections.defaultdict(list); by = collections.defaultdict(list); gc = collections.Counter(t["g"] for t in T)
    for t in T: G[t["g"]].append(t); by[t["s"]].append(t); by[t["d"]].append(t)
    inner = lambda n: n not in rail and not gc[n]; ctl, dyn = set(), set(); pair = collections.defaultdict(lambda: ([], []))
    for t in T:
        if t["s"] not in rail and t["d"] not in rail: pair[frozenset((t["s"], t["d"]))][t["type"] == "n"].append(t["g"])
    for pp, nn in pair.values():                             # a transmission gate: p and n key between the same two nets
        if pp and nn and not set(pp) & set(nn): ctl |= set(pp) | set(nn)
    for n, L in G.items():                                   # many loads, and they are keys next to a supply or inside a chain, not inverters
        if n in rail or len(L) < 12: continue
        if sum((t["s"] in rail and inner(t["d"])) or (t["d"] in rail and inner(t["s"])) or (t["s"] not in rail and t["d"] not in rail) for t in L) >= .6 * len(L): ctl.add(n)
    ctl -= rail
    for n in cap:
        d = by.get(n, []); nn = [t for t in d if t["type"] == "n"]; pp = [t for t in d if t["type"] == "p"]
        if len(nn) == 1 and pp and (nn[0]["s"] in VSS or nn[0]["d"] in VSS) and gc[nn[0]["g"]] > 100 and all(t["g"] != nn[0]["g"] for t in pp): dyn.add(n)
    out = {}
    for n in cap: out[n] = 3 if n in ctl else 8 if n in dyn else int(round(5 + min(8, 1.5 * math.log2(1 + max(0, tau.get(n, 0)) / 15))))
    for t in T:
        if t.get("tile") == "ROM": out[t["s"]] = out[t["d"]] = drom
    # the row lines of the data memory open keys too, but they are the longest lines of the row decoder (twice the time constant of the address
    # lines): as fast ones they would let a short overlap of old and new address open several rows at once
    for t in T:
        if t.get("tile") == "RAM" and t["s"] not in rail and t["d"] not in rail and tau.get(t["g"], 0) > 40: out[t["g"]] = max(9, min(24, round(tau[t["g"]] / 10)))
    for n, v in names.items():
        if v.startswith("ROM_WL"): out[n] = dwl
    roles.ctl, roles.dyn = ctl, dyn; return out
class Sim:
    def __init__(s, path, iters=6000, drom=12, dwl=80, phys="role"):
        s.nl = nl = json.load(open(path, encoding="utf8")) if isinstance(path, str) else path
        for r in nl.get("resistors", []): nl["nets"][str(r["b"])]["name"] = nl["nets"][str(r["a"])]["name"]          # the two resistors of the quartz amplifier are wires for a switch-level model
        s.T = T = nl["transistors"]; s.nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; s.ids = {v: k for k, v in s.nm.items()}; s.VDD = {k for k, v in s.nm.items() if v == "VDD"}; s.VSS = {k for k, v in s.nm.items() if v == "VSS"}
        # with the edge devices the quartz sits on its own pad, before that the clock came in behind the amplifier
        d = s.dev; s.pads = {q["name"]: q["net"] for q in nl.get("pads", [])}; s.K = s.pads.get("OSCIN", d(8632.5, 6730.5)["g"]); s.S = s.sig(d(8834.5, 5955)); s.Q = d(8758.5, 6915.5)["g"]; s.B = d(8771, 2671, "n")["g"]; s.R = d(8748, 2695, "n")["g"]; s.b = d(8618, 2675, "p")["g"]; s.ACL = d(9132, 5417, "p")["g"]; s.RUN = d(8994, 6925.5, "n")["g"]
        s.PL = [s.row(23 + 3 * k) for k in range(6)]; s.PG = [s.row(r) for r in (9, 12, 15, 18, 6)]
        s.IR = [dict(DATA=d(x, y, "p", .5)["g"], X=d(x - 30.5 * m, y + 2, "p", .5)["s"]) for x, y, m in [(2793, 3357.5, 1), (3271, 3359.5, 1), (3817, 3362.5, 1), (4454, 3364.5, 1), (4909, 3366.5, 1), (5496, 3369, -1), (5951, 3371, -1), (6957, 3375.5, 1)]]
        cond = {t["id"]: (2.5 if t["type"] == "n" else 1.0) * min(30, max(.01, (t["wl"][0] + 2) / (t["wl"][1] + 2) * .78)) for t in T}; cap = {int(n): max(.05, v["cap"] / 63) for n, v in nl["nets"].items() if v.get("cap")}
        for t in T:
            for q in "sdg": cap.setdefault(t[q], .3)
        DL = {n: drom for t in T if t.get("tile") == "ROM" for n in (t["s"], t["d"])}
        for g in range(64):
            if f"ROM_WL{g}" in s.ids: DL[s.ids[f"ROM_WL{g}"]] = dwl
        if phys == "role": DL = roles(T, cond, cap, s.VDD, s.VSS, drom, dwl, s.nm)
        elif phys: DL = delays(T, cond, cap, s.VDD, s.VSS, phys)
        s.DL = DL
        s.cond, s.cap = cond, cap; s.c = swsim3.Chip(nl, cap=cap, delay=DL, cond=cond); s.iters = iters; s.un = 0; s.moving = collections.Counter(); s.rom = rom_from_bits(os.path.join(P, "chip", "rom", "rom_bits.npy")); s.q = 0; s.n = 0
    def dev(s, x, y, ty=None, r=3):
        t = min((t for t in s.T if ty is None or t["type"] == ty), key=lambda u: (u["x"] - x) ** 2 + (u["y"] - y) ** 2)
        if math.hypot(t["x"] - x, t["y"] - y) > r: raise SystemExit(f"no device at ({x},{y})")
        return t
    def sig(s, t): return [n for n in (t["s"], t["d"]) if n not in s.VDD and n not in s.VSS][0]
    def row(s, r):
        y = 1549 + 62.57 * (r - 3)
        for t in s.T:
            if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - y) < 6 and (t["s"] in s.VDD) != (t["d"] in s.VDD): return s.sig(t), t["g"]
    def net(s, spec):                                    # "x/y/g" or a net number
        return s.dev(*map(float, spec.split("/")[:2]))[spec.split("/")[2]] if "/" in spec else int(spec)
    def quarter(s):                                      # q0 = K high with S rising
        s.c.drive(s.K, 1 - s.q % 2); ok = s.c.settle(s.iters)
        if not ok: s.un += 1; s.moving.update(s.c.pending())
        s.q = (s.q + 1) % 4; s.n += s.q == 0
    def cycle(s):
        for _ in range(4): s.quarter()
    def get(s, n): return s.c.get(n)
    def boot(s, acl=6):
        s.c.drive(s.ACL, 1)
        for _ in range(acl): s.cycle()
        for h in range(4):
            if s.get(s.S) == 0 and s.get(s.R) == 0: break
            s.quarter()
        s.q = 0; s.n = 0; s.c.drive(s.ACL, 0)
    def pc(s): return sum((s.get(o) or 0) << k for k, (o, x) in enumerate(s.PG)), sum((1 - (s.get(o) or 0)) << k for k, (o, x) in enumerate(s.PL))
    def addr(s):                                         # the address as the program counts it: half = NOT row 6, page = rows 9-18, step = NOT rows 23-38
        g, l = s.pc(); return ((g >> 4 ^ 1) << 10) | (g & 15) << 6 | l
    def ir(s): return sum((s.get(r["X"]) or 0) << k for k, r in enumerate(s.IR))
    def romb(s, pg, pl): a = pg << 6 | pl; return int(s.rom[a if a < 0x700 else 0x700 | (a & 63)])
    def save(s, f): np.savez(f, st=s.c.state(), nets=s.c.net, q=s.q, n=s.n)
    def load(s, f):
        z = np.load(f); m = {int(v): i for i, v in enumerate(z["nets"])}; cur = s.c.state(); st = np.array([z["st"][m[int(v)]] if int(v) in m else cur[i] for i, v in enumerate(s.c.net)], np.uint8); s.c.drive(s.ACL, 0); s.c.set_state(st); s.q, s.n = int(z["q"]), int(z["n"])
    def why(s, n, depth=1, seen=None, ind=0, lab={}):
        """conducting paths from the net to the rails right now"""
        f = lambda k: lab.get(k, s.nm.get(k, str(k))); by = s.__dict__.setdefault("by", None)
        if by is None:
            by = s.by = collections.defaultdict(list)
            for t in s.T: by[t["s"]].append(t); by[t["d"]].append(t)
        on = lambda t: s.get(t["g"]) == (1 if t["type"] == "n" else 0); prev = {n: None}; Q = collections.deque([n]); ends = []
        while Q:
            m = Q.popleft()
            for t in by[m]:
                if not on(t): continue
                o = t["d"] if t["s"] == m else t["s"]
                if o in prev: continue
                prev[o] = (m, t)
                if o in s.VDD or o in s.VSS: ends.append(o)
                else: Q.append(o)
        print("  " * ind + f"net {f(n)} = {s.get(n)}; group of {len(prev)} nets, supplies: {[f(e) for e in ends]}"); gates = []
        for e in ends[:4]:
            p = []; m = e
            while prev[m]: k, t = prev[m]; p.append(f"{t['type']}({t['x']:.0f},{t['y']:.0f}) g {f(t['g'])}={s.get(t['g'])}"); gates.append(t["g"]); m = k
            print("  " * ind + f"   {f(e)} <- " + " <- ".join(p))
        seen = seen if seen is not None else {n}
        if depth > 1:
            for g in dict.fromkeys(gates):
                if g not in seen and g not in s.VDD and g not in s.VSS: seen.add(g); s.why(g, depth - 1, seen, ind + 1, lab)
