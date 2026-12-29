# template-correlation classification of ROM cells (shape-aware), find outliers
import sys, json, numpy as np
P = sys.argv[1]
g = json.load(open(P + "/chip/rom/rom_grid.json")); ry = np.array(g["row_y_rot"]); ry[0] = 136
cx = np.array(g["chain_x_rot"])
L = np.load("work/rom_L.npy").astype(np.float32); b = np.load("work/rom_bits_v2.npy"); m3 = np.load("work/rom_mins_v3.npy")
HY, HX = 11, 8
# per-cell local shift (same smooth fit as before)
pr = np.load("work/rom_proffull.npy"); W = 6
dy = np.array([[pr[c, ry[r] - W:ry[r] + W + 1].argmin() - W for c in range(240)] for r in range(63)])
R, C = np.nonzero(b == 1); X = np.stack([np.ones_like(R), C, R, C * R, C * C, R * R], 1).astype(float)
coef = np.linalg.lstsq(X, dy[R, C], rcond=None)[0]
rr, cc = np.meshgrid(np.arange(63), np.arange(240), indexing="ij")
sh = np.round(coef[0] + coef[1] * cc + coef[2] * rr + coef[3] * cc * rr + coef[4] * cc * cc + coef[5] * rr * rr).astype(int)
pat = np.zeros((63, 240, 2 * HY + 1, 2 * HX + 1), np.float32)
for r in range(63):
    for c in range(240):
        y = ry[r] + sh[r, c]; x = int(round(cx[c]))
        pat[r, c] = L[y - HY:y + HY + 1, x - HX:x + HX + 1]
np.save("work/rom_patches.npy", pat.astype(np.float16))
def ncc(a, t):
    a = a - a.mean(axis=(-1, -2), keepdims=True); t = t - t.mean()
    return (a * t).sum(axis=(-1, -2)) / (np.sqrt((a * a).sum(axis=(-1, -2))) * np.sqrt((t * t).sum()) + 1e-6)
mask = np.ones((63, 240), bool); mask[:, 16::30] = False
score = np.zeros((63, 240)); c1 = np.zeros((63, 240)); c0 = np.zeros((63, 240))
for gg in range(8):                       # per-group templates (illumination)
    sl = slice(30 * gg, 30 * gg + 30)
    pg = pat[:, sl]; bg = b[:, sl]; mg = mask[:, sl]
    t1 = np.median(pg[(bg == 1) & mg], 0); t0 = np.median(pg[(bg == 0) & mg], 0)
    c1[:, sl] = ncc(pg, t1); c0[:, sl] = ncc(pg, t0)
    # also absolute difference distance
score = c1 - c0
np.save("work/rom_tscore.npy", score)
v1 = score[(b == 1) & mask]; v0 = score[(b == 0) & mask]
print("score ones: min %.2f p1 %.2f median %.2f" % (v1.min(), np.percentile(v1, 1), np.median(v1)))
print("score zeros: max %.2f p99 %.2f median %.2f" % (v0.max(), np.percentile(v0, 99), np.median(v0)))
h, e = np.histogram(score[mask], bins=np.arange(-2, 2.01, 0.1)); print(" ".join(f"{e[i]:+.1f}:{h[i]}" for i in range(len(h)) if h[i]))
# outliers: ones with low score, zeros with high score
o1 = sorted([(score[r, c], r, c) for r, c in zip(*np.nonzero((b == 1) & mask))])[:25]
o0 = sorted([(-score[r, c], r, c) for r, c in zip(*np.nonzero((b == 0) & mask))])[:25]
print("weakest ones:"); print("  " + "; ".join(f"r{r:02X} c{c} g{c//30} j{c%30:02d} s={s:+.2f} min={m3[r,c]:.0f}" for s, r, c in o1))
print("strongest zeros:"); print("  " + "; ".join(f"r{r:02X} c{c} g{c//30} j{c%30:02d} s={-s:+.2f} min={m3[r,c]:.0f}" for s, r, c in o0))
