"""mkfix.py : builds the correction packet out/fix112d.json (joins contact-strip, new gates, gatewin, ...) from lists read off the sheets; terminals are looked up on the strips of the no-metal photo"""
import json, numpy as np, pickle, collections, math, sys
nl = json.load(open("chip_netlist.json")); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
gD = np.load("gcompD.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); rM = np.load("gpieceM.npy", mmap_mode="r"); S1 = np.load("strips.npy", mmap_mode="r"); S2 = np.load("strips_hi.npy", mmap_mode="r"); H, W = gD.shape
st1 = np.load("strips_info.npz")["st"]; st2 = np.load("strips_hi_info.npz")["st"]
D = pickle.load(open("egraph.pkl", "rb")); E = np.asarray(D["E"]); rem = np.asarray(D["removed"]); clink = np.isin(E[:, 2].astype(int), (0, 8, 9))
NOTE = "23 Dec: "
FORCE = {(5574.5, 1227.0, 0, -1): (5574, 1217, "strip", "S")}
def solid(g, x, y):
    q = np.asarray(g[y - 1:y + 2, x - 1:x + 2]); return q.shape == (3, 3) and q[1, 1] > 0 and (q == q[1, 1]).sum() >= 6
def on_strip(x, y, dx, dy, reach=17, half=70, lab=None):
    """strip met from (x, y) in the direction (dx, dy): a pixel of a diffusion piece on it, close to the gate"""
    if (round(x, 1), round(y, 1), dx, dy) in FORCE: return FORCE[(round(x, 1), round(y, 1), dx, dy)]
    for S, st in ((S1, st1), (S2, st2)):
        x0, y0 = int(round(x)), int(round(y)); own = int(S[y0, x0]); votes = collections.Counter()
        for off in (-2, 0, 2, -4, 4):
            dark = own == 0
            for k in range(1, reach + 1):
                xx, yy = x0 + dx * k + (off if dy else 0), y0 + dy * k + (off if dx else 0); v = int(S[yy, xx])
                if v == own and own: continue
                if v == 0: dark = True; continue
                if dark and st[v, 4] >= 12: votes[v] += 1; break
        for v, c in votes.most_common(3):
            if c < 2 and abs(sum(votes.values())) > 2: continue
            a, b, e, f = max(0, y0 - half), min(H, y0 + half), max(0, x0 - half), min(W, x0 + half); s = np.asarray(S[a:b, e:f]) == v; d = np.asarray(gD[a:b, e:f]); m = s & (d > 0)
            # only the half plane beyond the gate
            yy, xx = np.nonzero(m); keep = (xx + e - x0) * dx + (yy + f * 0 + a - y0) * dy > 2; yy, xx = yy[keep], xx[keep]
            if not len(xx):
                yy, xx = np.nonzero(s); keep = (xx + e - x0) * dx + (yy + a - y0) * dy > 2; yy, xx = yy[keep], xx[keep]
                dd = (xx + e - x) ** 2 + (yy + a - y) ** 2
                for i in np.argsort(dd)[:600]:
                    X, Y = int(xx[i] + e), int(yy[i] + a)
                    if (np.asarray(S[Y - 1:Y + 2, X - 1:X + 2]) == v).all(): return X, Y, "strip", ("S" if S is S1 else "H")
                continue
            o = np.argsort((xx + e - x) ** 2 + (yy + a - y) ** 2)
            for i in o[:400]:
                X, Y = int(xx[i] + e), int(yy[i] + a)
                if solid(gD, X, Y): return X, Y, gid.get(int(gD[Y, X]), -1)
            i = o[0]; return int(xx[i] + e), int(yy[i] + a), gid.get(int(d[yy[i], xx[i]]), -1)
    return None
def metal_at(x, y, r=7):
    x0, y0 = int(round(x)), int(round(y))
    if solid(rM, x0, y0) and gM[y0, x0] < 0: return x0, y0, -2          # a line that was in no net at all
    q = np.asarray(gM[y0 - r:y0 + r + 1, x0 - r:x0 + r + 1]); yy, xx = np.nonzero(q > 0)
    if not len(xx): return None
    o = np.argsort((xx - r) ** 2 + (yy - r) ** 2)
    for i in o[:60]:
        X, Y = int(xx[i] + x0 - r), int(yy[i] + y0 - r)
        if solid(gM, X, Y): return X, Y, gid.get(int(gM[Y, X]), -1)
    i = o[0]; return int(xx[i] + x0 - r), int(yy[i] + y0 - r), gid.get(int(q[yy[i], xx[i]]), -1)
fix = collections.defaultdict(list)
# ---------------------------------------------------------------- contacts whose strip end was lost
J = json.load(open("../out/acj.json")); extra = [(4788, 974, "u"), (6458, 981, "u"), (7085, 916, "d"), (3478, 1061, "u"), (6401, 1073, "u"), (3061, 1338, "u"), (6567, 1278, "d"), (1464, 1580, "r"), (1461, 2220, "r"), (1943, 1716, "u"), (2000, 1716, "u"), (2023, 1716, "u"), (6881, 1692, "u"), (9004, 1720, "d"), (4502, 2782, "d"), (3177, 3486, "d"), (5748, 3622, "d"), (2765, 4099, "d"), (1318, 4817, "r"), (2223, 6122, "u"), (2024, 6614, "d"), (7876, 6466, "d"), (2330, 2322, "r")]
dirs = dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)); items = []
for q in J:
    if (round(q["x"]), round(q["y"])) == (3038, 3064): continue
    for d, a, k, n, c in q["sides"]:
        if n is not None and n != q["metal"]: items.append((q["x"], q["y"], d))
