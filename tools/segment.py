"""Layer segmentation for an aligned (no-metal, metal) crop pair.

Process: CMOS with aluminium gates, one metal layer. Visible in the no-metal
photo: pink field oxide, diffusion (cyan = one type, olive = the other),
dark outlines at oxide steps, bright cores of contact cuts and thin-oxide
(gate) windows. Visible in the metal photo: pale-yellow aluminium.

Usage: python -I segment.py <dir with nm.png, m.png> [params.json]
Writes into the same dir:
  masks.npz   (field, dark, diff, ntype, ptype, metal, cores, labels of windows)
  windows.json, classes.png, overlay_windows.png, overlay_metal.png
"""
import sys, os, json
import numpy as np
import cv2
from scipy import ndimage as ndi
from skimage import morphology

d = sys.argv[1]
P = {
    "dark_L": 92,          # outline pixels
    "field_a": 132,        # pink field oxide: a* above this ...
    "field_L": 105,        # ... and not dark
    "core_L": 140,         # bright window cores
    "core_a_max": 131,
    "core_b_max": 136,
    "olive_b": 133,        # n-type diffusion is olive (high b*)
    "metal_L": 160,
    "ring_dark_frac": 0.55,
    "contact_min_area": 40,
}
if len(sys.argv) > 2:
    P.update(json.load(open(sys.argv[2], encoding="utf-8")))

nm = cv2.imread(os.path.join(d, "nm.png"))
m = cv2.imread(os.path.join(d, "m.png"))
lab = cv2.cvtColor(cv2.GaussianBlur(nm, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.int16)
L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]

dark = L < P["dark_L"]
field = (A >= P["field_a"]) & (L >= P["field_L"]) & ~dark
diff_int = ~dark & ~field                      # diffusion interior incl. window cores
core = diff_int & (L >= P["core_L"]) & (A <= P["core_a_max"]) & (B <= P["core_b_max"])

# ---- windows: bright cores enclosed by a dark ring --------------------------
lab_core, n_core = ndi.label(core)
windows = []
ring_k = np.ones((5, 5), np.uint8)
for i, sl in enumerate(ndi.find_objects(lab_core), start=1):
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    h, w = y1 - y0, x1 - x0
    area = int((lab_core[sl] == i).sum())
    if area < 6 or h > 60 or w > 60:
        continue
    pad = 4
    Y0, Y1, X0, X1 = max(0, y0 - pad), min(L.shape[0], y1 + pad), max(0, x0 - pad), min(L.shape[1], x1 + pad)
    comp = (lab_core[Y0:Y1, X0:X1] == i).astype(np.uint8)
    ring = cv2.dilate(comp, ring_k, iterations=1).astype(bool) & ~comp.astype(bool)
    dk = dark[Y0:Y1, X0:X1][ring].mean() if ring.any() else 0
    # fraction of ring that is NOT diffusion interior (i.e. dark or edge)
    if dk < P["ring_dark_frac"]:
        continue
    cy, cx = ndi.center_of_mass(lab_core == i, lab_core, i) if False else ((y0 + y1 - 1) / 2, (x0 + x1 - 1) / 2)
    mask_c = lab_core[sl] == i
    mean_a = float(A[sl][mask_c].mean()); mean_b = float(B[sl][mask_c].mean()); mean_L = float(L[sl][mask_c].mean())
    windows.append({"cx": round(float(cx), 1), "cy": round(float(cy), 1), "x0": int(x0), "y0": int(y0), "x1": int(x1), "y1": int(y1),
                    "area": area, "ring_dark": round(float(dk), 2), "L": round(mean_L), "a": round(mean_a), "b": round(mean_b), "label": i})

# classify contact vs gate: contacts are big pale-green squares; gate cores are small, neutral/bluish
for wdw in windows:
    big = wdw["area"] >= P["contact_min_area"]
    greenish = wdw["a"] <= 117 and wdw["b"] >= 121
    wdw["type"] = "contact" if (big and greenish) or (wdw["area"] >= 30 and wdw["a"] <= 114) else "gate"
windows.sort(key=lambda r: (r["cy"], r["cx"]))
for k, wdw in enumerate(windows):
    wdw["id"] = k

# ---- diffusion type -------------------------------------------------------
olive = diff_int & (B >= P["olive_b"]) & ~core
cyan = diff_int & (B < P["olive_b"] - 6) & ~core & (L < P["core_L"] + 25)

# ---- metal ------------------------------------------------------------------
labm = cv2.cvtColor(cv2.GaussianBlur(m, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.int16)
metal = labm[..., 0] >= P["metal_L"]
metal = morphology.remove_small_holes(metal, 60)
metal = morphology.remove_small_objects(metal, 30)

np.savez_compressed(os.path.join(d, "masks.npz"), field=field, dark=dark, diff_int=diff_int, core=core,
                    lab_core=lab_core, olive=olive, cyan=cyan, metal=metal)
json.dump({"params": P, "windows": windows}, open(os.path.join(d, "windows.json"), "w"), indent=1)

# ---- visualisations -----------------------------------------------------------
cls = np.zeros(nm.shape, np.uint8)
cls[field] = (200, 140, 200)      # pink
cls[dark] = (60, 20, 20)
cls[cyan] = (230, 200, 40)        # cyan-ish (BGR)
cls[olive] = (60, 200, 160)       # olive/green
cls[core] = (255, 255, 255)
cv2.imwrite(os.path.join(d, "classes.png"), cls)

K = 2
ov = cv2.resize(nm, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
for wdw in windows:
    c = (0, 255, 255) if wdw["type"] == "contact" else (0, 0, 255)
    cv2.rectangle(ov, (K * wdw["x0"] - 3, K * wdw["y0"] - 3), (K * wdw["x1"] + 2, K * wdw["y1"] + 2), c, 1)
    cv2.putText(ov, str(wdw["id"]), (K * wdw["x1"] + 3, K * wdw["y0"] + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.38, c, 1)
cv2.imwrite(os.path.join(d, "overlay_windows.png"), ov)

ovm = nm.copy()
cnts, _ = cv2.findContours(metal.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
cv2.drawContours(ovm, cnts, -1, (0, 220, 255), 1)
cv2.imwrite(os.path.join(d, "overlay_metal.png"), ovm)
from collections import Counter
print("windows:", len(windows), Counter(w["type"] for w in windows), "metal comps:", ndi.label(metal)[1])
