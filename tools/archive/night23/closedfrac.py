"""closedfrac.py in.json out.json : for each piece {key, box, ...}: the share of its outline that meets the dark contour (L < 88) within 6 px going outwards"""
import numpy as np, json, sys, cv2
lo = np.load("strips.npy", mmap_mode="r"); gp = np.load("gpieceD.npy", mmap_mode="r"); H, W = min(lo.shape[0], gp.shape[0]), min(lo.shape[1], gp.shape[1])
tiles = {t["id"]: j for j, t in enumerate(json.load(open("tiles/tiles.json"))["tiles"])}; J = json.load(open(sys.argv[1])); R = 6
D8 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
for o in J:
    x0, y0, x1, y1 = o["box"]; x0, y0, x1, y1 = max(0, x0 - 10), max(0, y0 - 10), min(W, x1 + 11), min(H, y1 + 11); v = tiles[o["key"][0]] * 100000 + o["key"][2]
    m = np.asarray(gp[y0:y1, x0:x1]) == v; s = np.asarray(lo[y0:y1, x0:x1]) > 0
    n = d = 0; side = []
    for dx, dy in D8:
        nb = np.zeros(m.shape, bool)          # border pixels in this direction
        if dx == 1: nb[:, :-1] = m[:, :-1] & ~m[:, 1:]
        elif dx == -1: nb[:, 1:] = m[:, 1:] & ~m[:, :-1]
        elif dy == 1: nb[:-1] = m[:-1] & ~m[1:]
        else: nb[1:] = m[1:] & ~m[:-1]
        ys, xs = np.nonzero(nb); hit = np.zeros(len(ys), bool); alive = np.ones(len(ys), bool)
        for k in range(1, R + 1):
            yy, xx = np.clip(ys + dy * k, 0, m.shape[0] - 1), np.clip(xs + dx * k, 0, m.shape[1] - 1); alive &= ~m[yy, xx]; hit |= alive & ~s[yy, xx]
        n += len(ys); d += int(hit.sum()); side.append(round(float(hit.mean()), 2) if len(ys) else None)
    o["closed"] = round(d / max(1, n), 2); o["side"] = side
json.dump(J, open(sys.argv[2], "w")); c = np.array([o["closed"] for o in J]); print(np.histogram(c, bins=np.arange(0, 1.05, .1)))
