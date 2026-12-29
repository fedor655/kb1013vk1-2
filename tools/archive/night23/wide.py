"""wide.py out.png y0 y1 zoom x0 x1 [x0 x1 ...] : clean silicon + metal photo of long strips, one row per x range"""
import sys, numpy as np, cv2
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); out = sys.argv[1]; y0, y1 = int(sys.argv[2]), int(sys.argv[3]); z = float(sys.argv[4]); X = [int(v) for v in sys.argv[5:]]; rows = []
W = max(X[i + 1] - X[i] for i in range(0, len(X), 2))
for i in range(0, len(X), 2):
    x0, x1 = X[i], X[i + 1]
    for a in (nm, gm):
        c = np.zeros((y1 - y0, W, 3), np.uint8); c[:, :x1 - x0] = a[y0:y1, x0:x1]; c = cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
        if a is nm:
            for x in range((x0 // 20 + 1) * 20, x1, 20):
                cv2.line(c, (int((x - x0) * z), 0), (int((x - x0) * z), 5), (0, 255, 255), 1)
                if x % 100 == 0: cv2.putText(c, str(x), (int((x - x0) * z) + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 255, 255), 1, cv2.LINE_AA)
        rows.append(c); rows.append(np.full((3, c.shape[1], 3), 255, np.uint8))
im = np.vstack(rows); cv2.imwrite(out, im); print(im.shape)
