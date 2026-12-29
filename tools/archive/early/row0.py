# re-measure ROM row 0: profile of each chain around rows 0/1 in the de-rotated image
import sys, os, json, numpy as np, cv2
work, P = sys.argv[1], sys.argv[2]
gr = json.load(open(os.path.join(P, "chip/rom/rom_grid.json")))
X0, Y0, X1, Y1 = gr["region"]; M = np.array(gr["rot_matrix"])
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
img = np.ascontiguousarray(nm[Y0:Y1, X0:X1])
rot = cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
L = cv2.cvtColor(cv2.GaussianBlur(rot, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
chains = np.array(gr["chain_x_rot"]); rows = np.array(gr["row_y_rot"])
xi = np.round(chains).astype(int)
prof = np.mean([L[:, xi + o] for o in (-1, 0, 1)], axis=0).T          # chains x y
r0, r1 = rows[0], rows[1]
print("row y (rot):", rows[:3], "pitch", rows[1] - rows[0])
bits = np.load(os.path.join(P, "chip/rom/rom_bits.npy"))
for w in (6, 4, 3, 2):
    m0 = prof[:, r0 - w:r0 + w + 1].min(1); m1 = prof[:, r1 - w:r1 + w + 1].min(1)
    print(f"w={w}: row0 cells(<100) {int((m0 < 100).sum())}, row1 {int((m1 < 100).sum())}; row0 hist", np.histogram(m0, bins=[0, 60, 80, 100, 120, 140, 255])[0].tolist(), "row1", np.histogram(m1, bins=[0, 60, 80, 100, 120, 140, 255])[0].tolist())
# mean profile around row 0 for chains with/without detected cell, and row 1
for name, sel in (("row0 bit1", bits[0] == 1), ("row0 bit0", bits[0] == 0)):
    print(name, np.round(prof[sel, r0 - 40:r0 + 12].mean(0)).astype(int).tolist())
print("row1 bit1", np.round(prof[bits[1] == 1, r1 - 12:r1 + 12].mean(0)).astype(int).tolist())
print("row1 bit0", np.round(prof[bits[1] == 0, r1 - 12:r1 + 12].mean(0)).astype(int).tolist())
np.save(os.path.join(work, "rom_prof.npy"), prof[:, r0 - 80:r0 + 20])
