"""sz.py out.png cols [half=28] [zoom=4.5] [nl=chip_netlist.json] x,y x,y ... : silicon photo with the closed strips outlined (label = strip's net) and devices (dot, id), metal photo with metal nets"""
import sys, json, numpy as np, cv2, collections
a = [q for q in sys.argv[1:] if "=" not in q]; opt = dict(q.split("=", 1) for q in sys.argv[1:] if "=" in q)
out, cols = a[0], int(a[1]); h = int(opt.get("half", 28)); z = float(opt.get("zoom", 4.5)); P = [tuple(float(v) for v in q.split(",")[:2]) for q in a[2:]]
nl = json.load(open(opt.get("nl", "chip_netlist.json"))); T = nl["transistors"]; gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); gD = np.load("gcompD.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); S = np.load("strips.npy", mmap_mode="r")
st = np.load("strips_info.npz")["st"]; H, W = gD.shape; cells = []
pal = [(80, 80, 255), (80, 255, 80), (0, 255, 255), (255, 160, 60), (255, 0, 255), (255, 255, 255), (0, 160, 255), (200, 255, 0)]
f = lambda im, i=cv2.INTER_CUBIC: cv2.resize(im, None, fx=z, fy=z, interpolation=i)
def lab(im, m, name, col):
    mk = cv2.resize(m.astype(np.uint8), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST); e = mk - cv2.erode(mk, np.ones((3, 3), np.uint8)); im[e > 0] = col
    d = cv2.distanceTransform(np.pad(mk, 1), cv2.DIST_L2, 3)[1:-1, 1:-1]; y, x = np.unravel_index(int(d.argmax()), d.shape)
    s = str(name); w = 7 * len(s); cv2.putText(im, s, (max(0, min(im.shape[1] - w, x - w // 2)), y + 4), cv2.FONT_HERSHEY_SIMPLEX, .36, (0, 0, 0), 3); cv2.putText(im, s, (max(0, min(im.shape[1] - w, x - w // 2)), y + 4), cv2.FONT_HERSHEY_SIMPLEX, .36, col, 1)
for x, y in P:
    X, Y = int(round(x)), int(round(y)); x0, y0 = max(0, min(W - 2 * h, X - h)), max(0, min(H - 2 * h, Y - h)); sl = (slice(y0, y0 + 2 * h), slice(x0, x0 + 2 * h))
    A = f(np.array(nm[sl])); B = f(np.array(gm[sl])); s = np.asarray(S[sl]); d = np.asarray(gD[sl]); m = np.asarray(gM[sl]); k = 0
    for v in np.unique(s):
        if v == 0 or (s == v).sum() < 14: continue
        q = d[(s == v) & (d > 0)]
        if len(q):
            c = collections.Counter(gid.get(int(u), -1) for u in q); nn = c.most_common(1)[0][0]
        else: nn = "-"
        if st[v, 4] > 60000 and nn == "-": continue
        lab(A, s == v, nn, pal[k % 8]); k += 1
    N_ = np.full(m.shape, -1, np.int32)
    for c in np.unique(m):
        if c > 0: N_[m == c] = gid.get(int(c), -1)
    for i, n in enumerate(np.unique(N_[N_ >= 0])): lab(B, N_ == n, n, pal[i % 8])
    for t in T:
        if abs(t["x"] - X) < h and abs(t["y"] - Y) < h:
            p = (int((t["x"] - x0) * z), int((t["y"] - y0) * z)); c = (0, 0, 255) if t["type"] == "n" else (255, 60, 0)
            for im in (A, B): cv2.circle(im, p, 4, c, -1); cv2.circle(im, p, 5, (255, 255, 255), 1)
            cv2.putText(A, f"{t['g']}:{t['s']}/{t['d']}", (min(p[0] + 5, A.shape[1] - 90), p[1] - 5), cv2.FONT_HERSHEY_SIMPLEX, .33, (0, 0, 0), 3); cv2.putText(A, f"{t['g']}:{t['s']}/{t['d']}", (min(p[0] + 5, A.shape[1] - 90), p[1] - 5), cv2.FONT_HERSHEY_SIMPLEX, .33, (255, 255, 255), 1)
    t = np.zeros((14, A.shape[1], 3), np.uint8); cv2.putText(t, f"{X},{Y}", (1, 11), cv2.FONT_HERSHEY_SIMPLEX, .4, (0, 255, 255), 1); c = np.vstack([t, A, B]); c[:, -2:] = 255; c[-2:] = 255; cells.append(c)
rows = []
for i in range(0, len(cells), cols):
    r = cells[i:i + cols]; r += [np.zeros_like(cells[0])] * (cols - len(r)); rows.append(np.hstack(r))
cv2.imwrite(out, np.vstack(rows)); print(np.vstack(rows).shape)
