"""thrucon.py <work> [box=x0,y0,x1,y1] [show=80] [r=14] : contacts with no diffusion under the cut but diffusion of two
different nets on opposite sides of it (up/down or left/right, within r px): a strip running through a contact cut,
split by the extraction at the cut.  Uses egraph.pkl contact edges and the global maps gnetD / gnetM."""
import sys, os, pickle, collections
import numpy as np
w = sys.argv[1]; opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
box = [float(v) for v in opt["box"].split(",")] if "box" in opt else None
R = int(opt.get("r", 14))
D = pickle.load(open(os.path.join(w, "egraph.pkl"), "rb")); E, rm = D["E"], D["removed"]
gD = np.load(os.path.join(w, "gnetD.npy"), mmap_mode="r"); gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r")
trxy = np.array([(t[0], t[1]) for t in D["TR"]], float)


def first(win, c, dy, dx):
    """first diffusion net met walking from the centre c in direction (dy, dx), on three parallel lines"""
    got = collections.Counter()
    for o in (-2, 0, 2):
        for k in range(1, R + 1):
            yy, xx = c + dy * k + (o if dx else 0), c + dx * k + (o if dy else 0)
            v = int(win[yy, xx])
            if v >= 0: got[v] += 1; break
    return got.most_common(1)[0][0] if got else None
out = []; seen = set()
for i in np.nonzero((E[:, 2] == 0) & ~rm)[0]:
    x, y = int(round(E[i, 3])), int(round(E[i, 4]))
    if (x, y) in seen: continue
    seen.add((x, y))
    if box and not (box[0] <= x <= box[2] and box[1] <= y <= box[3]): continue
    if y - R - 2 < 0 or x - R - 2 < 0: continue
    win = np.asarray(gD[y - R - 2:y + R + 3, x - R - 2:x + R + 3]); c = R + 2
    if (win[c - 1:c + 2, c - 1:c + 2] >= 0).any(): continue          # diffusion under the cut: not this case
    if len(trxy) and (np.hypot(trxy[:, 0] - x, trxy[:, 1] - y) < 6).any(): continue
    u, d, l, r_ = first(win, c, -1, 0), first(win, c, 1, 0), first(win, c, 0, -1), first(win, c, 0, 1)
    pairs = [(a, b) for a, b in ((u, d), (l, r_)) if a is not None and b is not None and a != b]
    if pairs: out.append((x, y, int(gM[y, x]), u, d, l, r_))
print(f"{len(out)} contacts with diffusion of two nets on opposite sides")
for x, y, m, u, d, l, r_ in out[:int(opt.get("show", 80))]:
    print(f"  ({x},{y}) M {m}  up {u} down {d} left {l} right {r_}")
