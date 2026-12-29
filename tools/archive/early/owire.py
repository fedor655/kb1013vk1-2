"""owire.py work tile [out.png] : enclosed thin channels in the no-metal photo (non-dark interior bounded
by dark oxide-step outlines) that are mostly not extracted diffusion -- candidate "outline-only" diffusion
wires (crossunders whose oxide has the field's colour)."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
work, tid = sys.argv[1], sys.argv[2]; outp = sys.argv[3] if len(sys.argv) > 3 else None
t = next(t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"] if t["id"] == tid)
d = os.path.join(work, "tiles", tid)
nm = cv2.imread(os.path.join(d, "nm.png")); Ln = cv2.cvtColor(nm, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
z = np.load(os.path.join(d, "sub.npz")); sreg = z["sreg"]
nl = json.load(open(os.path.join(d, "netlist.json")))
dark = Ln < 100
H, W = dark.shape
lab, n = ndi.label(~dark)
area = ndi.sum(np.ones_like(Ln), lab, np.arange(1, n + 1))
unl = ndi.sum((sreg == 0).astype(np.float32), lab, np.arange(1, n + 1))
dt = cv2.distanceTransform((~dark).astype(np.uint8), cv2.DIST_L2, 5)
mhw = ndi.maximum(dt, lab, np.arange(1, n + 1))
gates = np.zeros(dark.shape, bool)
for tr in nl["transistors"]:
    x, y = int(round(tr["x"])), int(round(tr["y"]))
    gates[max(0, y - 3):y + 4, max(0, x - 3):x + 4] = True
k5 = np.ones((5, 5), np.uint8)
rows = []
for i, sl in enumerate(ndi.find_objects(lab), start=1):
    a = area[i - 1]
    if a < 60 or a > 20000: continue
    hw = mhw[i - 1]
    if hw < 2.0 or hw > 6.5: continue
    if unl[i - 1] < 0.3 * a or unl[i - 1] < 40: continue
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    m = lab[sl] == i
    if gates[sl][m].any(): continue
    length = a / (2 * hw)
    if length < 4 * 2 * hw: continue
    Y0, Y1, X0, X1 = max(0, y0 - 3), min(H, y1 + 3), max(0, x0 - 3), min(W, x1 + 3)
    comp = (lab[Y0:Y1, X0:X1] == i).astype(np.uint8)
    ring = cv2.dilate(comp, np.ones((3, 3), np.uint8)).astype(bool) & ~comp.astype(bool)
    rd = dark[Y0:Y1, X0:X1][ring].mean()
    regs = np.unique(sreg[sl][m]); regs = regs[regs > 0]
    Y0b, Y1b, X0b, X1b = max(0, y0 - 7), min(H, y1 + 7), max(0, x0 - 7), min(W, x1 + 7)
    cb = (lab[Y0b:Y1b, X0b:X1b] == i).astype(np.uint8)
    ro = cv2.dilate(cb, np.ones((13, 13), np.uint8)).astype(bool) & ~cv2.dilate(cb, np.ones((5, 5), np.uint8)).astype(bool)
    od = float((sreg[Y0b:Y1b, X0b:X1b][ro] > 0).mean())
    rows.append(dict(i=i, x=int(x0 + t["ox"]), y=int(y0 + t["oy"]), w=int(x1 - x0), h=int(y1 - y0), area=int(a),
                     unl=int(unl[i - 1]), hw=round(float(hw), 1), ring=round(float(rd), 2), od=round(od, 2), regs=regs.tolist()))
rows.sort(key=lambda r: -r["area"])
print(len(rows), "candidates")
for r in rows[:50]: print(r)
if outp:
    vis = nm.copy()
    for r in rows:
        m = lab == r["i"]
        vis[m] = (0.4 * vis[m] + 0.6 * np.array([0, 0, 255])).astype(np.uint8)
    cv2.imwrite(outp, vis)

# owire.py work tile out.png X0 Y0 X1 Y1 scale -> labelled crop
if len(sys.argv) > 8:
    X0, Y0, X1, Y1, sc = [int(v) for v in sys.argv[4:9]]
    x0, y0, x1, y1 = X0 - t["ox"], Y0 - t["oy"], X1 - t["ox"], Y1 - t["oy"]
    vis = nm[y0:y1, x0:x1].copy()
    rng = np.random.default_rng(1)
    big = cv2.resize(vis, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST)
    for r in rows:
        m = (lab[y0:y1, x0:x1] == r["i"])
        if not m.any(): continue
        col = rng.integers(60, 255, 3)
        mb = cv2.resize(m.astype(np.uint8), None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST).astype(bool)
        big[mb] = (0.35 * big[mb] + 0.65 * col).astype(np.uint8)
        ys, xs = np.nonzero(m)
        cv2.putText(big, f'{r["i"]}:{r["od"]:.2f}', (int(xs.mean() * sc), int(ys.mean() * sc)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    cv2.imwrite(outp.replace(".png", "_crop.png"), big)
