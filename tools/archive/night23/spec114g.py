import numpy as np, json
gM, gD = (np.load(q, mmap_mode="r") for q in ("gnetM.npy", "gnetD.npy")); nl = json.load(open("simk.json")); T = nl["transistors"]; cn = json.load(open("chip_netlist.json")); nm = {int(k): v["name"] for k, v in cn["nets"].items() if v.get("name")}
C = {(t["x"], t["y"], t["type"]): t for t in cn["transistors"]}
def dev(x, y): return min(cn["transistors"], key=lambda t: (t["x"] - x) ** 2 + (t["y"] - y) ** 2)
def pt(net, x, y, r=160):
    best = None
    for L, g in (("M", gM), ("D", gD)):
        x0, y0 = max(0, x - r), max(0, y - r); q = np.asarray(g[y0:y + r, x0:x + r]) == net; e = q.copy(); e[2:-2, 2:-2] &= q[:-4, 2:-2] & q[4:, 2:-2] & q[2:-2, :-4] & q[2:-2, 4:]; q = e if e.any() else q
        if not q.any(): continue
        ys, xs = np.nonzero(q); d = np.hypot(xs + x0 - x, ys + y0 - y) + (0 if L == "M" else 40); k = int(np.argmin(d))
        if best is None or d[k] < best[0]: best = (float(d[k]), [L, int(xs[k]) + x0, int(ys[k]) + y0])
    return best[1] if best else None
J = []
def side(t, rail): return next(n for n in (t["s"], t["d"]) if nm.get(n) != rail)
def out(px, py, nx, ny, hp, hn, note, pn=None, nn=None):
    p, n = dev(px, py), dev(nx, ny); a = pn(p) if pn else side(p, "VDD"); b = nn(n) if nn else side(n, "VSS"); A, B = pt(a, *hp), pt(b, *hn); print((px, py), "net", a, A, "|", (nx, ny), "net", b, B); J.append(A + B + [note])
note = "23 Dec: both output keys end at the same bond pad (the bare metal of the pad is missing from the map)"
out(5456.5, 709, 5746, 787, (5479, 700), (5735, 690), note); out(1333, 2587, 1335, 2754, (1303, 2600), (1303, 2750), note); out(6633, 759.5, 6796, 790.5, (6623, 782), (6785, 735), note)
T1 = {t["g"] for t in T if nm.get(t["g"]) == "TEST"}
def inner(t):                                  # the side that is not the one shared with the series (test) transistor
    tc = lambda n: sum(n in (u["s"], u["d"]) for u in cn["transistors"]); return min((t["s"], t["d"]), key=tc)
for a in ((2262.5, 7049, 2551.5, 7036.5, (2285, 7060), (2530, 7060)), (2934.5, 7052, 2642.5, 7037, (2911, 7060), (2667, 7060)), (3026, 7052, 3315, 7039.5, (3048, 7060), (3292, 7060))):
    p, n = dev(*a[:2]), dev(*a[2:4]); print("   p sides", {k: [(u["x"], u["y"]) for u in cn["transistors"] if p[k] in (u["s"], u["d"])] for k in "sd"}, "n sides", {k: [(u["x"], u["y"]) for u in cn["transistors"] if n[k] in (u["s"], u["d"])] for k in "sd"}); out(*a, note, inner, inner)
t = dev(6633, 713.5); print("region", t["s"], t["d"], pt(t["s"], 6610, 725), pt(t["d"], 6610, 725)); J.append(pt(t["d"], 6610, 727) + ["M", 6640, 738, "23 Dec: middle contact of the pad drivers = supply, its area"])
json.dump(dict(joins=J), open("../out/spec114g.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
