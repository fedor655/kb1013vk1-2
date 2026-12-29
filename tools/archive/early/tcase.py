# tcase.py work netlist out.png id [id ...] -- per transistor: nm crop with S (yellow) / D (cyan) regions, gate box, metal crop
import sys, os, json, numpy as np, cv2
from collections import Counter
work, nlp, out = sys.argv[1], sys.argv[2], sys.argv[3]; ids = [int(v) for v in sys.argv[4:]]
nl = json.load(open(nlp)); T = {t["id"]: t for t in nl["transistors"]}
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
cnt = Counter(); g = Counter()
for t in nl["transistors"]:
    for k in ("s", "d"): cnt[t[k]] += 1
    g[t["g"]] += 1
R, K = 40, 4
rows = []
for i in ids:
    t = T[i]; ti = tiles[t["tile"]]; d = os.path.join(work, "tiles", t["tile"])
    z = np.load(os.path.join(d, "labels.npz")); reg = z["reg"]
    tn = json.load(open(os.path.join(d, "netlist.json")))
    lx, ly = int(round(t["x"] - ti["ox"])), int(round(t["y"] - ti["oy"]))
    x0, y0 = max(0, lx - R), max(0, ly - R); x1, y1 = x0 + 2 * R, y0 + 2 * R
    nm = cv2.imread(os.path.join(d, "nm.png"))[y0:y1, x0:x1].copy(); m = cv2.imread(os.path.join(d, "m.png"))[y0:y1, x0:x1].copy()
    tr = next((q for q in tn["transistors"] if abs(q["x"] - lx) < 1.5 and abs(q["y"] - ly) < 1.5), None)
    A = nm.copy()
    if tr:
        for key, col in ((tr["s"], (0, 230, 255)), (tr["d"], (255, 230, 0))):
            if key and key[0] == "D":
                mk = reg[y0:y1, x0:x1] == key[1]
                A[mk] = (0.5 * A[mk] + 0.5 * np.array(col)).astype(np.uint8)
    up = lambda a: cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
    A, B, C = up(A), up(m), up(nm)
    w = next((w for w in tn["windows"] if abs(w["cx"] - lx) < 1.5 and abs(w["cy"] - ly) < 1.5), None)
    if w:
        for im in (A, B, C): cv2.rectangle(im, ((w["x0"] - x0) * K, (w["y0"] - y0) * K), ((w["x1"] - x0) * K - 1, (w["y1"] - y0) * K - 1), (0, 255, 0), 1)
    dang = [k for k in ("s", "d") if cnt[t[k]] == 1 and g[t[k]] == 0]
    cv2.putText(A, f"#{i} {t['type']} {t['orient']} dang={''.join(dang)} ({t['x']:.0f},{t['y']:.0f})", (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    rows.append(np.hstack([C, np.full((C.shape[0], 3, 3), 255, np.uint8), A, np.full((C.shape[0], 3, 3), 255, np.uint8), B]))
cv2.imwrite(out, np.vstack(rows))
