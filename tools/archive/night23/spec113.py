"""spec113.py : the packet of fixes for build t113, every point checked against the photos' maps -> out/spec113.json"""
import json, numpy as np
P = "D:/kb1013vk1-2/"; n = "23 Dec: "; dr = json.load(open(P + "chip/fixes_t113_draft.json", encoding="utf-8")); sp = {k: list(v) for k, v in dr.items()}
D = lambda pts, why: sp["drop_transistors"].extend([[x, y, 3, n + why] for x, y in pts])
# windows of the RAM decoder rows: grey squares between two windows
wp = json.load(open("../out/winprop.json")); notch = [(q["x"], q["y"]) for q in wp if 2600 < q["x"] < 6600 and 2820 <= q["y"] <= 2995 and q["ar"] and q["L"] < 158 and max(q["w"], q["h"]) <= 9 and str(q["tile"]).startswith("t2_")]
print("notch", len(notch)); have = {(round(e[0]), round(e[1])) for e in sp["drop_transistors"]}; D([p for p in notch if (round(p[0]), round(p[1])) not in have], "square between two windows of the RAM decoder row, no window")
D([(2984.5, 2915), (3089.5, 2892.5), (3089.5, 2917.5)], "end of a window (ear) read as a gate")
D([(2432, 920), (2452, 919), (3017, 922), (5308, 932), (5356, 932), (5302, 1090), (5360, 1090), (2983, 1082)], "the device sits on the strip beside the real window")
D([(1768, 6465.5)], "ear of the window (1768,6457)"); D([(5758, 6770), (7218, 6944)], "between two contact squares")
redo = [(2710, 1147.5, "p", "v", [2710, 1148], [2706, 1130], [2709, 1167]), (1752, 3373, "p", "h", [1752, 3373], [1735, 3368], [1768, 3372]), (4583.5, 4662.5, "p", "v", [4584, 4663], [4584, 4651], [4584, 4682])]
redo += [(x, y, "p", "h", [7072, round(y)], [7052, round(y)], [7084, round(y)]) for x, y in ((7071.5, 5159.5), (7072, 5296.5), (7071, 5318.5), (7071, 5341.5), (7071, 5364.5), (7070.5, 5592.5), (7068.5, 6116))]
new = [(2442.5, 917, "p", "h", [2443, 917], [2433, 924], [2453, 924]), (5299, 929, "p", "h", [5299, 929], [5289, 935], [5308, 935])]
D([(q[0], q[1]) for q in redo], "wrong axis, added again")
sp["add_transistors"] += [dict(x=q[0], y=q[1], type=q[2], orient=q[3], g=["M"] + q[4], s=["S"] + q[5], d=["S"] + q[6], note=n + "read again from the photos") for q in redo + new]
sp["caps"] = [["box", 3100, 3402, 6860, 3428, "p", n + "graded capacitors on the decoder outputs under VDD, the strip runs through"], ["box", 2536, 3306, 6866, 3337, "p", n + "graded capacitors of the decoder outputs, one continuous p+ strip"],
  ["box", 8518, 5500, 8536, 6215, "p", n + "windows inside the strip x ~8527 (VSS at both ends): capacitors of the output lines"], ["box", 8658, 4990, 8674, 5345, "p", n + "windows inside the strip x ~8666: capacitors of the output lines"]] + \
  [["pt", x, y, 3, n + "window inside a strip under the VDD line (no ears): capacitor"] for x, y in ((1923.5, 4016.5), (1946.5, 4016.5), (1970, 4016.5), (1989.5, 4731.5), (1986.5, 5359), (8435, 5511), (8434, 5693), (8432.5, 6216), (8572.5, 5079), (8572, 5352))] + \
  [["pt", 2426.5, 3914, 3, n + "long window at the edge of a p+ plate, field on the other side: capacitor of the line"], ["new", 2472, 3914, "p", ["M", 2472, 3914], ["S", 2472, 3926], n + "second plate of the same capacitor"]]
