import json, numpy as np
O = json.load(open("D:/kb1013vk1-2/chip/overrides_chip.json")); gpM, gM, gpD, gD = (np.load(q, mmap_mode="r") for q in ("gpieceM.npy", "gnetM.npy", "gpieceD.npy", "gnetD.npy")); nm = {int(k): v["name"] for k, v in json.load(open("chip_netlist.json"))["nets"].items() if v.get("name")}
n = "23 Dec: long gate between two different strips (power key / output driver)"; b = "23 Dec: contact and its own strip"; A, J, rm = [], [], []
def show(L, x, y): z, g = (gpM, gM) if L == "M" else (gpD, gD); q = np.asarray(z[y - 1:y + 2, x - 1:x + 2]).ravel(); q = q[q > 0]; k = int(g[y, x]); return f"{L}({x},{y}) piece {int(np.bincount(q).argmax()) if len(q) else 0} net {nm.get(k, k)}"
def near(x, y, note=None): return [e for e in O["add_transistors"] if abs(e["x"] - x) < 1 and abs(e["y"] - y) < 1]
# entries whose points the builder refuses: replaced by points on the metal of the contact column
fix = {(4112.5, 703.5): dict(d=["M", 4135, 725]), (4784.5, 706.5): dict(d=["M", 4807, 725]), (5411.5, 709.0): dict(s=["M", 5389, 725]), (6633.0, 713.5): dict(s=["M", 6633, 692]), (7028.5, 736.5): dict(s=["M", 7020, 716]), (2723, 700): dict(d=["M", 2745, 716]), (3395.5, 701.0): dict(d=["M", 3417, 719]), (6633.0, 759.5): dict(s=["M", 6640, 738], d=["M", 6623, 782]), (7028.0, 782.0): dict(s=["M", 7028, 760]),
       (3438.5, 1266): dict(s=["D", 3430, 1230], d=["D", 3448, 1258]), (1865, 3793.5): dict(s=["D", 1855, 3802], d=["D", 1856, 3782])}
for (x, y), r in fix.items():
    e = near(x, y); assert e, (x, y); e = dict(e[-1]); e.update(r); A.append(e); print((x, y), e["type"], [show(*e[k]) for k in "gsd" if e[k][0] in "MD"])
rm += [["add_transistors", json.dumps({"x": x})[1:-1] + ", " + json.dumps({"y": y})[1:-1]] for (x, y) in fix]; rm += [["add_transistors", '["H", 1540, 1404]'], ["add_transistors", '["H", 1849, 1480]'], ["side_ties", "[6545.5, 1162.5"], ["side_ties", "[7071.5, 5159.5, \"s\""], ["side_ties", "[7071, 5341.5, \"s\""], ["side_ties", "[7072, 5296.5, \"s\""], ["joins", '["S", 7371, 940'], ["joins", '["D", 6545, 1139, "D", 6546, 1170']]
J += [["D", 7363, 1049, "M", 7376, 916, b], ["S", 3311, 957, "M", 3308, 944, b], ["D", 6546, 1168, "D", 6545, 1191, "23 Dec: one strip under a speck of dirt (mirror of the cell on the left)"], ["M", 6128, 828, "M", 6150, 866, "23 Dec: gate bar of the pad driver, the metal is damaged there (same gate as the n half (6418,789))"], ["D", 4604, 861, "M", 4477, 949, b], ["D", 6331, 890, "M", 6231, 956, b]]
for x1, y1, x2, y2 in ((2447, 747, 2444, 684), (3040, 739, 3046, 684), (3123, 738, 3116, 688), (3712, 740, 3718, 683), (3795, 739, 3788, 683), (4384, 741, 4390, 683), (4467, 740, 4460, 683), (5056, 744, 5062, 694), (5139, 741, 5132, 694), (5729, 744, 5734, 695), (5811, 744, 5804, 696), (6400, 745, 6407, 683), (6485, 742, 6478, 696)): J.append(["D", x1, y1, "M", x2, y2, "23 Dec: long contact of the pad driver and its strip"])
T = [[7071.5, 5159.5, "s", "D", 7058, 5159, b], [7071, 5341.5, "s", "D", 7058, 5341, b], [7072, 5296.5, "s", "D", 7058, 5296, b]]
for j in J: print(show(*j[:3]) if j[0] in "MD" else j[:3], "--", show(*j[3:6]) if j[3] in "MD" else j[3:6])
for t in T: print(t[:3], show(*t[3:6]))
json.dump(dict(remove=rm, add_transistors=A, joins=J, side_ties=T), open("../out/spec114a.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
