"""spec113e.py : contacts without a link, supply line of the RAM column decoder, windows without a device -> out/spec113e.json"""
import json, numpy as np, collections, sys
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import strips
from scipy.spatial import cKDTree
lo, hi, ilo, ihi, flo, fhi = strips.load_maps("."); gp = np.load("gpieceM.npy", mmap_mode="r"); n = "23 Dec: "; J = []; A = []
# a) contacts confirmed by eye (indices into out/ctsel.json) with the side of the strip
C = {0: "d", 1: "r", 2: "u", 3: "u", 4: "d", 5: "d", 6: "u", 7: "d", 8: "u", 9: "u", 10: "d", 11: "u", 13: "d", 15: "d", 16: "r", 18: "l", 20: "r", 21: "u", 22: "r", 24: "r", 26: "r", 29: "d", 30: "u", 31: "d", 32: "u", 33: "u", 34: "u", 36: "d", 39: "u", 41: "u", 45: "r", 46: "u", 47: "u", 49: "u", 50: "u", 51: "u", 52: "u", 54: "u", 55: "u", 56: "u", 57: "u", 58: "u", 59: "u", 60: "u", 61: "u", 62: "u", 63: "u", 64: "u", 65: "u", 66: "u", 67: "u", 69: "d", 70: "l", 71: "d", 72: "d", 73: "u", 78: "l", 79: "d", 80: "u", 81: "r", 83: "u", 85: "d", 86: "r", 87: "r", 88: "l", 92: "r", 95: "l", 96: "r", 98: "r", 101: "d", 103: "d", 104: "d", 105: "r", 106: "r", 110: "u", 112: "r", 113: "d", 116: "r", 118: "d", 120: "r", 35: "d", 37: "d", 38: "d"}
S = json.load(open("../out/ctsel.json"))
def lab(k, x, y):
    M = (lo, hi)[k]; q = np.asarray(M[y - 1:y + 2, x - 1:x + 2]).ravel(); q = q[q > 0]; return int(np.bincount(q).argmax()) if len(q) >= 4 else None
def mpt(x, y):
    for r in range(0, 9):
        for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
            q = np.asarray(gp[y + dy - 1:y + dy + 2, x + dx - 1:x + dx + 2]).ravel(); q = q[q > 0]
            if len(q) >= 6: return x + dx, y + dy
for i, s in C.items():
    o = S[i]; v = o["sides"][s]; dx, dy = dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0))[s]; x, y = int(round(o["x"])), int(round(o["y"])); p = None
    for k in range(int(max(o["w"], o["h"]) / 2) + 1, int(max(o["w"], o["h"]) / 2) + 16):
        for off in (0, 2, -2, 4, -4):
            xx, yy = x + dx * k + (off if dy else 0), y + dy * k + (off if dx else 0)
            if lab(v["map"], xx, yy) == v["lab"]: p = (xx, yy); break
        if p: break
    m = mpt(x, y)
    if p is None or m is None: print("no point", i, (x, y), s, v, m); continue
    J.append(["M", m[0], m[1], "S" if v["map"] == 0 else "H", p[0], p[1], n + "contact square whose link to the strip was missed"])
print("contacts", len(J))
# b) the VDD line of the RAM column decoder: consecutive pieces
ch = [2000005, 2000008, 2000012, 2100011, 2100002, 2100007, 2200001, 2200012, 2200005, 2200013, 2200009, 2300046, 2300040]; box = np.asarray(gp[2760:2822, 2560:6690]); pts = {}
for c in ch: ys, xs = np.nonzero(box == c); pts[c] = np.c_[xs + 2560, ys + 2760]
def inside(c, q):
    """pixel of piece c near q whose 3x3 neighbourhood is all c"""
    P = pts[c]; d = np.abs(P - q).sum(1)
    for i in np.argsort(d)[:900]:
        x, y = P[i]; w = np.asarray(gp[y - 1:y + 2, x - 1:x + 2]).ravel()
        if (w == c).sum() >= 6: return int(x), int(y)
    x, y = P[d.argmin()]; return int(x), int(y)
for a, b in zip(ch, ch[1:]):
    t = cKDTree(pts[a]); d, i = t.query(pts[b]); m = int(d.argmin()); pa, pb = inside(a, pts[a][i[m]]), inside(b, pts[b][m]); print("  VDD", a, b, "gap", round(float(d[m]), 1), pa, pb); J.append(["M", *pa, "M", *pb, n + "RAM column decoder: one VDD line across the whole width"])
# c) windows of the decoder rows without a device
T = json.load(open("chip_netlist.json"))["transistors"]; kt = cKDTree([(t["x"], t["y"]) for t in T]); st = ilo["st"]; wn = []
for s in np.nonzero((st[:, 2] >= 14) & (st[:, 2] <= 26) & (st[:, 3] >= 5) & (st[:, 3] <= 10) & (ilo["L"] >= 145) & (st[:, 1] > 2815) & (st[:, 1] < 3000) & (st[:, 0] > 2590) & (st[:, 0] < 6620))[0]:
    a, b, w, h, ar = (int(q) for q in st[s]); x, y = a + w / 2 - .5, b + h / 2 - .5; wn.append((x, y, w, h, kt.query((x, y))[0]))
print("windows in the decoder rows", len(wn), "without a device", sum(q[4] > 5 for q in wn))
for x, y, w, h, d in wn:
    if d <= 5: continue
    xi, yi = int(round(x)), int(round(y)); u, dn = strips.beyond(lo, x, y, 0, -1, 20), strips.beyond(lo, x, y, 0, 1, 20)
    def pt(v, sg):
        for k in range(5, 30):
            if v and lab(0, xi, yi + sg * k) == v: return ["S", xi, yi + sg * (k + 1)]
    pu, pd = pt(u, -1), pt(dn, 1); m = mpt(xi, yi); B = [float(ilo["B"][v]) if v else None for v in (u, dn)]; ol = [float(ilo["olive"][v]) if v else None for v in (u, dn)]
    ty = "n" if any(o is not None and o > .15 for o in ol) else "p"; near = min(((abs(t["x"] - x) + abs(t["y"] - y)), t["type"], t["g"], t["s"], t["d"], t["x"], t["y"]) for t in T if abs(t["y"] - y) < 6)
    print("  window", (x, y), f"{w}x{h}", ty, pu, pd, "M", m, "field?", [bool(flo[v]) if v else None for v in (u, dn)], "nearest in the row", near)
    if pu and pd and m: A.append(dict(x=x, y=y, type=ty, orient="v", g=["M", *m], s=pu, d=pd, note=n + "window of the RAM column decoder without a device"))
json.dump(dict(joins=J, add_transistors=A), open("../out/spec113e.json", "w", encoding="utf-8"), ensure_ascii=False); print(len(J), "joins", len(A), "devices")