J = lambda a, b, why: sp.setdefault("joins", []).append(a + b + [n + why])
for x, y, *ys in ((3634, 3405, 3390), (3744, 3758, 3742), (4062, 4430, 4412), (6014, 6820, 6800), (3530, 6922, 6903), (4247, 3486, 3470, 3502)):
    for y2 in ys: J(["M", x, y], ["S", x, y2], "contact (was read as a gate)")
J(["M", 7695, 5831], ["M", 7695, 5866], "one metal line"); J(["M", 7615, 6487], ["M", 7640, 6488], "one metal line"); J(["M", 7611, 6555], ["M", 7645, 6556], "one metal line"); J(["D", 8421, 5966], ["S", 8446, 5966], "strip under the capacitor")
sp["remove"] += [["joins", '"D", 8421, 5966, "D", 8446, 5966']]
# checks
S = np.load("strips.npy", mmap_mode="r"); st = np.load("strips_info.npz")["st"]; A = np.load("strips_info.npz")["A"]; gM, gD = np.load("gpieceM.npy", mmap_mode="r"), np.load("gpieceD.npy", mmap_mode="r"); T = json.load(open("chip_netlist.json"))["transistors"]; X = np.array([(t["x"], t["y"]) for t in T])
Sh = np.load("strips_hi.npy", mmap_mode="r"); ih = np.load("strips_hi_info.npz"); sh, Ah = ih["st"], ih["A"]
# leaked at the lower level: the stricter map; the six keys of the column x ~7071: common strip on the left, VDD metal on the right
for e in sp["add_transistors"]:
    if (e["x"], e["y"]) in ((1875, 1181), (1873.5, 1454)): e["s"][0] = e["d"][0] = "H"
    if 7060 < e["x"] < 7080: e["s"] = ["S", 7045, e["s"][2]]; e["d"] = ["M", 7088, e["d"][2]]; e["g"] = ["M", 7072, e["g"][2]]
    if e["x"] == 7068.5: e["g"], e["s"] = ["M", 7069, 6093], ["S", 7048, 6093]
def at(L, x, y):
    if L == "H":
        v = np.asarray(Sh[y - 1:y + 2, x - 1:x + 2]).ravel(); v = v[v > 0]
        if len(v) < 4: return None
        k = int(np.bincount(v).argmax()); return f"strip_hi {k} {sh[k][:4].tolist()} px {sh[k][4]} A {Ah[k]:.0f}"
    if L == "S":
        v = np.asarray(S[y - 1:y + 2, x - 1:x + 2]).ravel(); v = v[v > 0]
        if len(v) < 4: return None
        k = int(np.bincount(v).argmax()); return f"strip {k} {st[k][:4].tolist()} px {st[k][4]} A {A[k]:.0f}"
    v = np.asarray((gM if L == "M" else gD)[y - 1:y + 2, x - 1:x + 2]).ravel(); v = v[v > 0]; return int(np.bincount(v).argmax()) if len(v) else None
bad = 0
for e in sp["joins"]:
    a, b = at(*e[:3]), at(*e[3:6])
    if a is None or b is None: print("JOIN nothing:", e, a, b); bad += 1
for e in sp["add_transistors"]:
    r = [at(*e[k]) for k in "gsd"]
    if None in r or r[1] == r[2]: print("ADD", e["x"], e["y"], r); bad += 1
for e in sp["caps"]:
    if e[0] == "new" and None in (at(*e[4]), at(*e[5])): print("CAP", e); bad += 1
    if e[0] == "pt" and np.hypot(*(X - e[1:3]).T).min() > e[3]: print("CAP no device", e); bad += 1
for e in sp["drop_transistors"]:
    k = (np.hypot(*(X - e[:2]).T) <= e[2]).sum()
    if k != 1: print("DROP", e[:3], "hits", k); bad += k > 1
for e in sp["retype"]:
    k = np.nonzero(np.hypot(*(X - e[:2]).T) <= e[2])[0]
    if len(k) != 1 or T[k[0]]["type"] == e[3]: print("RETYPE", e[:4], [T[i]["type"] for i in k])
for e in sp["drop_pieces"]:
    if at(*e[:3]) is None: print("PIECE nothing", e[:3])
json.dump(sp, open("../out/spec113.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print({k: len(v) for k, v in sp.items()}, "bad", bad)
