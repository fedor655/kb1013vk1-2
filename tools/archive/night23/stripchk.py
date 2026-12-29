"""stripchk.py nl.json : is the strip one net on both sides of every removed false contact / false gate ("cross", "wires")?"""
import numpy as np, json, collections, sys
ov = json.load(open(r"D:/kb1013vk1-2/chip/overrides_chip.json", encoding="utf-8"))
gD = np.load("gcompD.npy", mmap_mode="r"); gid = json.load(open("egraph_gid.json"))
rg = json.load(open("../out/ring.json"))
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; cnt = collections.Counter()
for t in T:
    for k in "gsd": cnt[t[k]] += 1
def name(c): return None if c is None else gid.get(str(c), f"c{c}")
def pick(x, y, dx, dy, a, b):
    for k in range(a, b):
        for w in (0, -1, 1, -2, 2, -3, 3):
            v = int(gD[int(round(y + dy * k + dx * w)), int(round(x + dx * k + dy * w))])
            if v > 0: return v
for c in ov["cross"]:
    x, y = c[0], c[1]
    r = min(rg, key=lambda q: (q["x"] - x) ** 2 + (q["y"] - y) ** 2)
    if (r["x"] - x) ** 2 + (r["y"] - y) ** 2 > 9: print((x, y), "no ring record"); continue
    s = [r["top"][1], r["bottom"][1], r["left"][1], r["right"][1]]; w, h = r["w"], r["h"]
    ax = "V" if s[0] + s[1] > s[2] + s[3] else "H"
    a, b = (pick(x, y, 0, -1, h // 2 + 1, h // 2 + 16), pick(x, y, 0, 1, h // 2 + 1, h // 2 + 16)) if ax == "V" else (pick(x, y, -1, 0, w // 2 + 1, w // 2 + 16), pick(x, y, 1, 0, w // 2 + 1, w // 2 + 16))
    na, nb = name(a), name(b)
    print((x, y), f"{w}x{h}", ax, [int(q) for q in s], na, nb, "OK" if na == nb and na is not None else "*** DIFF", cnt.get(na), cnt.get(nb))
