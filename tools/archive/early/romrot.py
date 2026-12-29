# Recreate de-rotated ROM region (same as tools/rom_extract.py) and save L image + full chain profiles.
import sys, os, json, numpy as np, cv2
work, P = sys.argv[1], sys.argv[2]
g = json.load(open(os.path.join(P, "chip", "rom", "rom_grid.json")))
X0, Y0, X1, Y1 = g["region"]
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
img = np.ascontiguousarray(nm[Y0:Y1, X0:X1])
theta = g["theta_deg"]
cx, cy = img.shape[1] / 2, img.shape[0] / 2
M = cv2.getRotationMatrix2D((cx, cy), -theta, 1.0)
rot = cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
lab = cv2.cvtColor(cv2.GaussianBlur(rot, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.float32)
L = lab[..., 0]
np.save(os.path.join(work, "rom_L.npy"), L.astype(np.float16))
cv2.imwrite(os.path.join(work, "rom_rot.png"), rot)
xi = np.round(np.array(g["chain_x_rot"])).astype(int)
prof = np.mean([L[:, xi + o] for o in (-1, 0, 1)], axis=0).T
np.save(os.path.join(work, "rom_proffull.npy"), prof.astype(np.float32))
print("L", L.shape, "prof", prof.shape)
