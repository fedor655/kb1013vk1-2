"""pair.py <work> x0 y0 x1 y1 K out.png [grid=10] : no-metal (full/nm.npy) | metal (gm.npy) global crops side by side,
grid every `grid` px (labels every 50)"""
import sys, os
import numpy as np, cv2
w = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); K = float(sys.argv[6]); out = sys.argv[7]
opt = dict(a.split("=", 1) for a in sys.argv[8:] if "=" in a); G = int(opt.get("grid", 10))
nm = np.load(os.path.join(w, "full", "nm.npy"), mmap_mode="r"); gm = np.load(os.path.join(w, "gm.npy"), mmap_mode="r")
ims = []
for A in (nm, gm):
    im = np.ascontiguousarray(A[y0:y1, x0:x1]).copy()
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    im = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    for gx in range((x0 // G + 1) * G, x1, G):
        c = (0, 0, 255) if gx % 50 == 0 else (90, 90, 90)
        X = int((gx - x0) * K); im[:, X] = im[:, X] // 2 + np.array(c, np.uint8) // 2
        if gx % 50 == 0: cv2.putText(im, str(gx), (X + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    for gy in range((y0 // G + 1) * G, y1, G):
        c = (0, 0, 255) if gy % 50 == 0 else (90, 90, 90)
        Y = int((gy - y0) * K); im[Y] = im[Y] // 2 + np.array(c, np.uint8) // 2
        if gy % 50 == 0: cv2.putText(im, str(gy), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    ims.append(im)
cv2.imwrite(out, np.hstack([ims[0], np.full((ims[0].shape[0], 6, 3), 255, np.uint8), ims[1]])); print(out, ims[0].shape)
