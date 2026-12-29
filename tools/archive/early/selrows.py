import sys, json, numpy as np
work, gridf = sys.argv[1], sys.argv[2]
g = json.load(open(gridf)); cr = g["crossings"]
nm = np.load(work + "/full/nm.npy", mmap_mode="r")
def box(x, y, hw=3, hh=6):
    x, y = int(round(x)), int(round(y))
    return np.asarray(nm[y - hh:y + hh + 1, x - hw:x + hw + 1]).reshape(-1, 3).astype(float).mean(0)
rows = []
for c in range(240):
    x, y = cr[0][c]
    s1 = box(x, y - 61); s2 = box(x, y - 24); r0 = box(x, y + 13)
    rows.append((c, s1, s2))
# window = light green: high G, and G - B large?  print features
f = np.array([[r[1][1] - r[1][0], r[2][1] - r[2][0], r[1].sum(), r[2].sum()] for r in rows])   # BGR: [0]=B,[1]=G,[2]=R
np.save(work + "/selfeat.npy", f)
for grp in range(8):
    line1 = ""; line2 = ""
    for j in range(30):
        c = 30 * grp + j
        line1 += "#" if f[c, 0] > np.median(f[:, 0]) + 15 else "."
        line2 += "#" if f[c, 1] > np.median(f[:, 1]) + 15 else "."
    print(f"g{grp} S1 {line1}\n   S2 {line2}")
print("medians", np.median(f, 0))
