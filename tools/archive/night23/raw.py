"""raw.py out.png cols half zoom x,y ... : clean silicon + metal photo, no overlays, with a pixel grid scale"""
import sys, numpy as np, cv2
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); out, cols, h, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); P = [tuple(float(v) for v in a.split(",")) for a in sys.argv[5:]]; S = int(2 * h * z); R = (len(P) + cols - 1) // cols
im = np.zeros((R * (2 * S + 22), cols * (S + 4), 3), np.uint8)
for i, (x, y) in enumerate(P):
    r, q = divmod(i, cols); x0, y0 = int(round(x)) - h, int(round(y)) - h
    for k, a in enumerate((nm, gm)):
        c = cv2.resize(np.ascontiguousarray(a[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC); im[r * (2 * S + 22) + 16 + k * (S + 3):r * (2 * S + 22) + 16 + k * (S + 3) + S, q * (S + 4):q * (S + 4) + S] = c
    cv2.putText(im, f"{x:.0f},{y:.0f}", (q * (S + 4) + 2, r * (2 * S + 22) + 12), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 255, 255), 1, cv2.LINE_AA)
cv2.imwrite(out, im); print(im.shape)
