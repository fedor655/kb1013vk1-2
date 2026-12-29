"""brview.py <tile dir> out.png r cx,cy [cx,cy ...] : nm | m | metal before/after frame bridging (needs EXTRACT_DUMP run)"""
import sys, os, numpy as np, cv2
d, out, r = sys.argv[1], sys.argv[2], int(sys.argv[3])
nm = cv2.imread(os.path.join(d, "nm.png")); m = cv2.imread(os.path.join(d, "m.png"))
m0 = np.load(os.path.join(d, "dbg_metal0.npz"))["metal"]; m1 = np.load(os.path.join(d, "dbg_metal1.npz"))["metal"]
K = 6; rows = []
pad3 = lambda im: np.pad(im, ((r, r), (r, r), (0, 0)) if im.ndim == 3 else ((r, r), (r, r)))
nm, m, m0, m1 = pad3(nm), pad3(m), pad3(m0), pad3(m1)
for a in sys.argv[4:]:
    cx, cy = map(int, a.split(","))
    y0, y1, x0, x1 = cy, cy + 2 * r + 1, cx, cx + 2 * r + 1
    tiles = []
    for im in (nm, m):
        tiles.append(cv2.resize(im[y0:y1, x0:x1], None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC))
    ov = m[y0:y1, x0:x1].copy() // 2
    ov[m0[y0:y1, x0:x1]] = (255, 255, 255)
    add = m1[y0:y1, x0:x1] & ~m0[y0:y1, x0:x1]
    ov[add] = (0, 0, 255)
    tiles.append(cv2.resize(ov, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST))
    for t in tiles:
        cv2.drawMarker(t, (r * K + K // 2, r * K + K // 2), (0, 255, 0), cv2.MARKER_CROSS, 12, 1)
    row = np.hstack([np.pad(t, ((2, 2), (2, 2), (0, 0)), constant_values=255) for t in tiles])
    lab = np.full((18, row.shape[1], 3), 255, np.uint8)
    cv2.putText(lab, f"{cx},{cy}", (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
    rows.append(np.vstack([lab, row]))
cv2.imwrite(out, np.vstack(rows))
