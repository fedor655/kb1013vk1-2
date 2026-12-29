"""tinywin.py <work> <tile> [out.png] : candidate tiny gate openings missed by the core-colour test:
bright (L >= 138) non-core pixels, component 3..30 px, thin (<= 5 px), enclosed by the oxide step
(ring dark >= 0.75) and covered by metal (metal L >= 150); not touching an existing window core.
Prints the count and the candidates; overlay: red = candidate, green = existing windows."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
work, tid = sys.argv[1], sys.argv[2]; outp = sys.argv[3] if len(sys.argv) > 3 else None
d = os.path.join(work, "tiles", tid)
nm = cv2.imread(os.path.join(d, "nm.png")); m = cv2.imread(os.path.join(d, "m.png"))
lab = cv2.cvtColor(nm, cv2.COLOR_BGR2LAB); L = lab[..., 0].astype(np.int16); A = lab[..., 1].astype(np.int16)
Lm = cv2.cvtColor(cv2.GaussianBlur(m, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0]
Z = np.load(os.path.join(d, "labels.npz")); pc = Z["pc"]
dark = L < 100
NL = json.load(open(os.path.join(d, "netlist.json")))
wm = np.zeros(L.shape, bool)
for w in NL["windows"]:
    wm[max(0, w["y0"] - 2):w["y1"] + 2, max(0, w["x0"] - 2):w["x1"] + 2] = True
cand = (L >= 138) & ~dark & (pc != 3) & ~wm
cl, cn = ndi.label(cand)
k5 = np.ones((5, 5), np.uint8)
res = []
for i, sl in enumerate(ndi.find_objects(cl), start=1):
    if sl is None: continue
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    h, w = y1 - y0, x1 - x0
    mk = cl[sl] == i; ar = int(mk.sum())
    if ar < 5 or ar > 30 or min(h, w) < 2 or min(h, w) > 5 or max(h, w) > 8 or ar < 0.6 * h * w: continue
    Y0, Y1, X0, X1 = max(0, y0 - 3), y1 + 3, max(0, x0 - 3), x1 + 3
    comp = (cl[Y0:Y1, X0:X1] == i).astype(np.uint8)
    ring = cv2.dilate(comp, k5).astype(bool) & ~comp.astype(bool)
    fr = float(dark[Y0:Y1, X0:X1][ring].mean())
    if fr < 0.75: continue
    lm = float(Lm[sl][mk].mean())
    if lm < 150: continue
    res.append(dict(x=(x0 + x1 - 1) / 2, y=(y0 + y1 - 1) / 2, w=w, h=h, area=ar, ring=round(fr, 2), Lm=round(lm), A=round(float(A[sl][mk].mean()), 1)))
print(tid, "candidates", len(res))
for r in res[:30]: print(r)
if outp:
    ov = nm.copy()
    ov[wm] = (0, 200, 0)
    for r in res:
        cv2.circle(ov, (int(r["x"]), int(r["y"])), 6, (0, 0, 255), 1)
    cv2.imwrite(outp, ov)
# gallery: tinywin.py work tile out.png gal.png -> crops of the first 16 candidates (nm | metal, 5x)
if len(sys.argv) > 4:
    cells = []
    for r in res[:16]:
        x, y = int(r["x"]), int(r["y"]); R = 18
        if x < R or y < R or x + R > L.shape[1] or y + R > L.shape[0]: continue
        a = nm[y - R:y + R, x - R:x + R].copy(); b = m[y - R:y + R, x - R:x + R].copy()
        im = np.hstack([cv2.resize(a, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC), cv2.resize(b, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)])
        cv2.circle(im, (R * 5, R * 5), 16, (0, 0, 255), 1)
        cv2.putText(im, f"({x},{y}) {r['w']}x{r['h']} A{r['A']}", (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        cells.append(im)
    rows = [np.hstack(cells[i:i + 2]) if len(cells[i:i + 2]) == 2 else np.hstack([cells[i], np.zeros_like(cells[i])]) for i in range(0, len(cells), 2)]
    cv2.imwrite(sys.argv[4], np.vstack(rows))
