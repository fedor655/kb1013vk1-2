"""colcheck.py <work> <netlist> [rows=21-38] [joins=out.json] : check the right clock column rows against the cell templates.
Row types (x columns: pass p ~8600 g=A, p ~8620 g=nB, p ~8640, p ~8688 chain, n ~8730, n ~8750 g=R, n ~8772 g=B):
  stage row (has p~8620):  IN  = p8640.g = n8730.g = R.sd ; N1 = p8620.sd\\A = p8640.sd ; X = p8640.sd = n8730.sd = pass.sd = chain.g ;
                           N2 = n8730.sd = n8772.sd\\G
  output row (no p~8620): XC = p8640.g = n8730.g = n8772.sd\\G = chain.g ; OUT = p8640.sd\\A = n8730.sd\\G
For every row the nets that the template says are one node are listed; split nodes get a suggested join
[L, x, y, L, x, y] between map points of the pieces (nearest pixel of each net to the transistor terminal)."""
import sys, os, json, collections
import numpy as np
work, nlp = sys.argv[1], sys.argv[2]
opt = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)
nl = json.load(open(nlp)); TT = nl["transistors"]
nm = {int(k): v.get("name") for k, v in nl["nets"].items()}
gM = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import globs
GL = globs.resolve(nl)
def glab(n): return GL.get(n)
deg = collections.Counter()
for t in TT:
    deg[t["s"]] += 1; deg[t["d"]] += 1; deg[t["g"]] += 1
rows = [1400.5, 1463.0] + [1549 + 62.57 * k for k in range(36)] + [3824.0, 3887.0, 3972.0, 4012.0, 4072.5, 4098.5, 4160.0, 4222.5, 4285.5, 4348.0]
r0, r1 = (int(v) for v in opt.get("rows", "1-48").split("-"))
T = [t for t in TT if 8570 <= t["x"] <= 8800 and 1150 <= t["y"] <= 4420]
COLS = {"pass": ("p", 8588, 8606), "pnb": ("p", 8608, 8626), "pin": ("p", 8630, 8650), "chain": (None, 8675, 8695),
        "nin": ("n", 8720, 8737), "nR": ("n", 8740, 8757), "nB": ("n", 8760, 8780)}

def point(net, x, y, rad=26):
    """nearest map pixel of `net` to (x, y): returns [L, x, y] or None"""
    best = None
    for L, g in (("M", gM), ("D", gD)):
        x0, y0 = int(x) - rad, int(y) - rad
        win = np.asarray(g[y0:y0 + 2 * rad + 1, x0:x0 + 2 * rad + 1])
        ys, xs = np.nonzero(win == net)
        if len(xs):
            d = (xs + x0 - x) ** 2 + (ys + y0 - y) ** 2; i = int(np.argmin(d))
            if best is None or d[i] < best[0]: best = (int(d[i]), [L, int(xs[i] + x0), int(ys[i] + y0)])
    return best[1] if best else None

