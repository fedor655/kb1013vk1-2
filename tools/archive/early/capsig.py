"""capsig.py <work> : which kept one-side cap bridges actually join two metal parts (local test on labels mreg).
Reads tiles/<id>/dbg_capbridges.json (EXTRACT_CAPLOG=1) -> <work>/capbridges_sig.json (global coords)"""
import sys, os, json, collections
import numpy as np
from scipy import ndimage as ndi
work = sys.argv[1]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
sig, nk = [], 0
for t in tiles:
    f = os.path.join(work, "tiles", t["id"], "dbg_capbridges.json")
    if not os.path.exists(f): continue
    bl = json.load(open(f))
    mr = np.load(os.path.join(work, "tiles", t["id"], "labels.npz"))["mreg"]
    H, W = mr.shape; c = t["core"]
    for b in bl:
        if not b["kept"]: continue
        gx, gy = (b["c0"] + b["c1"]) / 2 + t["ox"], (b["r0"] + b["r1"]) / 2 + t["oy"]
        if not (c[0] <= gx < c[2] and c[1] <= gy < c[3]): continue
        nk += 1
        r0, r1, c0, c1 = b["r0"], b["r1"], b["c0"], b["c1"]
        R = 25
        y0, y1, x0, x1 = max(0, r0 - R), min(H, r1 + R), max(0, c0 - R), min(W, c1 + R)
        m2 = mr[y0:y1, x0:x1] > 0
        m2[r0 - y0:r1 - y0, c0 - x0:c1 - x0] = False
        lab, n = ndi.label(m2)
        ring = np.zeros_like(m2); ring[max(0, r0 - y0 - 1):r1 - y0 + 1, max(0, c0 - x0 - 1):c1 - x0 + 1] = True
        parts = [p for p in np.unique(lab[ring & m2]) if p > 0]
        if len(parts) < 2: continue
        areas = ndi.sum(np.ones_like(lab), lab, parts)
        big = sorted([int(a) for a in areas if a >= 20], reverse=True)
        if len(big) >= 2:
            sig.append(dict(tile=t["id"], ax=b["ax"], gx0=c0 + t["ox"], gx1=c1 + t["ox"], gy0=r0 + t["oy"], gy1=r1 + t["oy"],
                            cont=b["cont"], minL=b["minL"], meanL=b["meanL"], parts=big))
print("kept one-side bridges in cores:", nk, " significant:", len(sig))
json.dump(sig, open(os.path.join(work, "capbridges_sig.json"), "w"))
print(collections.Counter((s["ax"], min(s["gy1"] - s["gy0"], s["gx1"] - s["gx0"]), max(s["gy1"] - s["gy0"], s["gx1"] - s["gx0"]) // 5 * 5) for s in sig).most_common(15))
