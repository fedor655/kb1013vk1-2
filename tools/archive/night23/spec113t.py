import json, numpy as np
lo, hi, gm = np.load("strips.npy", mmap_mode="r"), np.load("strips_hi.npy", mmap_mode="r"), np.load("gpieceM.npy", mmap_mode="r"); slo, shi = np.load("strips_info.npz")["st"], np.load("strips_hi_info.npz")["st"]
n = "23 Dec: real gate (bright window with ears), was missing"
def dev(x, y, ty, o, g, s, d, L=None): L = L or ("H" if ty == "n" else "S"); return dict(x=x, y=y, type=ty, orient=o, g=["M", *g], s=[L, *s], d=[L, *d], note=n)
A = [dev(1529.3, 1414.8, "n", "v", (1530, 1414), (1540, 1404), (1537, 1425)), dev(3386.3, 991, "n", "h", (3386, 991), (3376, 993), (3398, 989)), dev(1854.8, 1491.7, "n", "v", (1857, 1491), (1849, 1480), (1855, 1504)),
     dev(1617, 5725.5, "p", "v", (1616, 5729), (1613, 5716), (1616, 5736)), dev(7068, 6366, "p", "h", (7066, 6355), (7055, 6366), (7077, 6366)), dev(7068, 6389, "p", "h", (7067, 6398), (7055, 6389), (7084, 6389))]
def at(z, x, y): q = np.asarray(z[y - 1:y + 2, x - 1:x + 2]).ravel(); u, c = np.unique(q[q > 0], return_counts=True); return int(u[c.argmax()]) if len(u) else 0
for a in A:
    for k in "sd": z, st = (hi, shi) if a[k][0] == "H" else (lo, slo); v = at(z, *a[k][1:]); print((a["x"], a["y"], a["type"]), k, v, st[v].tolist())
    print("   metal", at(gm, *a["g"][1:]))
j = "23 Dec: contact and its own strip"
J = [["S", 4775, 1267, "M", 4774, 1250, j], ["S", 5886, 1272, "M", 5887, 1250, j], ["S", 1960, 5137, "M", 1988, 5135, j]]
for q in J: print(q[:3], at(lo, *q[1:3]), slo[at(lo, *q[1:3])].tolist(), "metal", at(gm, *q[4:6]))
json.dump(dict(add_transistors=A, joins=J), open("../out/spec113t.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