for x, y, d in extra: items.append((float(x), float(y), d))
bad = 0
for x, y, d in items:
    s = on_strip(x, y, *dirs[d], reach=22 if (round(x), round(y)) in ((4502, 2782), (3478, 1061), (6401, 1073)) else 17); m = metal_at(x, y)
    if s is None or m is None: print("join: nothing", (x, y, d), s, m); bad += 1; continue
    if s[2] == m[2] and s[2] >= 0: print("join: already one net", (x, y, d), s[2]); continue
    fix["joins"].append(["M", m[0], m[1], "D", s[0], s[1], NOTE + "contact and the strip across its frame (strip check)"])
print("contact joins", len(fix["joins"]), "failed", bad)
# ---------------------------------------------------------------- gates nobody had
n_ = """4333.5,1249.5 lr|5502,1255 lr|5192.5,1273 lr|7256,1262 lr|1523,2972 ud|1571,2901 ud|1592,3261.5 ud|1590,3845.5 ud|1519,4141 ud|1624,4586 ud|1853.5,4555.5 ud|1902.5,4566 lr|1623,4912 ud|1622,5216.5 ud|1646.5,5197 ud|1960,5226.5 ud|1621,5542 ud|1850,5574.5 ud|1897,5562.5 lr|1620,5846.5 ud|1619,5909.5 ud|1957.5,5857 ud|1618,6172.5 ud|1643,6191.5 ud|1847.5,6205 ud|1617,6477 ud|1642,6458 ud|1682,6445.5 lr|1847,6446.5 ud|1640.5,6822 ud|1681,6832.5 lr|7561.5,5417 ud|7653,5417.5 ud|8508,4692.5 ud|9020,4688 ud|9020,4357.5 lr|9020,4449 lr|9016.5,3984 lr|7560.5,6554.5 lr|6627,6915.5 lr|7404,1626 lr|1847.5,5844 lr|8863.5,2303.5 lr"""
p_ = """5574.5,1227 ud|3611.5,921.5 lr|5319,1045.5 lr|2428,1078 lr|3596.5,1082.5 lr|5018.5,1251 lr|9027,1448.5 ud|6831.5,2762.5 lr|7529,1106 ud|9003,1269.5 lr|2646.5,2913.5 ud|2646.5,2997.5 ud|2646.5,2871.5 ud|2933,2956.5 ud|3857.5,2855.5 ud|4641.5,2880 ud|2645.5,3062.5 ud|3038,3064 ud|3325,3040.5 ud|3430,3065.5 ud|3786.5,3112.5 ud|4108.5,3044 ud|4144,3068.5 ud|4178.5,3091.5 ud|4214,3004 ud|4249,3044.5 ud|4928.5,3007 ud|5320,3073.5 ud|5390,3009 ud|5390,3074 ud|5746.5,3120.5 ud|6139,3099.5 ud|6209,3053 ud|4156,3364 ud|6112,3372 ud|3553,3487.5 lr|5577,3622 lr|3676.5,3761 ud|4734.5,3834.5 lr|5917.5,3793 lr|2982.5,3986 lr|7555,3959.5 lr|5188,4302.5 lr|4823.5,4483 lr|5562.5,4394.5 ud|2537,4518.5 ud|4004,4592.5 lr|4004,4617 lr|6643,4559 lr|1678.5,5357 lr|1401,5573 ud|1401,5596 ud|2008.5,5689 lr|8027.5,5634.5 lr|8027.5,5680 lr|7695.5,5849 ud|1398,6359.5 ud|1568.5,6302 lr|7626.5,6486.5 lr|7626.5,6555 lr|7833,6043.5 lr|1571,5671.5 lr|1674.5,6683.5 lr|8073,5589 lr|8050,5589 lr|6834.5,2250 ud|6578.5,3511.5 lr|5622.5,3598.5 lr|6509.5,6917 lr|1617,6683.5 lr|2434.5,1215 ud|3312,1195.5 ud|5650,1204.5 ud|5942,1229 ud|7565.5,1262.5 lr|1826.5,1874 lr|9002,1875 lr|1590,3932 ud|6590,3597.5 ud|6533,3704.5 lr|6601,3705 lr|1864.5,6612.5 lr"""
REDO = [(7404, 1626), (1847.5, 5844), (2434.5, 1215), (3312, 1195.5), (5650, 1204.5), (5942, 1229), (7565.5, 1262.5), (1826.5, 1874), (9002, 1875), (1590, 3932), (6590, 3597.5), (6533, 3704.5), (6601, 3705), (1864.5, 6612.5)]
G_at = {(7404, 1626): (7404, 1655), (1848, 5844): (1848, 5828), (2434, 1215): (2452, 1216), (3312, 1196): (3335, 1196), (5650, 1204): (5670, 1205), (5942, 1229): (5971, 1230), (7566, 1262): (7565, 1345), (1826, 1874): (1826, 1850), (9002, 1875): (9002, 1856), (1590, 3932): (1590, 3915), (6590, 3598): (6610, 3594), (6533, 3704): (6512, 3711), (6601, 3705): (6572, 3711), (1864, 6612): (1864, 6592), (2646, 2872): (2673, 2871), (5577, 3622): (5566, 3622), (5188, 4302): (5200, 4302), (7696, 5849): (7695, 5831), (7626, 6486): (7611, 6487), (7626, 6555): (7611, 6555), (6834, 2250): (6847, 2250), (5622, 3598): (5600, 3598), (5918, 3793): (5895, 3793), (4734, 3834): (4737, 3842), (5192, 1273): (5205, 1273), (7560, 6554): (7572, 6554)}
T = nl["transistors"]; new = []
for typ, txt in (("n", n_), ("p", p_)):
    for q in txt.split("|"):
        c, ax = q.split(); x, y = (float(v) for v in c.split(",")); a, b = (("u", "d") if ax == "ud" else ("l", "r"))
        s, d = on_strip(x, y, *dirs[a]), on_strip(x, y, *dirs[b]); ga = [v for k, v in G_at.items() if abs(k[0] - x) < 1.6 and abs(k[1] - y) < 1.6]; g = metal_at(*(ga[0] if ga else (x, y)), r=9)
        near = [(t["id"], t["type"], t["x"], t["y"], f"{t['g']}:{t['s']}/{t['d']}", t["tile"]) for t in T if abs(t["x"] - x) < 14 and abs(t["y"] - y) < 10]
        flag = "" if s and d and g else "  <<<<< missing terminal"
        if s and d and s[2] == d[2] and s[2] != "strip" and s[2] >= 0: flag += "  <<<<< S==D"
        if s and d and g and g[2] in (s[2], d[2]) and g[2] >= 0: flag += "  (gate on own S/D now)"
        print(typ, (x, y), ax, "g", g, "s", s, "d", d, "near", near, flag); new.append((typ, x, y, ax, g, s, d))
        if not (s and d and g): continue
        ly = lambda q: q[3] if len(q) > 3 else "D"
        fix["add_transistors"].append(dict(x=x, y=y, type=typ, orient="v" if ax == "ud" else "h", g=["M", g[0], g[1]], s=[ly(s), s[0], s[1]], d=[ly(d), d[0], d[1]], note=NOTE + "gate window with ears, found by the strip check (second method)"))
        if (clink & ((E[:, 3] - x) ** 2 + (E[:, 4] - y) ** 2 <= 36)).any(): fix["gatewin"].append([x, y, 6, NOTE + "gate window (ears) read as a contact"])
