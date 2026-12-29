import json, numpy as np
O = json.load(open("D:/kb1013vk1-2/chip/overrides_chip.json"))
lo, hi, gp, gm = np.load("strips.npy", mmap_mode="r"), np.load("strips_hi.npy", mmap_mode="r"), np.load("gpieceD.npy", mmap_mode="r"), np.load("gpieceM.npy", mmap_mode="r"); ilo = np.load("strips_info.npz")["st"]
n = "23 Dec: real gate (bright window with ears), was missing"
def dev(x, y, ty, o, g, s, d, note=n): return dict(x=x, y=y, type=ty, orient=o, g=["M", *g], s=["S", *s], d=["S", *d], note=note)
A = [dev(1577.7, 1147.5, "n", "v", (1577, 1149), (1588, 1136), (1579, 1158)), dev(1573.3, 2316.5, "n", "v", (1573, 2318), (1584, 2305), (1575, 2327)),
     dev(1553.8, 1425.7, "n", "h", (1554, 1426), (1537, 1425), (1570, 1425)), dev(1599.3, 1508, "n", "v", (1599, 1508), (1602, 1497), (1602, 1519)),
     dev(1644.5, 5828, "n", "v", (1645, 5829), (1646, 5817), (1655, 5839)), dev(1936.3, 5960.5, "p", "h", (1936, 5958), (1921, 5960), (1952, 5961)),
     dev(6535.3, 1184.5, "p", "h", (6535, 1185), (6525, 1190), (6545, 1191)), dev(4765.2, 1271.5, "p", "h", (4766, 1272), (4755, 1264), (4775, 1267)),
     dev(5896.3, 1276, "p", "h", (5895, 1276), (5886, 1272), (5906, 1269)), dev(5767.8, 4395.5, "p", "v", (5768, 4395), (5768, 4384), (5768, 4411)),
     dev(6860, 4377.5, "p", "v", (6860, 4377), (6860, 4365), (6860, 4393)), dev(6463.5, 791, "n", "h", (6463, 792), (6450, 788), (6480, 789)),
     dev(1519, 4205.7, "p", "v", (1519, 4206), (1521, 4195), (1521, 4216)), dev(1935.5, 5127.5, "p", "v", (1935, 5128), (1931, 5118), (1943, 5138)),
     dev(9112, 4541, "p", "h", (9111, 4541), (9096, 4541), (9129, 4541)), dev(3851, 6904, "n", "v", (3851, 6904), (3856, 6892), (3857, 6914)),
     dev(6539.5, 2931.4, "p", "h", (6539, 2931), (6526, 2931), (6553, 2932), "23 Dec: key of a RAM decoder output (was entered 5 px off, one side on its own window)"),
     dict(x=8881, y=6935, type="n", orient="v", g=["M", 8880, 6945], s=["S", 8911, 6955], d=["S", 8890, 6915], note="generator, slow inverter: L-shaped long n channel from the strip y 6915 to the VSS strip x 8911")]
def at(z, x, y): q = np.asarray(z[y - 1:y + 2, x - 1:x + 2]).ravel(); u, c = np.unique(q[q > 0], return_counts=True); return int(u[c.argmax()]) if len(u) else 0
for a in A:
    r = {k: (at(lo, *a[k][1:]), int(ilo[at(lo, *a[k][1:])][4]), at(hi, *a[k][1:]), at(gp, *a[k][1:]) % 100000) for k in "sd"}; print((a["x"], a["y"], a["type"]), r, "metal", at(gm, *a["g"][1:]))
rm = [["cross", json.dumps(e, ensure_ascii=False)[:22]] for e in O["cross"] if (round(e[0]), round(e[1])) in ((1802, 3938), (1802, 3939), (2158, 6724), (1536, 4195))]
gw = [[e[0], e[1], e[2], "23 Dec: no contact here; the two pieces are different strips"] for e in O["cross"] if (round(e[0]), round(e[1])) in ((1802, 3938), (1802, 3939), (2158, 6724), (1536, 4195))]
for e in O["add_transistors"]:
    if (abs(e["x"] - 8881) < 1 and abs(e["y"] - 6935) < 1) or (abs(e["x"] - 6534) < 1 and abs(e["y"] - 2931) < 1.5): rm.append(["add_transistors", json.dumps(e, ensure_ascii=False)[:60]]); print("old", e)
caps = [["pt", 1914, 2877, 3, "23 Dec: long window inside the big p+ plate = MOS capacitor of the line"], ["pt", 1912.5, 3241.5, 3, "23 Dec: long window inside the big p+ plate = MOS capacitor of the line"], ["pt", 2005.5, 6525, 3, "23 Dec: window inside a p+ area = MOS capacitor, like x 2032"]]
S = {"add_transistors": A, "gatewin": gw, "remove": rm, "caps": caps, "drop_transistors": [[7520.5, 7058.5, 4, "23 Dec: long VSS contact line to the guard ring, no gate"]]}
print("remove", rm); json.dump(S, open("../out/spec113s.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
