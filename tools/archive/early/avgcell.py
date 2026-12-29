"""avgcell.py <work> out_dir x0 y0 w h dx nx dy ny [margin]
Average the instances of a regular cell (no-metal and metal tile photos) over the lattice
x0 + i*dx, y0 + j*dy, each re-aligned by phase correlation to the first instance."""
import sys, os, json
import numpy as np, cv2
work, out = sys.argv[1], sys.argv[2]
x0, y0, w, h, dx, nx, dy, ny = map(int, sys.argv[3:11]); M = int(sys.argv[11]) if len(sys.argv) > 11 else 12
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
def crop(x, y, f):
    cx, cy = x + w // 2, y + h // 2
    t = next(t for t in tiles if t["core"][0] <= cx < t["core"][2] and t["core"][1] <= cy < t["core"][3])
    ox, oy = t["ox"], t["oy"]
    a, b, c, d = y - M - oy, y + h + M - oy, x - M - ox, x + w + M - ox
    if a < 0 or c < 0 or b > t["size"] or d > t["size"]: return None
    return cv2.imread(os.path.join(work, "tiles", t["id"], f))[a:b, c:d].astype(np.float32)
ref_nm = crop(x0, y0, "nm.png"); ref_m = crop(x0, y0, "m.png")
acc_nm, acc_m, n = [], [], 0
def align(img, ref):
    g1 = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY); g2 = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    win = cv2.createHanningWindow(g1.shape[::-1], cv2.CV_32F)
    (sx, sy), resp = cv2.phaseCorrelate(g1, g2, win)
    Mx = np.float32([[1, 0, -sx], [0, 1, -sy]])
    return cv2.warpAffine(img, Mx, img.shape[1::-1], flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), (sx, sy, resp)
for j in range(ny):
    for i in range(nx):
        a = crop(x0 + i * dx, y0 + j * dy, "nm.png"); b = crop(x0 + i * dx, y0 + j * dy, "m.png")
        if a is None or b is None: continue
        a2, s1 = align(a, ref_nm); b2, s2 = align(b, ref_m)
        if s1[2] < 0.2 or s2[2] < 0.15 or max(abs(s1[0]), abs(s1[1]), abs(s2[0]), abs(s2[1])) > M - 2:
            print("skip", i, j, [round(v, 2) for v in s1], [round(v, 2) for v in s2]); continue
        acc_nm.append(a2); acc_m.append(b2); n += 1
# second pass: align to the first average
ref_nm = np.median(acc_nm, 0); ref_m = np.median(acc_m, 0)
A, B = [], []
for j in range(ny):
    for i in range(nx):
        a = crop(x0 + i * dx, y0 + j * dy, "nm.png"); b = crop(x0 + i * dx, y0 + j * dy, "m.png")
        if a is None or b is None: continue
        a2, s1 = align(a, ref_nm); b2, s2 = align(b, ref_m)
        if s1[2] < 0.2 or s2[2] < 0.15: continue
        A.append(a2); B.append(b2)
os.makedirs(out, exist_ok=True)
nm = np.median(A, 0).astype(np.uint8); m = np.median(B, 0).astype(np.uint8)
cv2.imwrite(os.path.join(out, "nm.png"), nm); cv2.imwrite(os.path.join(out, "m.png"), m)
print(f"{len(A)} instances averaged -> {out} ({nm.shape[1]}x{nm.shape[0]}, margin {M})")
