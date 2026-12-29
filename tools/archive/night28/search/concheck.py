"""concheck.py work out netlist : every window that the reader called a contact, but whose metal and silicon are not one wire in the finished netlist"""
import json, sys, collections, numpy as np
W, OUT, F = sys.argv[1:4]; tl = json.load(open(W + "/tiles/tiles.json")); tl = tl if isinstance(tl, list) else tl["tiles"]; nl = json.load(open(F, encoding="utf8")); T, C = nl["transistors"], nl["caps"]
gM = np.load(W + "/gnetM.npy", mmap_mode="r"); gD = np.load(W + "/gnetD.npy", mmap_mode="r"); P = np.array([(t["x"], t["y"]) for t in T] + [(c["x"], c["y"]) for c in C])
test = [(880, 400, 1720, 900), (880, 6780, 1330, 7400), (8150, 6850, 9500, 7400), (2040, 1900, 2220, 2440), (6950, 1900, 7230, 3120), (7080, 5040, 7460, 6590), (2210, 5380, 2370, 5780), (2250, 6080, 2400, 6440)]
ram, rom = (2590, 1440, 6560, 3110), (2430, 5010, 6830, 6480); inn = lambda x, y, r: r[0] <= x <= r[2] and r[1] <= y <= r[3]; cnt = collections.Counter(); bad = []; seen = set()
for t in tl:
    x0, y0 = t["ox"], t["oy"]; c = t["core"]
    for w in json.load(open(f"{W}/tiles/{t['id']}/netlist.json"))["windows"]:
        x, y = w["cx"] + x0, w["cy"] + y0
        if w["type"] in ("gate", "bar", "drop") or not (c[0] <= x < c[2] and c[1] <= y < c[3]): continue
        b = [w["x0"] + x0, w["y0"] + y0, w["x1"] + x0, w["y1"] + y0]; where = "test" if any(inn(x, y, r) for r in test) else "ram" if inn(x, y, ram) else "rom" if inn(x, y, rom) else ""
        m = np.asarray(gM[b[1]:b[3] + 1, b[0]:b[2] + 1]).ravel(); m = m[m >= 0]; r = 7; q = np.asarray(gD[max(0, b[1] - r):b[3] + r + 1, max(0, b[0] - r):b[2] + r + 1]).ravel(); q = q[q >= 0]; ms, ds = set(m.tolist()), set(q.tolist())
        k = "одна сеть" if ms & ds else "нет металла" if not ms else "нет кремния" if not ds else "разные"; dev = bool(((P[:, 0] >= b[0] - 3) & (P[:, 0] <= b[2] + 3) & (P[:, 1] >= b[1] - 3) & (P[:, 1] <= b[3] + 3)).any())
        cnt[(where, k, "на приборе" if dev else "")] += 1
        if k != "одна сеть" and where == "" and not dev: bad.append(dict(x=round(x, 1), y=round(y, 1), b=b, k=k, m=sorted(ms)[:4], d=sorted(ds)[:4], area=w["area"], tile=t["id"]))
for k, v in sorted(cnt.items()): print(k, v)
print("смотреть", len(bad)); json.dump(bad, open(OUT, "w"))
L = [w for w in bad if max(w["b"][2] - w["b"][0], w["b"][3] - w["b"][1]) >= 14]; print("длинных среди них", len(L)); 
for w in sorted(L, key=lambda w: (w["y"], w["x"])): print(w["x"], w["y"], w["b"][2] - w["b"][0] + 1, "x", w["b"][3] - w["b"][1] + 1, w["k"], "металл", w["m"], "кремний", w["d"])
