"""piecebox.py out zoom x0 y0 x1 y1 net : both photos with the outlines of the pieces of one net, each piece in its own colour with its number"""
import sys, json, cv2, numpy as np
out, z = sys.argv[1], float(sys.argv[2]); x0, y0, x1, y1 = map(int, sys.argv[3:7]); net = int(sys.argv[7]); im = []
for src, L in (("full/nm.npy", "D"), ("gm.npy", "M")):
    a = np.asarray(np.load(src, mmap_mode="r")[y0:y1, x0:x1]).copy(); a = cv2.resize(a, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC); g, p = (np.load(f"g{k}{L}.npy", mmap_mode="r")[y0:y1, x0:x1] for k in ("net", "piece")); q = np.where(np.asarray(g) == net, np.asarray(p), 0)
    for i, v in enumerate(np.unique(q[q > 0])):
        m = cv2.resize((q == v).astype(np.uint8), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST); c, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); col = [(0, 0, 255), (0, 200, 0), (255, 0, 0), (0, 160, 255), (255, 0, 255), (120, 60, 0), (0, 90, 120)][i % 7]; cv2.drawContours(a, c, -1, col, 1); ys, xs = np.nonzero(m); k = len(xs) // 2; cv2.putText(a, str(int(v))[-3:], (int(xs[k]), int(ys[k])), 0, .4, col, 1)
    for X in range((x0 // 50 + 1) * 50, x1, 50): cv2.putText(a, str(X), (int((X - x0) * z), 10), 0, .35, (0, 0, 0), 1)
    for Y in range((y0 // 50 + 1) * 50, y1, 50): cv2.putText(a, str(Y), (0, int((Y - y0) * z)), 0, .35, (0, 0, 0), 1)
    im.append(a)
cv2.imwrite(out, np.vstack(im)); print(np.vstack(im).shape)
