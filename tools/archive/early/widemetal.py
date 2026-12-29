# widemetal.py work out.jpg K minw -- paint metal wider than minw px (distance transform) per tile core, coloured by global net
import sys, os, json, numpy as np, cv2
from collections import defaultdict
work, out, K, minw = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
import pickle
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb")); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
idx = {k: i for i, k in enumerate(D["key"])}
X0, Y0, X1, Y1 = 850, 400, 9700, 7500
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
img = (np.ascontiguousarray(nm[Y0:Y1:K, X0:X1:K]).astype(np.uint16) * 90 // 256).astype(np.uint8)
area = defaultdict(int)
rng = np.random.default_rng(5)
col = {}
for t in tiles:
    z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz")); sm = z["smreg"]
    c = t["core"]; ox, oy = t["ox"], t["oy"]
    cs = (slice(c[1] - oy, c[3] - oy), slice(c[0] - ox, c[2] - ox))
    m = (sm > 0).astype(np.uint8)
    dt = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    wide = (dt >= minw / 2)
    # grow back to the full width of the wide part
    wide = cv2.dilate(wide.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(minw) + 1, int(minw) + 1))).astype(bool) & (sm > 0)
    sub = sm[cs]; wd = wide[cs]
    for s in np.unique(sub[wd]):
        node = idx.get((t["id"], "M", int(s)))
        net = gid.get(int(comp[node])) if node is not None else -1
        area[net] += int((wd & (sub == s)).sum())
        if net not in col: col[net] = tuple(int(v) for v in rng.integers(80, 256, 3))
        mk = (wd & (sub == s)).astype(np.uint8) * 255
        y0, x0 = (c[1] - Y0) // K, (c[0] - X0) // K
        mk = cv2.resize(mk, (-(-(c[2] - c[0]) // K), -(-(c[3] - c[1]) // K)), interpolation=cv2.INTER_AREA) > 0
        h_, w_ = min(mk.shape[0], img.shape[0] - y0), min(mk.shape[1], img.shape[1] - x0)
        img[y0:y0 + h_, x0:x0 + w_][mk[:h_, :w_]] = col[net]
top = sorted(area, key=lambda n: -area[n])[:20]
for n in top:
    cv2.putText(img, str(n), (10, 20 + 18 * top.index(n)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col[n], 1)
print([(n, area[n]) for n in top])
cv2.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 88])
