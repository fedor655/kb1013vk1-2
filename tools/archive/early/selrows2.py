import sys, json, numpy as np
work, gridf = sys.argv[1], sys.argv[2]
g = json.load(open(gridf)); cr = g["crossings"]
nm = np.load(work + "/full/nm.npy", mmap_mode="r")
def feat(x, y, hw=2, hh=6):
    x, y = int(round(x)), int(round(y))
    a = np.asarray(nm[y - hh:y + hh + 1, x - hw:x + hw + 1]).reshape(-1, 3).astype(float)
    b, gg, r = a[:, 0].mean(), a[:, 1].mean(), a[:, 2].mean()
    return gg - (r + b) / 2
F = np.zeros((240, 2))
for c in range(240):
    x, y = cr[0][c]
    F[c, 0] = feat(x, y - 67); F[c, 1] = feat(x, y - 27)
np.save(work + "/selfeat2.npy", F)
thr = (np.percentile(F, 25) + np.percentile(F, 85)) / 2
print("thr", round(thr, 1), "pct", np.percentile(F, [5, 25, 50, 75, 95]).round(1))
pat = []
for grp in range(8):
    l1 = "".join("#" if F[30 * grp + j, 0] > thr else "." for j in range(30))
    l2 = "".join("#" if F[30 * grp + j, 1] > thr else "." for j in range(30))
    pat.append((l1, l2))
    print(f"g{grp} S1 {l1}\n   S2 {l2}")
print("    j  " + "".join(str(j % 10) for j in range(30)))
