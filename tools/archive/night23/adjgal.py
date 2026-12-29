"""adjgal.py list.json out.png zoom cols start count [half=26] : silicon photo (outlines of the strips next to the window, coloured by net) + metal photo; the captions give the nets"""
import sys, json, numpy as np, cv2
a = [q for q in sys.argv[1:] if "=" not in q]; opt = dict(q.split("=", 1) for q in sys.argv[1:] if "=" in q)
L = json.load(open(a[0])); z = float(a[2]); cols, s0, n = int(a[3]), int(a[4]), int(a[5]); h = int(opt.get("half", 26))
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); gD = np.load("gcompD.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
C = [(60, 60, 255), (60, 255, 60), (0, 255, 255), (255, 120, 0), (255, 0, 255), (255, 255, 255)]
H, W = gD.shape; cells = []
f = lambda im, i=cv2.INTER_CUBIC: cv2.resize(im, None, fx=z, fy=z, interpolation=i)
for k, q in enumerate(L[s0:s0 + n]):
    x, y = int(round(q["x"])), int(round(q["y"])); x0, y0 = max(0, min(W - 2 * h, x - h)), max(0, min(H - 2 * h, y - h))
    A = f(np.array(nm[y0:y0 + 2 * h, x0:x0 + 2 * h])); B = f(np.array(gm[y0:y0 + 2 * h, x0:x0 + 2 * h])); d = np.asarray(gD[y0:y0 + 2 * h, x0:x0 + 2 * h]); m = np.asarray(gM[y0:y0 + 2 * h, x0:x0 + 2 * h])
    order = q["show"]
    for g, im in ((d, A), (m, B)):
        lut = {c: gid.get(int(c), -1) for c in np.unique(g) if c > 0}; N_ = np.full(g.shape, -1, np.int32)
        for c, v in lut.items(): N_[g == c] = v
        N2 = cv2.resize(N_.astype(np.float32), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST).astype(np.int32)
        for i, nt in enumerate(order[:6]):
            mk = (N2 == nt).astype(np.uint8)
            if mk.any(): e = mk - cv2.erode(mk, np.ones((3, 3), np.uint8)); im[e > 0] = C[i]
    t = np.zeros((26, A.shape[1], 3), np.uint8); cv2.putText(t, f"{s0 + k} {x},{y}", (1, 10), cv2.FONT_HERSHEY_SIMPLEX, .36, (0, 255, 255), 1); cv2.putText(t, q.get("cap", "")[:22], (1, 22), cv2.FONT_HERSHEY_SIMPLEX, .34, (255, 255, 255), 1)
    c = np.vstack([t, A, B]); c[:, -1] = 255; c[-1] = 255; cells.append(c)
rows = []
for i in range(0, len(cells), cols):
    r = cells[i:i + cols]; r += [np.zeros_like(cells[0])] * (cols - len(r)); rows.append(np.hstack(r))
cv2.imwrite(a[1], np.vstack(rows)); print(np.vstack(rows).shape)
