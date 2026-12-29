"""orient.py [nl.json] : independent check of the channel direction: the gate metal runs across the channel.  For every device the gate net's metal is looked for beyond the window
in the four directions; devices whose gate metal runs along S-D only are listed -> out/orient.json"""
import json, sys, numpy as np, collections
nl = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "chip_netlist.json")); T = nl["transistors"]; gm = np.load("gnetM.npy", mmap_mode="r"); S = np.load("strips.npy", mmap_mode="r"); st = np.load("strips_info.npz")["st"]; H, W = gm.shape
D = {}
import pickle
TR = pickle.load(open("egraph.pkl", "rb"))["TR"]; ori = {(round(t[0], 1), round(t[1], 1), t[2]): t[3] for t in TR}
out = []; cnt = collections.Counter()
for t in T:
    if t["tile"] == "ROM": continue
    x, y = t["x"], t["y"]; xi, yi = int(round(x)), int(round(y)); o = ori.get((round(x, 1), round(y, 1), t["type"]))
    q = np.asarray(S[yi - 2:yi + 3, xi - 2:xi + 3]).ravel(); q = q[q > 0]; w = h = 10
    if len(q):
        v = int(np.bincount(q).argmax())
        if st[v, 4] < 1500: w, h = int(st[v, 2]), int(st[v, 3])
    def side(dx, dy):
        r = (w / 2 if dx else h / 2) + 5; n = 0
        for s in range(0, 7):
            xx, yy = int(round(x + dx * (r + s))), int(round(y + dy * (r + s)))
            for off in (-2, 0, 2):
                a, b = (xx, yy + off) if dx else (xx + off, yy)
                if 0 <= a < W and 0 <= b < H and int(gm[b, a]) == t["g"]: n += 1
        return n / 21
    m = [side(-1, 0), side(1, 0), side(0, -1), side(0, 1)]; hor, ver = max(m[0], m[1]), max(m[2], m[3])
    # channel vertical (S/D above/below) -> metal should run left/right
    along, across = (ver, hor) if o == "v" else (hor, ver)
    k = "ok" if across >= .5 and along < .5 else "both" if across >= .5 else "wrong" if along >= .5 else "none"
    cnt[(o, k)] += 1
    out.append(dict(x=x, y=y, type=t["type"], g=t["g"], s=t["s"], d=t["d"], o=o, k=k, w=w, h=h, m=[round(z, 2) for z in m], tile=t["tile"]))
json.dump(out, open("../out/orient.json", "w")); print(cnt)
