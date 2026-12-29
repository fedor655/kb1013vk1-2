"""netpaint.py <work> x0 y0 x1 y1 K out : left = gnetD (diffusion nets, random colours), right = gnetM (metal nets);
net ids written at the centroid of each piece larger than 40 px."""
import sys, os
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); K = float(sys.argv[6]); out = sys.argv[7]
gM = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
imgs = []
for g in (gD, gM):
    a = np.asarray(g[y0:y1, x0:x1]).astype(np.int64)
    rng = (a * 2654435761) % (2 ** 32)
    col = np.stack([(rng >> 8) & 255, (rng >> 16) & 255, (rng >> 24) & 255], -1).astype(np.uint8) // 2 + 100
    col[a <= 0] = 30
    img = cv2.resize(col, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
    for n in np.unique(a):
        if n <= 0: continue
        mk = (a == n).astype(np.uint8)
        nc, lab, st, cen = cv2.connectedComponentsWithStats(mk)
        for i in range(1, nc):
            if st[i, 4] < 40: continue
            ys, xs = np.nonzero(lab == i); j = len(xs) // 2
            X, Y = int((xs[j]) * K), int((ys[j]) * K)
            cv2.putText(img, str(n), (X, Y), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 2)
            cv2.putText(img, str(n), (X, Y), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
    imgs.append(img)
img = np.hstack([imgs[0], np.full((imgs[0].shape[0], 4, 3), 255, np.uint8), imgs[1]])
cv2.imwrite(out, img); print(out, img.shape)
