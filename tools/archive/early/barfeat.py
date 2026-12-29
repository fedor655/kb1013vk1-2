# transistor-shape features: white bar inside a dark box spanning the chain width
import sys, json, numpy as np, cv2
P = sys.argv[1]
g = json.load(open(P + "/chip/rom/rom_grid.json")); ry = np.array(g["row_y_rot"]); ry[0] = 136
cx = np.array(g["chain_x_rot"])
rot = cv2.imread("work/rom_rot.png"); G = cv2.cvtColor(rot, cv2.COLOR_BGR2GRAY).astype(np.float32)
b = np.load("work/rom_bits_v3.npy"); m6 = np.load("work/rom_mins_v3.npy")
pr = np.load("work/rom_proffull.npy"); W = 6
dy = np.array([[pr[c, ry[r] - W:ry[r] + W + 1].argmin() - W for c in range(240)] for r in range(63)])
R, C = np.nonzero(b == 1); X = np.stack([np.ones_like(R), C, R, C * R, C * C, R * R], 1).astype(float)
coef = np.linalg.lstsq(X, dy[R, C], rcond=None)[0]
rr, cc = np.meshgrid(np.arange(63), np.arange(240), indexing="ij")
sh = np.round(coef[0] + coef[1] * cc + coef[2] * rr + coef[3] * cc * rr + coef[4] * cc * cc + coef[5] * rr * rr).astype(int)
mask = np.ones((63, 240), bool); mask[:, 16::30] = False
F = {k: np.zeros((63, 240)) for k in ("bar", "dark", "wide", "edgeL", "edgeR")}
for r in range(63):
    for c in range(240):
        y = int(ry[r] + sh[r, c]); x = int(round(cx[c]))
        p = G[y - 9:y + 10, x - 2:x + 3].mean(1)            # vertical profile, chain centre
        lo = p.min(); i0 = int(p.argmin())
        # bar: brightest point between the two darkest points separated by >=3 px
        order = np.argsort(p); a = order[0]
        bb = [k for k in order[1:] if abs(k - a) >= 3]
        b2 = bb[0] if bb else a
        i, j = sorted((a, b2))
        mid = p[i:j + 1].max() if j > i + 1 else p[a]
        F["bar"][r, c] = mid - max(p[a], p[b2]); F["dark"][r, c] = lo
        # width: darkness across the chain at the darkest row (+-1)
        yy = y - 9 + i0
        h = G[yy - 1:yy + 2, x - 9:x + 10].mean(0)
        F["edgeL"][r, c] = h[:6].min(); F["edgeR"][r, c] = h[-6:].min()
        F["wide"][r, c] = (h < 0.5 * (h.max() + lo)).sum()
np.save("work/rom_barfeat.npy", np.stack([F[k] for k in ("bar", "dark", "wide", "edgeL", "edgeR")]))
one = mask & (b == 1); zero = mask & (b == 0)
for k in F:
    print(f"{k:6s} ones p0/p1/p5/p50/p99: {np.percentile(F[k][one], [0, 1, 5, 50, 99]).round(0).tolist()}   zeros p1/p50/p99/p100: {np.percentile(F[k][zero], [1, 50, 99, 100]).round(0).tolist()}")
