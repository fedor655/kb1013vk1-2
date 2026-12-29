"""dnew.py old_work new_work tile out.png [X0 Y0 X1 Y1 scale] : diffusion added (red) / lost (blue) between two extractions"""
import sys, os, json
import numpy as np, cv2
ow, nw, tid, outp = sys.argv[1:5]
t = next(t for t in json.load(open(os.path.join(nw, "tiles", "tiles.json")))["tiles"] if t["id"] == tid)
a = np.load(os.path.join(ow, "tiles", tid, "labels.npz"))["reg"] > 0
b = np.load(os.path.join(nw, "tiles", tid, "labels.npz"))["reg"] > 0
nm = cv2.imread(os.path.join(nw, "tiles", tid, "nm.png"))
v = nm.copy()
v[b & ~a] = (0.3 * v[b & ~a] + 0.7 * np.array([0, 0, 255])).astype(np.uint8)
v[a & ~b] = (0.3 * v[a & ~b] + 0.7 * np.array([255, 0, 0])).astype(np.uint8)
print(tid, "added px", int((b & ~a).sum()), "lost px", int((a & ~b).sum()))
if len(sys.argv) > 9:
    X0, Y0, X1, Y1, sc = [int(x) for x in sys.argv[5:10]]
    v = v[Y0 - t["oy"]:Y1 - t["oy"], X0 - t["ox"]:X1 - t["ox"]]
    v = cv2.resize(v, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST)
else:
    v = cv2.resize(v, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA)
cv2.imwrite(outp, v)
