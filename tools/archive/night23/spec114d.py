import numpy as np, json
gpM, gM, gpD, gD = (np.load(q, mmap_mode="r") for q in ("gpieceM.npy", "gnetM.npy", "gpieceD.npy", "gnetD.npy")); nm = {int(k): v["name"] for k, v in json.load(open("chip_netlist.json"))["nets"].items() if v.get("name")}
def pt(L, piece, x, y, r=60):                     # nearest pixel of the piece, one step inside
    g = gpM if L == "M" else gpD; x0, y0 = max(0, x - r), max(0, y - r); q = np.asarray(g[y0:y + r, x0:x + r]) == piece; e = q.copy(); e[1:-1, 1:-1] &= q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
    ys, xs = np.nonzero(e if e.any() else q); k = int(np.argmin(np.hypot(xs + x0 - x, ys + y0 - y))); X, Y = int(xs[k]) + x0, int(ys[k]) + y0; n = int((gM if L == "M" else gD)[Y, X]); return [L, X, Y], nm.get(n, n)
J = []
def join(a, b, note): (p, n), (q, m) = pt(*a), pt(*b); print(p, n, "--", q, m, note); J.append(p + q + [note])
join(("M", 400020, 6050, 886), ("M", 500031, 6122, 887), "23 Dec: ground line of the output drivers, the metal is damaged at x 6062-6113")
join(("M", 500027, 6930, 760), ("M", 500029, 6912, 846), "23 Dec: middle contact of the pad drivers = supply")
join(("M", 500016, 6743, 676), ("M", 500017, 6784, 676), "23 Dec: line along the top edge to the right side pads (bare metal)")
join(("M", 500017, 6784, 676), ("M", 500018, 6862, 676), "23 Dec: line along the top edge to the right side pads (bare metal)")
join(("M", 500018, 6924, 676), ("M", 500019, 6924, 676), "23 Dec: line along the top edge to the right side pads (bare metal)")
join(("M", 500019, 7087, 676), ("M", 600007, 7092, 676), "23 Dec: line along the top edge to the right side pads (bare metal)")
join(("M", 600007, 7112, 676), ("M", 600008, 7117, 676), "23 Dec: line along the top edge to the right side pads (bare metal)")
join(("M", 600008, 8111, 688), ("M", 700002, 8116, 686), "23 Dec: line along the top edge to the right side pads")
join(("M", 500015, 6668, 666), ("M", 600006, 7263, 660), "23 Dec: line along the top edge to the right side pads (bare metal)")
join(("M", 600006, 8111, 664), ("M", 700006, 8116, 666), "23 Dec: line along the top edge to the right side pads")
json.dump(dict(joins=J), open("../out/spec114d.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
