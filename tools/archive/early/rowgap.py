"""rowgap.py <work> <netlist> [x0=2400 x1=7100 ya=3286,3307 yb=3311,3350 minw=3 out=rowgap.json]: vertical metal wires of
the cell row cut at the diffusion band (y ~3305..3318).  Per column: the last metal pixel of a run ending in ya (above
the band) and the first of a run starting in yb (below), no metal between, different nets.  Columns with the same
(a, b) are grouped (width >= minw).  con = share of gap rows where the wire (group columns) is brighter on the metal
photo than both sides (3..7 px left / right of the group) by >= 12 luminance units: a lost wire over the band shows
as a bright stripe."""
import sys, os, json, collections
import numpy as np
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
work = a[0]; nl = json.load(open(a[1]))
M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); G = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
x0, x1 = int(opt.get("x0", 2400)), int(opt.get("x1", 7100))
ya = [int(v) for v in opt.get("ya", "3286,3307").split(",")]; yb = [int(v) for v in opt.get("yb", "3311,3350").split(",")]
minw = int(opt.get("minw", 3))
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
g, sd = collections.Counter(), collections.Counter()
for t in nl["transistors"]:
    g[t["g"]] += 1; sd[t["s"]] += 1; sd[t["d"]] += 1
Y0, Y1 = ya[0] - 2, yb[1] + 2
sub = np.asarray(M[Y0:Y1, x0:x1]); gm = np.asarray(G[Y0:Y1, x0 - 10:x1 + 10]).astype(np.float32)
lum = gm.mean(2) if gm.ndim == 3 else gm
cols = []
for j in range(sub.shape[1]):
    c = sub[:, j]; m = c >= 0
    # last metal row in ya with no metal after it until the first metal row in yb
    ia = [i for i in range(ya[0] - Y0, ya[1] - Y0 + 1) if m[i] and not m[i + 1]]
    if not ia: continue
    i_a = ia[-1]
    nxt = np.nonzero(m[i_a + 1:])[0]
    if not len(nxt): continue
    i_b = i_a + 1 + nxt[0]
    if not (yb[0] - Y0 <= i_b <= yb[1] - Y0): continue
    na, nb = int(c[i_a]), int(c[i_b])
    if na == nb: continue
    cols.append((x0 + j, na, nb, i_a + Y0, i_b + Y0))
groups = []
for c in cols:
    if groups and groups[-1]["a"] == c[1] and groups[-1]["b"] == c[2] and c[0] - groups[-1]["x1"] <= 1:
        gr = groups[-1]; gr["x1"] = c[0]; gr["ya"].append(c[3]); gr["yb"].append(c[4])
    else:
        groups.append(dict(x0=c[0], x1=c[0], a=c[1], b=c[2], ya=[c[3]], yb=[c[4]]))
res = []
for gr in groups:
    w = gr["x1"] - gr["x0"] + 1
    if w < minw: continue
    ga, gb = int(np.median(gr["ya"])), int(np.median(gr["yb"]))
    xs = slice(gr["x0"] - x0 + 10, gr["x1"] - x0 + 11)
    L = slice(max(0, gr["x0"] - x0 + 10 - 7), gr["x0"] - x0 + 10 - 2); R = slice(gr["x1"] - x0 + 10 + 3, gr["x1"] - x0 + 10 + 8)
    ok = n = 0
    for yy in range(ga + 1, gb):
        r = yy - Y0
        wv = lum[r, xs].mean(); lv = lum[r, L].mean(); rv = lum[r, R].mean()
        n += 1; ok += wv >= max(lv, rv) + 12
    con = ok / max(1, n)
    res.append(dict(x0=gr["x0"], x1=gr["x1"], w=w, a=gr["a"], b=gr["b"], ya=ga, yb=gb, gap=gb - ga - 1, con=round(con, 2),
                    ga=g[gr["a"]], sda=sd[gr["a"]], gb=g[gr["b"]], sdb=sd[gr["b"]],
                    na=names.get(gr["a"], ""), nb=names.get(gr["b"], "")))
res.sort(key=lambda r: -r["con"])
for r in res:
    print(f"x {r['x0']}-{r['x1']} (w {r['w']}) gap y {r['ya']+1}-{r['yb']-1} ({r['gap']} px) con {r['con']:.2f}: "
          f"{r['a']}{r['na']}[g{r['ga']} sd{r['sda']}] | {r['b']}{r['nb']}[g{r['gb']} sd{r['sdb']}]")
json.dump(res, open(opt.get("out", "rowgap.json"), "w"))
print(len(res), "groups ->", opt.get("out", "rowgap.json"))
