"""rawcrop.py <work> x0 y0 x1 y1 zoom out [marks=x,y;x,y] [stack=v|h]: untinted no-metal | metal crops, grid every 10 px
(labels every 50), optional marks (small red circles)."""
import sys, os
import numpy as np, cv2
a = sys.argv[1:]; work = a[0]; x0, y0, x1, y1 = map(int, a[1:5]); Z = float(a[5]); out = a[6]
opt = dict(v.split("=", 1) for v in a[7:] if "=" in v)
gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r"); nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
ims = []
for src in (nm, gm):
    im = cv2.resize(np.ascontiguousarray(src[y0:y1, x0:x1]), None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
    for gx in range((x0 // 10 + 1) * 10, x1, 10):
        X = int((gx - x0) * Z); cv2.line(im, (X, 0), (X, 3 if gx % 50 else 9), (0, 0, 255), 1)
        if gx % 50 == 0: cv2.putText(im, str(gx), (X + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 255), 1)
    for gy in range((y0 // 10 + 1) * 10, y1, 10):
        Y = int((gy - y0) * Z); cv2.line(im, (0, Y), (3 if gy % 50 else 9, Y), (0, 0, 255), 1)
        if gy % 50 == 0: cv2.putText(im, str(gy), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 255), 1)
    for m in [p for p in opt.get("marks", "").split(";") if p]:
        mx, my = map(float, m.split(",")); cv2.circle(im, (int((mx - x0) * Z), int((my - y0) * Z)), 5, (0, 0, 255), 1)
    ims.append(im)
st = opt.get("stack", "v" if (x1 - x0) > (y1 - y0) else "h")
cv2.imwrite(out, np.vstack(ims) if st == "v" else np.hstack(ims)); print(out, ims[0].shape)