# ---------------------------------------------------------------- the rest by hand
fix["joins"] += [["M", 3039, 1219, "D", 3040, 1231, NOTE + "contact and the short strip up to the gate below it"], ["M", 6512, 3711, "M", 6555, 3711, NOTE + "line across its gate window"],
                 ["M", 1590, 6302, "S", 1577, 6302, NOTE + "contact and the short strip up to the gate"]]
for x, y in REDO: fix["drop_transistors"].append([x, y, 2.5, NOTE + "gate metal was not read: added again with the right line"])
for x, y, r, w in [(5906.5, 1205.5, 2.5, "a metal line over its own strip, no window"), (9346, 516, 9, "dirt on the bond pad"), (1804, 3371.5, 2.5, "a metal line along the strip, no window"), (6044, 7105, 3, "chip edge"),
                   (9176.5, 5586.5, 3, "capacitor plate over the p+ edge (oscillator), no device"), (7582.5, 994.5, 3, "gap between contact squares"), (7582.5, 1040.5, 3, "gap between contact squares"),
                   (4624, 2880, 3, "end of the wide gate read twice"), (4657.5, 2879.5, 3, "end of the wide gate read twice"), (2663.5, 2871.5, 2, "middle of the wide gate, wrong strip"), (2664, 2877.5, 2, "middle of the wide gate, wrong strip")]:
    fix["drop_transistors"].append([x, y, r, NOTE + w])