used = set(); joins = []; report = []
for r, yr in enumerate(rows, 1):
    sel = [t for t in T if abs(t["y"] - yr) <= 31.3 and t["id"] not in used]
    for t in sel: used.add(t["id"])
    if not (r0 <= r <= r1): continue
    slot = {}
    for t in sel:
        for k, (ty, a, b) in COLS.items():
            if a <= t["x"] < b and (ty is None or t["type"] == ty):
                slot.setdefault(k, []).append(t)
    one = {k: v[0] for k, v in slot.items()}
    kind = "stage" if "pnb" in one else "out"
    groups = collections.defaultdict(list)          # node name -> [(net, transistor)]
    def sd(t): return [t["s"], t["d"]]
    def other(t, lab):                              # the S/D terminal that is not the global `lab`
        a = [n for n in sd(t) if glab(n) != lab]
        return a if len(a) == 1 else []
    notes = []
    if kind == "stage":
        if "pin" in one: groups["IN"].append((one["pin"]["g"], one["pin"]))
        if "nin" in one: groups["IN"].append((one["nin"]["g"], one["nin"]))
        if "nR" in one:
            for n in other(one["nR"], "G"): groups["IN"].append((n, one["nR"]))
        if "pnb" in one:
            o = other(one["pnb"], "A")
            for n in o: groups["N1"].append((n, one["pnb"]))
            if not o: notes.append("pnb not on A")
        if "pin" in one and "N1" in groups:
            a = [n for n in sd(one["pin"]) if n in [g for g, _ in groups["N1"]]]
            rest = [n for n in sd(one["pin"]) if n not in a]
            if a and rest: groups["X"].append((rest[0], one["pin"]))
            elif not a: notes.append(f"pin sd {sd(one['pin'])} not on N1")
        if "nB" in one:
            o = other(one["nB"], "G")
            for n in o: groups["N2"].append((n, one["nB"]))
        if "nin" in one and "N2" in groups:
            a = [n for n in sd(one["nin"]) if n in [g for g, _ in groups["N2"]]]
            rest = [n for n in sd(one["nin"]) if n not in a]
            if a and rest: groups["X"].append((rest[0], one["nin"]))
            elif not a: notes.append(f"nin sd {sd(one['nin'])} not on N2")
        if "chain" in one: groups["X"].append((one["chain"]["g"], one["chain"]))
        if "pass" in one and "X" in groups:
            xs_ = [g for g, _ in groups["X"]]
            a = [n for n in sd(one["pass"]) if n in xs_]
            if not a: notes.append(f"pass sd {sd(one['pass'])} not on X")
    else:
        for k in ("pin", "nin", "chain"):
            if k in one: groups["XC"].append((one[k]["g"], one[k]))
        if "nB" in one:
            for n in other(one["nB"], "G"): groups["XC"].append((n, one["nB"]))
        if "pin" in one:
            o = other(one["pin"], "A")
            for n in o: groups["OUT"].append((n, one["pin"]))
            if not o: notes.append("pin not on A")
        if "nin" in one:
            o = other(one["nin"], "G")
            for n in o: groups["OUT"].append((n, one["nin"]))
            if not o: notes.append("nin not on G")
    RAILS = {"stage": (("pnb", "A"), ("nB", "G"), ("nR", "G")), "out": (("pin", "A"), ("nin", "G"), ("nB", "G"))}[kind]
    for k, rail in RAILS:
        if k not in one: continue
        t = one[k]
        if rail not in (glab(t["s"]), glab(t["d"])):
            dn = [n for n in sd(t) if deg[n] <= 1]
            notes.append(f"{k} not on {rail} (sd {sd(t)})")
            if len(dn) == 1:
                pr = None
                for rad in (30, 60):
                    for rn in [n for n, l in GL.items() if l == rail]:
                        q = point(rn, t["x"], t["y"], rad)
                        if q and (pr is None or (q[1]-t["x"])**2 + (q[2]-t["y"])**2 < (pr[1]-t["x"])**2 + (pr[2]-t["y"])**2): pr = q
                    if pr: break
                pd = point(dn[0], t["x"], t["y"])
                if pr and pd: joins.append(pd + pr + [f"right column row {r} ({kind}): {k} terminal {dn[0]} dangling, template puts it on {rail}"])
    miss = [k for k in (("pass", "pnb", "pin", "nin", "nR", "nB") if kind == "stage" else ("pin", "nin", "nB")) if k not in one]
    line = f"r{r:02d} {kind:5s}"
    for g, mem in groups.items():
        nets = sorted(set(n for n, _ in mem))
        lab = ",".join(f"{n}{'*' if deg[n] <= 1 else ''}{'(' + glab(n) + ')' if glab(n) else ''}" for n in nets)
        line += f"  {g}={lab}"
        if len(nets) > 1:
            if any(glab(n) for n in nets): notes.append(f"{g} touches a global: {lab}")
            base = max(nets, key=lambda n: deg[n])
            tb = [t for n, t in mem if n == base][0]
            pb = point(base, tb["x"], tb["y"])
            for n in nets:
                if n == base: continue
                tn = [t for m, t in mem if m == n][0]
                pn = point(n, tn["x"], tn["y"])
                if pb and pn and not glab(n) and not glab(base):
                    joins.append(pb + pn + [f"right column row {r} ({kind}): node {g} split {base}/{n} (template)"])
                else:
                    notes.append(f"no join for {g} {base}/{n} (points {pb} {pn})")
    if miss: line += "  MISSING " + ",".join(miss)
    if notes: line += "  !! " + "; ".join(notes)
    print(line)
print(f"{len(joins)} joins suggested")
if "joins" in opt:
    json.dump(joins, open(opt["joins"], "w"), indent=0)
