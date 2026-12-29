# re-derive the gap profile at the bottom of the ROM array and measure a possible 64th row
import sys, json, numpy as np, cv2
from scipy.signal import find_peaks
from scipy.ndimage import gaussian_filter1d
work, gridf = sys.argv[1], sys.argv[2]
g = json.load(open(gridf)); X0, Y0, X1, Y1 = g["region"]; M = np.array(g["rot_matrix"])
nm = np.load(work + "/full/nm.npy", mmap_mode="r")
img = np.ascontiguousarray(nm[Y0:Y1 + 60, X0:X1])
rot = cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
L = cv2.cvtColor(cv2.GaussianBlur(rot, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
chains = np.array(g["chain_x_rot"]); xi = np.round(chains).astype(int)
prof = np.mean([L[:, xi + o] for o in (-1, 0, 1)], axis=0).T
gap = gaussian_filter1d((prof < 105).mean(0), 4)
pk, pr = find_peaks(gap, distance=16, prominence=0.02)
rows = np.array(g["row_y_rot"])
print("last rows:", rows[-4:].tolist(), " peaks beyond:", [(int(p), round(float(gap[p]), 3)) for p in pk if p > rows[-1] - 5])
print("first rows:", rows[:3].tolist(), " peaks before:", [(int(p), round(float(gap[p]), 3)) for p in pk if p < rows[0] + 5])
for r in [int(p) for p in pk if p > rows[-1] + 10][:3]:
    mins = prof[:, r - 6:r + 7].min(1)
    h = np.histogram(mins, bins=[0, 60, 80, 100, 120, 140, 255])[0].tolist()
    print(f"row at {r}: hist {h}  ones(<100) {int((mins < 100).sum())}")
    np.save(work + f"/row_extra_{r}.npy", mins)
