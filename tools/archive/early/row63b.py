import sys, json, numpy as np, cv2
work, gridf = sys.argv[1], sys.argv[2]
g = json.load(open(gridf)); X0, Y0, X1, Y1 = g["region"]; M = np.array(g["rot_matrix"])
nm = np.load(work + "/full/nm.npy", mmap_mode="r")
img = np.ascontiguousarray(nm[Y0:Y1 + 60, X0:X1])
rot = cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
L = cv2.cvtColor(cv2.GaussianBlur(rot, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
chains = np.array(g["chain_x_rot"]); xi = np.round(chains).astype(int)
prof = np.mean([L[:, xi + o] for o in (-1, 0, 1)], axis=0).T
rows = g["row_y_rot"]
for r in (rows[-2], rows[-1], 1570, 1571, 1569):
    mins = prof[:, r - 6:r + 7].min(1)
    print(r, "hist", np.histogram(mins, bins=[0, 60, 80, 100, 120, 140, 255])[0].tolist(), " <100:", int((mins < 100).sum()))
r = 1570; mins = prof[:, r - 6:r + 7].min(1)
print("row@1570 low chains:", [(int(c), int(mins[c])) for c in np.nonzero(mins < 120)[0]])
np.save(work + "/row63_mins.npy", mins)
# vertical profile at a few chains around the bottom
for c in (90, 92, 95, 100):
    print("chain", c, "L profile 1530..1600:", [int(v) for v in prof[c, 1530:1600:3]])
