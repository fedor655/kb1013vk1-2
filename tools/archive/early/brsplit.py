"""brsplit.py <tiledir> <tile_id> [gallery.png] : metal joins that rest only on thin step-repair bridges.
A bridge component (from dbg_bridge.npz, EXTRACT_DUMP=1) is thin when its bbox is <= 2 px across and
>= 4 px long. Removing all thin bridges splits some metal parts; each split is listed with the thin
bridges that carried it, and the optional gallery shows the metal photo around each (bridge in red)."""
import sys, os
import numpy as np, cv2
from scipy import ndimage as ndi
d, tid = sys.argv[1], sys.argv[2]
gal = sys.argv[3] if len(sys.argv) > 3 else None
j, i = map(int, tid[1:].split("_")); ox, oy = 850 + 1024 * i, 400 + 1024 * j
z = np.load(os.path.join(d, "dbg_bridge.npz"))
old, aH, aV, pre, Lm = z["old"], z["addH"], z["addV"], z["pre"], z["Lm"]
br = (old | aH | aV) & ~pre
bl, bn = ndi.label(br)
thin = np.zeros(br.shape, bool); tb = []
for k, sl in enumerate(ndi.find_objects(bl), 1):
    if sl is None: continue
    h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if min(h, w) <= 2 and max(h, w) >= 4:
        thin[sl] |= bl[sl] == k; tb.append((k, sl))
full = pre | br; noth = pre | (br & ~thin)
fl, fn = ndi.label(full); nl_, nn = ndi.label(noth)
na = ndi.sum(np.ones(nl_.shape), nl_, np.arange(1, nn + 1))
splits = []
for k, sl in tb:
    y0, y1, x0, x1 = max(0, sl[0].start - 2), sl[0].stop + 2, max(0, sl[1].start - 2), sl[1].stop + 2
    m = bl[y0:y1, x0:x1] == k
    ring = ndi.binary_dilation(m, np.ones((3, 3), bool)) & ~m
    parts = sorted({int(p) for p in np.unique(nl_[y0:y1, x0:x1][ring]) if p > 0 and na[p - 1] >= 30})
    if len(parts) >= 2:
        # the joined parts must sit at the two ends of the bridge's LONG axis (a sliver bridging along
        # itself); a short repair across a line joins the parts along its short axis instead
        h_, w_ = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        vert_ = h_ > w_
        ys_, xs_ = np.nonzero(ring & np.isin(nl_[y0:y1, x0:x1], parts[:2]))
        pos_ = (ys_ + y0 - sl[0].start) if vert_ else (xs_ + x0 - sl[1].start)
        L_ = h_ if vert_ else w_
        ends_ = (pos_ < 0).any() and (pos_ >= L_).any()
        lab_ = nl_[y0:y1, x0:x1][ys_, xs_]
        a_end = set(lab_[pos_ < 1].tolist()); b_end = set(lab_[pos_ >= L_ - 1].tolist())
        along_ = bool(ends_ and a_end and b_end and (a_end - b_end) and (b_end - a_end))
        if min(h_, w_) <= 2 and max(h_, w_) >= 5 and along_:
            splits.append((sl, parts, int(Lm[y0:y1, x0:x1][m].min()), int(np.median(Lm[y0:y1, x0:x1][m]))))
# a split is real only if the parts are not joined some other way in the no-thin metal: they are distinct
# labels of nl_, so every entry here is a join carried by thin bridges only
print(tid, "thin bridges", len(tb), "joining (thin-only) ", len(splits))
for sl, parts, mn, md in splits:
    print(f"  at ({sl[1].start + ox},{sl[0].start + oy}) {sl[1].stop - sl[1].start}x{sl[0].stop - sl[0].start} "
          f"minL {mn} medL {md} parts {parts} areas {[int(na[p - 1]) for p in parts]}")
if gal and splits:
    mt = cv2.imread(os.path.join(d, "m.png"))
    tiles = []
    for sl, parts, mn, md in splits[:48]:
        cy, cx = (sl[0].start + sl[0].stop) // 2, (sl[1].start + sl[1].stop) // 2
        Y0, X0 = max(0, cy - 20), max(0, cx - 20)
        c = mt[Y0:Y0 + 40, X0:X0 + 40].copy()
        mm = thin[Y0:Y0 + 40, X0:X0 + 40]
        c2 = c.copy(); c2[mm] = (0, 0, 255)
        c = np.hstack([c, c2])
        c = cv2.resize(c, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
        c = cv2.copyMakeBorder(c, 0, 0, 0, 0, cv2.BORDER_CONSTANT)
        if c.shape[0] != 160 or c.shape[1] != 320: c = cv2.resize(c, (320, 160))
        cv2.putText(c, f"{sl[1].start + ox},{sl[0].start + oy}", (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
        tiles.append(c)
    while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[r:r + 4]) for r in range(0, len(tiles), 4)]
    cv2.imwrite(gal, np.vstack(rows))
