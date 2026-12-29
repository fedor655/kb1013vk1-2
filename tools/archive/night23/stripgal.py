"""stripgal.py list.json out.png zoom cols start count [half=28] : strips with their diffusion nets tinted (red / green / yellow / blue = different nets), metal photo below"""
import sys, json, numpy as np, cv2
a = [q for q in sys.argv[1:] if "=" not in q]; opt = dict(q.split("=", 1) for q in sys.argv[1:] if "=" in q)
L = json.load(open(a[0])); z = float(a[2]); cols, s0, n = int(a[3]), int(a[4]), int(a[5]); h = int(opt.get("half", 28))
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); lab = np.load("strips.npy", mmap_mode="r"); gD = np.load("gcompD.npy", mmap_mode="r"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
C = [(60, 60, 255), (60, 255, 60), (0, 255, 255), (255, 120, 0), (255, 0, 255), (255, 255, 255)]
H, W = gD.shape; cells = []
for k, q in enumerate(L[s0:s0 + n]):
    x, y = int(round(q["cx"])), int(round(q["cy"])); x0, y0 = max(0, min(W - 2 * h, x - h)), max(0, min(H - 2 * h, y - h))
    A = np.array(nm[y0:y0 + 2 * h, x0:x0 + 2 * h]); B = np.array(gm[y0:y0 + 2 * h, x0:x0 + 2 * h]); l = np.asarray(lab[y0:y0 + 2 * h, x0:x0 + 2 * h]); d = np.asarray(gD[y0:y0 + 2 * h, x0:x0 + 2 * h])
    f = lambda im, i=cv2.INTER_CUBIC: cv2.resize(im, None, fx=z, fy=z, interpolation=i)
    A2, B2 = f(A), f(B); D2 = f(d, cv2.INTER_NEAREST); S2 = f((l == q["s"]).astype(np.uint8), cv2.INTER_NEAREST)
    for i, nt in enumerate(q["nets"][:6]):
        ids = [c for c in np.unique(D2) if c > 0 and gid.get(int(c), -int(c)) == nt[0]]
        if not ids: continue
        m = np.isin(D2, ids).astype(np.uint8); e = m - cv2.erode(m, np.ones((3, 3), np.uint8)); A2[e > 0] = C[i]
    e = S2 - cv2.erode(S2, np.ones((2, 2), np.uint8)); A2[(e > 0)] = (A2[e > 0] * .5 + np.array((255, 255, 255)) * .5).astype(np.uint8)
    t = np.zeros((14, A2.shape[1], 3), np.uint8); cv2.putText(t, f"{s0 + k} {x},{y}", (1, 11), cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 255, 255), 1)
    c = np.vstack([t, A2, B2]); c[:, -1] = 255; c[-1] = 255; cells.append(c)
rows = []
for i in range(0, len(cells), cols):
    r = cells[i:i + cols]; r += [np.zeros_like(cells[0])] * (cols - len(r)); rows.append(np.hstack(r))
cv2.imwrite(a[1], np.vstack(rows)); print(np.vstack(rows).shape)
