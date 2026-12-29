"""gal.py out.png half zoom cols x,y[,label] ... : small crops of the silicon photo (top) and the metal photo (below) around the points"""
import sys, os, numpy as np, cv2
W = os.environ.get("WORK", r"D:/kb1013-work/work")
out, h, K, nc = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); P = [a.split(",") for a in sys.argv[5:]]
nm = np.load(W + "/full/nm.npy", mmap_mode="r"); gm = np.load(W + "/gm.npy", mmap_mode="r"); C = []
for q in P:
    x, y = int(float(q[0])), int(float(q[1])); s = []
    for im in (nm, gm):
        a = cv2.resize(np.asarray(im[y - h:y + h, x - h:x + h]).copy(), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC); s += [a, np.full((3, a.shape[1], 3), 90, np.uint8)]
    a = np.vstack(s); t = f"{x},{y} " + (q[2] if len(q) > 2 else ""); cv2.putText(a, t, (3, 12), 0, 0.4, (0, 0, 0), 3); cv2.putText(a, t, (3, 12), 0, 0.4, (255, 255, 255), 1); C.append(cv2.copyMakeBorder(a, 0, 0, 0, 4, cv2.BORDER_CONSTANT, value=(90, 90, 90)))
while len(C) % nc: C.append(np.zeros_like(C[0]))
cv2.imwrite(out, np.vstack([np.hstack(C[i:i + nc]) for i in range(0, len(C), nc)])); print(len(P), C[0].shape)