fix["wires"] += [[2437, 1078.5, 3, NOTE + "edge of the gate window read as a gate"], [2417.5, 1080, 3, NOTE + "edge of the gate window read as a gate"]]
fix["cross"] += [[6520, 6912, 5, NOTE + "bright strip end under the metal, no contact: shorted the inverter's input to its output"], [4180, 3412, 6, NOTE + "storage capacitor of the RAM column latch read as a contact to VDD"]]
fix["joins"] += [["D", 8421, 5966, "D", 8446, 5966, NOTE + "strip under its storage capacitor"], ["D", 4180, 3400, "D", 4180, 3425, NOTE + "strip under the storage capacitor of the RAM column latch"]]
for x, y, sx, sy in [(4180, 3412, 4180, 3400), (4337, 3413, 4337, 3401), (8571.5, 5216, 8558, 5216), (8434, 5579.5, 8420, 5580), (8433.5, 5761.5, 8420, 5762), (8433, 5852.5, 8420, 5852), (8433, 5966, 8421, 5966), (8432.5, 6080.5, 8420, 6080), (8432.5, 6148.5, 8420, 6148), (8591, 3782, 8580, 3782)]:
    fix["caps"].append(["new", x, y, "p", ["M", round(x), round(y)], ["D", sx, sy], NOTE + "thin window inside the strip under the VDD line: storage capacitor"])
fix["caps"] += [["pt", 8955, 2424.5, 3, NOTE + "thin window inside the strip under the VDD line: storage capacitor"], ["pt", 8978, 2424, 3, NOTE + "thin window inside the strip under the VDD line: storage capacitor"]]
for x0, y0, x1, y1, w in [(1945, 5714, 1945, 5740, "register cell: the strip between two lines read as metal tied the cell's output to its neighbour line"), (1798, 1038, 1813, 1038, "one pixel wide false link: tied the inverter's gate to its output"),
                          (2227, 7075, 2227, 7150, "pad driver: the strip between the VDD contact column and the gate line read as metal (TEST line shorted to VDD)"), (1576, 6918, 1576, 6935, "strip between the gate and the output contact read as metal")]:
    fix["sub_cuts"].append(["M", x0, y0, x1, y1, NOTE + "false metal bridge (mneck.py): " + w])
# ---------------------------------------------------------------- the p+ strip along y ~3313-3331: every metal line with a window is a gate in series
f = lambda x: 3313 + (x - 2540) * (3330.5 - 3313) / (6716 - 2540)
row = []; X = 2469
while X < 6900:
    v = int(S1[int(round(f(X))), X])
    if v and (not row or row[-1] != v): row.append(v)
    X += 1
win = [k for k, v in enumerate(row) if st1[v][3] <= 6 and st1[v][4] < 240 and 0 < k < len(row) - 1 and st1[row[k - 1]][3] > st1[v][3] and st1[row[k + 1]][3] > st1[v][3]]
fix["drop_boxes"].append([2536, 3306, 6866, 3337, "p", NOTE + "row of series gates along the p+ strip: read again from the strips"]); n_row = 0
for k in win:
    a, b, w, h, _ = st1[row[k]]; cx, cy = a + (w - 1) / 2, b + (h - 1) / 2; g = metal_at(cx, cy, r=9); e = []
    for q, sg in ((row[k - 1], -1), (row[k + 1], 1)):
        a2, b2, w2, h2, _ = st1[q]; xx = (a - 7) if sg < 0 else (a + w + 6); yy = int(round(f(xx))); 
        for t_ in range(12):
            if (np.asarray(S1[yy - 1:yy + 2, xx - 1:xx + 2]) == q).all(): break
            xx += sg
        d_ = np.asarray(gD[yy - 1:yy + 2, xx - 1:xx + 2]); e.append(["D" if (d_ > 0).sum() >= 6 else "S", int(xx), int(yy)])
    if g is None: print("row: no metal", cx, cy); continue
    fix["add_transistors"].append(dict(x=float(cx), y=float(cy), type="p", orient="h", g=["M", g[0], g[1]], s=e[0], d=e[1], note=NOTE + "row of series gates along the p+ strip")); n_row += 1
print("row gates", n_row, "of", len(win))
json.dump(fix, open("../out/fix112d_auto.json", "w"), ensure_ascii=False, indent=1); print({k: len(v) for k, v in fix.items()})
